#!/usr/bin/env python3
"""Collector MQTT → InfluxDB — consomme serres/# et stocke en séries temporelles.

Tags InfluxDB : customer, site, serre, zone.
Measurement   : categorie du topic (ex: "air", "sol", "co2", "lumiere").
Field         : mesure (ex: "temperature", "humidite", "lux") ou categorie si topic court.

Les payloads non convertibles en float (ex: "ON"/"OFF", "online") sont ignorés
silencieusement — seule la télémétrie numérique est stockée.
"""

import logging
import os
import signal
import sys
import time
from dataclasses import dataclass

import paho.mqtt.client as mqtt
from dotenv import load_dotenv
from influxdb_client import InfluxDBClient, Point
from influxdb_client.client.write_api import WriteOptions

load_dotenv()

# ── Configuration ──────────────────────────────────────────────────────────────
MQTT_BROKER   = os.getenv("MQTT_BROKER", "localhost")
MQTT_PORT     = int(os.getenv("MQTT_PORT", "1883"))
INFLUX_URL    = os.getenv("INFLUX_URL", "http://localhost:8086")
INFLUX_TOKEN  = os.getenv("INFLUX_TOKEN", "")
INFLUX_ORG    = os.getenv("INFLUX_ORG", "serres")
INFLUX_BUCKET = os.getenv("INFLUX_BUCKET", "telemetry")

if not INFLUX_TOKEN:
    raise SystemExit("Erreur : INFLUX_TOKEN doit être défini.")

# Topics de commande : ne jamais stocker dans InfluxDB
IGNORED_CATEGORIES = frozenset({"cmd"})

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("collector")


# ── Parsing du topic ───────────────────────────────────────────────────────────
@dataclass(frozen=True)
class ParsedTopic:
    """Résultat du parsing d'un topic serres/...

    measurement : categorie MQTT → measurement InfluxDB (ex: "air", "sol", "co2")
    field       : sous-mesure (ex: "temperature") ou categorie si topic court (ex: "co2")
    """
    customer: str
    site: str
    serre: str
    zone: str
    measurement: str
    field: str


def parse_topic(topic: str) -> ParsedTopic | None:
    """Parse serres/<customer>/<site>/<serre>/<zone>/<categorie>[/<mesure>].

    Retourne None pour les topics cmd/* ou malformés (< 6 segments).

    Exemples :
      serres/c-jean/lyon/serre1/zone1/air/temperature → ParsedTopic(measurement="air", field="temperature")
      serres/c-jean/lyon/serre1/zone1/co2             → ParsedTopic(measurement="co2", field="co2")
      serres/c-jean/lyon/serre1/zone1/cmd/pompe       → None
    """
    parts = topic.split("/")
    if len(parts) < 6 or parts[0] != "serres":
        return None

    customer, site, serre, zone, categorie = (
        parts[1], parts[2], parts[3], parts[4], parts[5]
    )

    if categorie in IGNORED_CATEGORIES:
        return None

    field = parts[6] if len(parts) > 6 else categorie

    return ParsedTopic(
        customer=customer,
        site=site,
        serre=serre,
        zone=zone,
        measurement=categorie,
        field=field,
    )


# ── Connexion MQTT avec retry ──────────────────────────────────────────────────
def connect_with_retry(client: mqtt.Client, max_wait: int = 30) -> None:
    """Connexion avec backoff exponentiel plafonné à max_wait s."""
    wait = 1
    deadline = time.time() + max_wait
    while True:
        try:
            client.connect(MQTT_BROKER, MQTT_PORT, keepalive=60)
            return
        except OSError as exc:
            remaining = deadline - time.time()
            if remaining <= 0:
                raise SystemExit(
                    f"Impossible de se connecter à {MQTT_BROKER}:{MQTT_PORT} après {max_wait} s"
                ) from exc
            actual_wait = min(wait, remaining)
            log.warning("MQTT connexion échouée — retry dans %ds (%s)", int(actual_wait), exc)
            time.sleep(actual_wait)
            wait = min(wait * 2, 10)


# ── Point d'entrée ─────────────────────────────────────────────────────────────
def main() -> None:
    influx = InfluxDBClient(url=INFLUX_URL, token=INFLUX_TOKEN, org=INFLUX_ORG)
    write_api = influx.write_api(write_options=WriteOptions(
        batch_size=50,
        flush_interval=1_000,   # ms — écrit toutes les 1 s
        jitter_interval=0,
        retry_interval=5_000,   # ms — retry sur erreur InfluxDB
    ))

    def on_connect(client: mqtt.Client, userdata: None, flags: dict, rc: int) -> None:
        if rc == 0:
            client.subscribe("serres/#")
            log.info(
                "MQTT connecté à %s:%d — abonné à serres/#  →  InfluxDB %s (bucket=%s)",
                MQTT_BROKER, MQTT_PORT, INFLUX_URL, INFLUX_BUCKET,
            )
        else:
            log.error("Connexion MQTT échouée (rc=%d)", rc)

    def on_message(client: mqtt.Client, userdata: None, msg: mqtt.MQTTMessage) -> None:
        parsed = parse_topic(msg.topic)
        if parsed is None:
            return

        raw = msg.payload.decode().strip()
        try:
            value = float(raw)
        except ValueError:
            return  # payload non numérique ("ON"/"OFF", "online"...) — ignoré

        point = (
            Point(parsed.measurement)
            .tag("customer", parsed.customer)
            .tag("site", parsed.site)
            .tag("serre", parsed.serre)
            .tag("zone", parsed.zone)
            .field(parsed.field, value)
        )
        write_api.write(bucket=INFLUX_BUCKET, org=INFLUX_ORG, record=point)
        log.debug(
            "← [%s/%s/%s/%s] %s.%s = %s",
            parsed.customer, parsed.site, parsed.serre, parsed.zone,
            parsed.measurement, parsed.field, raw,
        )

    mqttc = mqtt.Client(client_id="serre-collector")
    mqttc.on_connect = on_connect
    mqttc.on_message = on_message
    mqttc.reconnect_delay_set(min_delay=1, max_delay=30)

    def _shutdown(sig: int, frame: object) -> None:
        log.info("Signal %d — arrêt propre (flush InfluxDB)...", sig)
        write_api.close()
        influx.close()
        mqttc.disconnect()
        sys.exit(0)

    signal.signal(signal.SIGINT, _shutdown)
    signal.signal(signal.SIGTERM, _shutdown)

    log.info(
        "Démarrage collector — MQTT=%s:%d | InfluxDB=%s | org=%s | bucket=%s",
        MQTT_BROKER, MQTT_PORT, INFLUX_URL, INFLUX_ORG, INFLUX_BUCKET,
    )
    connect_with_retry(mqttc)
    mqttc.loop_forever(retry_first_connection=True)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Bridge MQTT — relaie les mesures de Mosquitto vers ThingsBoard CE."""

import json
import logging
import os
import signal
import sys
import threading
import time
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

import paho.mqtt.client as mqtt
import yaml
from dotenv import load_dotenv

load_dotenv()

# ── Configuration ──────────────────────────────────────────────────────────────
MQTT_BROKER    = os.getenv("MQTT_BROKER", "localhost")
MQTT_PORT      = int(os.getenv("MQTT_PORT", "1883"))
TB_BROKER      = os.getenv("TB_BROKER", "localhost")
TB_PORT        = int(os.getenv("TB_PORT", "1883"))
CONFIG_PATH    = Path(os.getenv("DEVICES_CONFIG", "config/devices.yaml"))
FLUSH_INTERVAL = float(os.getenv("BUFFER_FLUSH_INTERVAL", "1.0"))
LOG_LEVEL      = os.getenv("LOG_LEVEL", "INFO").upper()

# Topics descendants vers les actionneurs — ne pas relayer vers TB
IGNORED_CATEGORIES = frozenset({"cmd"})

logging.basicConfig(
    level=getattr(logging, LOG_LEVEL, logging.INFO),
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("bridge")


# ── Modèle de données ──────────────────────────────────────────────────────────
@dataclass(frozen=True)
class DeviceKey:
    """Identifiant unique d'une zone — utilisé comme clé de dict et clé de buffer."""
    site: str
    serre: str
    zone: str

    def __str__(self) -> str:
        return f"{self.site}/{self.serre}/{self.zone}"


@dataclass
class Device:
    site: str
    serre: str
    zone: str
    tb_token: str

    @property
    def key(self) -> DeviceKey:
        return DeviceKey(self.site, self.serre, self.zone)


# ── Chargement de la config ────────────────────────────────────────────────────
def load_devices(path: Path) -> dict[DeviceKey, Device]:
    """Charge le mapping site/serre/zone → token ThingsBoard depuis le YAML."""
    if not path.exists():
        raise SystemExit(
            f"Fichier de config introuvable : {path}\n"
            f"Créez-le depuis config/devices.yaml.example"
        )
    with path.open() as f:
        data = yaml.safe_load(f)
    devices: dict[DeviceKey, Device] = {}
    for entry in data.get("devices", []):
        device = Device(
            site=entry["site"],
            serre=entry["serre"],
            zone=entry["zone"],
            tb_token=entry["tb_token"],
        )
        devices[device.key] = device
    log.info("Config chargée : %d device(s)", len(devices))
    return devices


# ── Parsing des topics ─────────────────────────────────────────────────────────
def parse_topic(topic: str) -> tuple[DeviceKey, str] | None:
    """Extrait (DeviceKey, clé_télémétrie) d'un topic serres/...

    Retourne None pour les topics ignorés (cmd/*) ou malformés.

    Exemples :
      serres/lyon/serre1/zone1/air/temperature  → (DeviceKey(...), "air_temperature")
      serres/lyon/serre1/zone1/co2              → (DeviceKey(...), "co2")
      serres/lyon/serre1/zone1/cmd/pompe        → None  (ignoré)
    """
    parts = topic.split("/")
    if len(parts) < 5 or parts[0] != "serres":
        return None

    site, serre, zone, categorie = parts[1], parts[2], parts[3], parts[4]

    if categorie in IGNORED_CATEGORIES:
        return None

    # Construit le nom du champ ThingsBoard : "air_temperature", "co2", "etat_pompe", …
    telemetry_key = "_".join([categorie] + parts[5:]) if len(parts) > 5 else categorie
    return DeviceKey(site=site, serre=serre, zone=zone), telemetry_key


# ── Client ThingsBoard par device ──────────────────────────────────────────────
def make_tb_client(device: Device) -> mqtt.Client:
    """Crée un client MQTT ThingsBoard avec le token du device en username.

    ThingsBoard authentifie les devices par token MQTT (username = token, pas de password).
    Un client séparé par device est nécessaire car paho ne supporte qu'un username par instance.
    """
    client = mqtt.Client(client_id=f"bridge-{device.site}-{device.serre}-{device.zone}")
    client.username_pw_set(device.tb_token, password="")
    client.reconnect_delay_set(min_delay=1, max_delay=30)

    def on_connect(c: mqtt.Client, u: None, flags: dict, rc: int) -> None:
        if rc == 0:
            log.info("TB connecté : %s", device.key)
        else:
            log.error("TB connexion échouée [%s] rc=%d", device.key, rc)

    def on_disconnect(c: mqtt.Client, u: None, rc: int) -> None:
        if rc != 0:
            log.warning("TB déconnecté [%s] rc=%d — reconnexion auto...", device.key, rc)

    client.on_connect = on_connect
    client.on_disconnect = on_disconnect
    # connect_async + loop_start : non-bloquant, reconnecte automatiquement
    client.connect_async(TB_BROKER, TB_PORT, keepalive=60)
    client.loop_start()
    return client


# ── Connexion Mosquitto avec retry ─────────────────────────────────────────────
def connect_with_retry(client: mqtt.Client, host: str, port: int, max_wait: int = 30) -> None:
    """Tente la connexion avec backoff exponentiel plafonné à max_wait s."""
    wait = 1
    deadline = time.time() + max_wait
    while True:
        try:
            client.connect(host, port, keepalive=60)
            return
        except OSError as exc:
            remaining = deadline - time.time()
            if remaining <= 0:
                raise SystemExit(
                    f"Impossible de se connecter à {host}:{port} après {max_wait} s"
                ) from exc
            actual_wait = min(wait, remaining)
            log.warning("Connexion échouée [%s:%d] — retry dans %ds", host, port, int(actual_wait))
            time.sleep(actual_wait)
            wait = min(wait * 2, 10)


# ── Point d'entrée ─────────────────────────────────────────────────────────────
def main() -> None:
    devices = load_devices(CONFIG_PATH)

    log.info("Connexion aux clients ThingsBoard sur %s:%d...", TB_BROKER, TB_PORT)
    tb_clients = {key: make_tb_client(device) for key, device in devices.items()}

    # Buffer thread-safe : clé = DeviceKey, valeur = dict de mesures en attente
    buffer: defaultdict[DeviceKey, dict[str, str]] = defaultdict(dict)
    buffer_lock = threading.Lock()

    # Topics inconnus : avertissement une seule fois par topic pour éviter le flood
    warned_topics: set[str] = set()

    # ── Flush buffer → ThingsBoard ─────────────────────────────────────────────
    def flush_buffer() -> None:
        """Vide le buffer, publie vers ThingsBoard par device, se replanifie."""
        with buffer_lock:
            snapshot = {k: dict(v) for k, v in buffer.items() if v}
            buffer.clear()

        for dev_key, payload in snapshot.items():
            result = tb_clients[dev_key].publish(
                "v1/devices/me/telemetry",
                json.dumps(payload),
                qos=1,
            )
            if result.rc == mqtt.MQTT_ERR_SUCCESS:
                log.info("→ TB [%s] %s", dev_key, payload)
            else:
                log.warning(
                    "Échec publication TB [%s] — %d mesure(s) perdue(s) (TB indisponible ?)",
                    dev_key, len(payload),
                )

        t = threading.Timer(FLUSH_INTERVAL, flush_buffer)
        t.daemon = True
        t.start()

    # ── Callbacks Mosquitto ────────────────────────────────────────────────────
    def on_connect(client: mqtt.Client, userdata: None, flags: dict, rc: int) -> None:
        if rc == 0:
            client.subscribe("serres/#")
            log.info("Mosquitto connecté — abonné à serres/#")
        else:
            log.error("Connexion Mosquitto échouée (rc=%d)", rc)

    def on_message(client: mqtt.Client, userdata: None, msg: mqtt.MQTTMessage) -> None:
        result = parse_topic(msg.topic)
        if result is None:
            return  # cmd/* ou topic malformé — ignoré silencieusement

        dev_key, telemetry_key = result
        if dev_key not in devices:
            if msg.topic not in warned_topics:
                log.warning(
                    "Topic sans device connu : %s — ajouter dans devices.yaml si nécessaire",
                    msg.topic,
                )
                warned_topics.add(msg.topic)
            return

        value = msg.payload.decode().strip()
        with buffer_lock:
            buffer[dev_key][telemetry_key] = value

    # ── Client Mosquitto ───────────────────────────────────────────────────────
    mosquitto = mqtt.Client(client_id="serre-bridge")
    mosquitto.on_connect = on_connect
    mosquitto.on_message = on_message
    # loop_forever gère la reconnexion automatique si Mosquitto redémarre
    mosquitto.reconnect_delay_set(min_delay=1, max_delay=30)

    def _shutdown(sig: int, frame: object) -> None:
        log.info("Signal %d — arrêt propre...", sig)
        mosquitto.disconnect()
        for tb in tb_clients.values():
            tb.disconnect()
        sys.exit(0)

    signal.signal(signal.SIGINT, _shutdown)
    signal.signal(signal.SIGTERM, _shutdown)

    # Premier flush planifié
    t = threading.Timer(FLUSH_INTERVAL, flush_buffer)
    t.daemon = True
    t.start()

    log.info("Connexion à Mosquitto %s:%d...", MQTT_BROKER, MQTT_PORT)
    connect_with_retry(mosquitto, MQTT_BROKER, MQTT_PORT)
    log.info("Bridge démarré — flush toutes les %.1f s", FLUSH_INTERVAL)

    # loop_forever bloque ici et gère la reconnexion Mosquitto automatiquement
    mosquitto.loop_forever(retry_first_connection=True)


if __name__ == "__main__":
    main()

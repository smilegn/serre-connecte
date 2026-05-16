#!/usr/bin/env python3
"""Simulateur ESP32 — publie des données de capteurs réalistes sur MQTT."""

import logging
import math
import os
import random
import signal
import sys
import time
from dataclasses import dataclass
from datetime import datetime

import paho.mqtt.client as mqtt
from dotenv import load_dotenv

load_dotenv()

# ── Configuration ──────────────────────────────────────────────────────────────
BROKER   = os.getenv("MQTT_BROKER", "localhost")
PORT     = int(os.getenv("MQTT_PORT", "1883"))
CUSTOMER = os.getenv("CUSTOMER", "")  # identifiant du client final, ex : c-jean
SITE     = os.getenv("SITE", "")
SERRE    = os.getenv("SERRE", "")
ZONE     = os.getenv("ZONE", "")
INTERVAL = float(os.getenv("INTERVAL_SECONDS", "5"))

if not all([CUSTOMER, SITE, SERRE, ZONE]):
    raise SystemExit(
        "Erreur : CUSTOMER, SITE, SERRE et ZONE doivent être définis dans .env\n"
        "Convention CUSTOMER : préfixe 'c-' + identifiant court (ex: c-jean, c-acme)"
    )

BASE = f"serres/{CUSTOMER}/{SITE}/{SERRE}/{ZONE}"

# ── Topics construits dynamiquement depuis les variables d'environnement ───────
T_AIR_TEMP   = f"{BASE}/air/temperature"
T_AIR_HUM    = f"{BASE}/air/humidite"
T_SOL_HUM    = f"{BASE}/sol/humidite"
T_LUX        = f"{BASE}/lumiere/lux"
T_CO2        = f"{BASE}/co2"
T_STATUS     = f"{BASE}/status"
T_ETAT_POMPE = f"{BASE}/etat/pompe"
T_ETAT_VENT  = f"{BASE}/etat/ventilation"
T_CMD_POMPE  = f"{BASE}/cmd/pompe"
T_CMD_VENT   = f"{BASE}/cmd/ventilation"

# ── Logging ────────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)


# ── État mutable du simulateur ─────────────────────────────────────────────────
@dataclass
class State:
    """Regroupe les variables d'état qui évoluent au fil du temps."""
    soil_humidity: float = 60.0       # % — décroît par séchage, monte à l'arrosage
    watering_end: float | None = None # timestamp UNIX de fin d'arrosage
    ventilation_speed: int = 0        # % PWM courant


state = State()


# ── Fonctions de simulation ────────────────────────────────────────────────────
def compute_temperature(now: datetime) -> float:
    """Cycle sinusoïdal jour/nuit : 18 °C (minuit) → 28 °C (midi).

    Formule : T = 23 + 5·sin(2π·(h−6)/24)
    - Période : 24 h
    - Décalage de phase −6 : sin atteint son maximum (+1) à h=12 (π/2 = 2π·6/24) ✓
    - Bruit gaussien σ=0.3 °C pour simuler les variations réelles
    """
    h = now.hour + now.minute / 60 + now.second / 3600
    base = 23.0 + 5.0 * math.sin(2 * math.pi * (h - 6) / 24)
    return round(base + random.gauss(0, 0.3), 1)


def compute_air_humidity(temp: float) -> float:
    """Humidité air inversement proportionnelle à la température (40–80 %).

    Relation linéaire : 18 °C → 80 %, 28 °C → 40 % (pente : −4 %/°C).
    """
    hum = 80.0 - (temp - 18.0) * 4.0
    hum = max(40.0, min(80.0, hum))
    return round(hum + random.gauss(0, 1.0), 1)


def compute_luminosity(now: datetime) -> int:
    """Demi-sinusoïde entre 6 h et 18 h, 0 lux la nuit.

    Formule : Lux = 50 000·sin(π·(h−6)/12) pour h ∈ [6, 18]
    - Pic à h=12 (midi) : sin(π/2) = 1 → 50 000 lux ✓
    - Bruit proportionnel à l'intensité (3 %) pour simuler passages nuageux
    """
    h = now.hour + now.minute / 60 + now.second / 3600
    if not (6.0 <= h <= 18.0):
        return 0
    lux = 50_000 * math.sin(math.pi * (h - 6) / 12)
    return max(0, int(lux + random.gauss(0, lux * 0.03 + 1)))


def compute_co2() -> int:
    """CO₂ autour de 1 000 ppm, distribution gaussienne σ=80 ppm."""
    return max(400, int(random.gauss(1_000, 80)))


def update_soil_humidity(ts: float) -> float:
    """Gère le séchage progressif et la remontée d'humidité lors d'un arrosage.

    - Séchage : −0.05 %/cycle (≈ −1 %/min à 5 s/cycle)
    - Arrosage : +3.5 %/cycle → atteint ~80 % en 30 s depuis 60 %
    """
    if state.watering_end is not None and ts < state.watering_end:
        state.soil_humidity = min(80.0, state.soil_humidity + 3.5)
    else:
        state.watering_end = None
        state.soil_humidity = max(10.0, state.soil_humidity - 0.05)
    return round(state.soil_humidity, 1)


# ── Connexion avec retry ───────────────────────────────────────────────────────
def connect_with_retry(client: mqtt.Client, max_wait: int = 30) -> None:
    """Tente de se connecter à Mosquitto avec backoff exponentiel plafonné à max_wait s.

    Utile en mode Docker : le simulateur démarre parfois avant que Mosquitto soit prêt,
    même avec depends_on/healthcheck (la fenêtre entre healthy et accept() reste courte).
    """
    wait = 1
    deadline = time.time() + max_wait
    while True:
        try:
            client.connect(BROKER, PORT, keepalive=60)
            return
        except OSError as exc:
            remaining = deadline - time.time()
            if remaining <= 0:
                raise SystemExit(
                    f"Impossible de se connecter à {BROKER}:{PORT} après {max_wait} s"
                ) from exc
            actual_wait = min(wait, remaining)
            log.warning("Connexion échouée — retry dans %ds (%s)", int(actual_wait), exc)
            time.sleep(actual_wait)
            wait = min(wait * 2, 10)


# ── Callbacks MQTT ─────────────────────────────────────────────────────────────
def on_connect(client: mqtt.Client, userdata: None, flags: dict, rc: int) -> None:
    """Souscrit aux topics de commande dès la connexion établie."""
    if rc == 0:
        log.info("Connecté à %s:%d | customer=%s | base : %s", BROKER, PORT, CUSTOMER, BASE)
        client.subscribe(T_CMD_POMPE)
        client.subscribe(T_CMD_VENT)
        log.info("Écoute cmd : %s | %s", T_CMD_POMPE, T_CMD_VENT)
    else:
        log.error("Échec connexion MQTT (code %d)", rc)


def on_message(client: mqtt.Client, userdata: None, msg: mqtt.MQTTMessage) -> None:
    """Traite les commandes pompe et ventilation."""
    payload = msg.payload.decode().strip()
    log.info("← CMD [%s] = %s", msg.topic, payload)

    if msg.topic == T_CMD_POMPE:
        if payload.upper() == "ON":
            state.watering_end = time.time() + 30
            client.publish(T_ETAT_POMPE, "ON")
            log.info("Pompe ON — arrosage pendant 30 s")
        elif payload.upper() == "OFF":
            state.watering_end = None
            client.publish(T_ETAT_POMPE, "OFF")
            log.info("Pompe OFF — arrosage interrompu")

    elif msg.topic == T_CMD_VENT:
        try:
            speed = max(0, min(100, int(payload)))
            state.ventilation_speed = speed
            client.publish(T_ETAT_VENT, str(speed))
            log.info("Ventilation → %d %%", speed)
        except ValueError:
            log.warning("Valeur ventilation invalide : %r", payload)


# ── Publication ────────────────────────────────────────────────────────────────
def publish_telemetry(client: mqtt.Client) -> None:
    """Calcule et publie une salve de mesures simulées."""
    now = datetime.now()
    ts  = time.time()

    temp    = compute_temperature(now)
    air_hum = compute_air_humidity(temp)
    sol_hum = update_soil_humidity(ts)
    lux     = compute_luminosity(now)
    co2     = compute_co2()
    pump    = "ON" if (state.watering_end and ts < state.watering_end) else "OFF"

    for topic, value in [
        (T_AIR_TEMP,   f"{temp:.1f}"),
        (T_AIR_HUM,    f"{air_hum:.1f}"),
        (T_SOL_HUM,    f"{sol_hum:.1f}"),
        (T_LUX,        str(lux)),
        (T_CO2,        str(co2)),
        (T_ETAT_POMPE, pump),
        (T_ETAT_VENT,  str(state.ventilation_speed)),
    ]:
        client.publish(topic, value)

    log.info(
        "→ [%s] T=%.1f°C | Hum_air=%.1f%% | Hum_sol=%.1f%% | Lux=%d | CO2=%d ppm | Pompe=%s | Vent=%d%%",
        CUSTOMER, temp, air_hum, sol_hum, lux, co2, pump, state.ventilation_speed,
    )


# ── Point d'entrée ─────────────────────────────────────────────────────────────
def main() -> None:
    client = mqtt.Client(client_id=f"sim-{CUSTOMER}-{SITE}-{SERRE}-{ZONE}")

    # Last Will Testament : publié par Mosquitto si la connexion est perdue brutalement
    client.will_set(T_STATUS, payload="offline", qos=1, retain=True)

    client.on_connect = on_connect
    client.on_message = on_message

    def _shutdown(sig: int, frame: object) -> None:
        log.info("Signal %d reçu — déconnexion propre...", sig)
        client.publish(T_STATUS, "offline", retain=True)
        time.sleep(0.3)
        client.disconnect()
        sys.exit(0)

    signal.signal(signal.SIGINT, _shutdown)
    signal.signal(signal.SIGTERM, _shutdown)

    log.info(
        "Démarrage — customer=%s  site=%s  serre=%s  zone=%s  intervalle=%.0fs",
        CUSTOMER, SITE, SERRE, ZONE, INTERVAL,
    )
    log.info("Connexion à %s:%d...", BROKER, PORT)
    connect_with_retry(client)
    client.loop_start()

    time.sleep(1.0)  # laisser on_connect s'exécuter avant la première publication
    client.publish(T_STATUS, "online", retain=True)

    while True:
        publish_telemetry(client)
        time.sleep(INTERVAL)


if __name__ == "__main__":
    main()

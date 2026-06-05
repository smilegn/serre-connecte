# Guide de démarrage — Dev local

> Ce document contient les instructions techniques pour lancer la stack en local.
> Pour la vue d'ensemble du projet, voir [README.md](../README.md).

## Architecture de développement

```
ESP32 (terrain)          PC local (Docker)
────────────────         ──────────────────────────────────────────────────────
SHT31 (T°/humidité) ─┐                         ┌──► Bridge    ──► ThingsBoard (9090)
Capteur sol         ──┼──MQTT──► Mosquitto ─────┤
BH1750 (luminosité) ─┘              ▲           └──► Collector ──► InfluxDB ──► Grafana (3000)
                                    │
Pompe / Ventilateur ◄───cmd/*───────┴─────────────── Node-RED (1880)
                                                      (seuils, délais, règles)

[Pendant le dev] Simulateur Python ──► remplace l'ESP32
```

## Profils Docker Compose

Tous les profils sont dans `dev/docker-compose.yml`.

| Profil | Services | Commande |
|--------|----------|----------|
| *(aucun)* | Mosquitto seul | `docker compose up -d` |
| `tb` | + ThingsBoard + Bridge + Node-RED | `docker compose --profile tb up -d` |
| `analytics` | + InfluxDB + Grafana + Collector | `docker compose --profile analytics up -d` |
| `sim` | + 3 simulateurs ESP32 | `docker compose --profile sim up -d` |
| `firmware` | + ESPHome dashboard | `docker compose --profile firmware up -d` |

## Démarrage rapide

```bash
cd dev

# Stack complète de développement
docker compose --profile sim --profile tb --profile analytics up -d

# Suivre les logs
docker compose logs --tail=50 -f serre-bridge

# Observer les messages MQTT
.\scripts\test-mqtt.ps1       # Windows PowerShell
bash scripts/test-mqtt.sh     # Linux / macOS / WSL
```

> **Avant le profil `tb`** : copier `bridge/config/devices.yaml.example`
> vers `bridge/config/devices.yaml` et renseigner les tokens ThingsBoard.

## URLs des interfaces

| Service | URL | Credentials dev |
|---------|-----|-----------------|
| ThingsBoard | http://localhost:9090 | sysadmin@thingsboard.org / sysadmin |
| Grafana | http://localhost:3000 | admin / Grafana2026! |
| InfluxDB | http://localhost:8086 | admin / Influx2026! |
| Node-RED | http://localhost:1880 | — |
| ESPHome | http://localhost:6052 | admin / Esphome2026! |

## Matériel cible (ESP32)

- **ESP32-WROOM-32** — microcontrôleur WiFi/BT
- **SHT31** — température & humidité de l'air (I²C)
- **Capteur sol capacitif** — humidité du sol (ADC)
- **BH1750** — luminosité (I²C)
- Pompe d'irrigation + relais, ventilateur + relais

Firmware : **ESPHome** (YAML déclaratif → C++ compilé).
Test sans matériel : [docs/esphome-wokwi-test.md](esphome-wokwi-test.md)

## Ajouter un simulateur (nouveau customer/zone)

Copier un bloc `simulator-*` dans `dev/docker-compose.yml` et ajuster
les variables `CUSTOMER`, `SITE`, `SERRE`, `ZONE`.

## Convention MQTT topics

```
serres/<customer>/<site>/<serre>/<zone>/<catégorie>/<mesure>

Exemples :
serres/c-jean/lyon/serre1/zone1/air/temperature     # float, °C
serres/c-jean/lyon/serre1/zone1/sol/humidite        # float, %
serres/c-jean/lyon/serre1/zone1/cmd/pompe           # "ON"/"OFF"
```

Documentation complète : [mqtt-topics.md](mqtt-topics.md)

## Analytics admin (InfluxDB + Grafana)

```bash
docker compose --profile analytics up -d
```

Le dashboard **"Serre — Vue d'ensemble"** est disponible dès le démarrage.
Filtres `$customer` et `$site` pour cibler un sous-ensemble de clients.

Documentation : [influxdb-grafana-setup.md](influxdb-grafana-setup.md)

## Étapes de déploiement

- [x] Étape 1 — Structure projet + Mosquitto
- [x] Étape 2 — Simulateur Python ESP32
- [x] Étape 3 — ThingsBoard CE
- [x] Étape 4 — Bridge MQTT → ThingsBoard
- [x] Étape 5 — Node-RED (logique de contrôle)
- [x] Étape 6 — Architecture multi-customer SaaS
- [x] Étape 7 — InfluxDB + Grafana
- [x] Étape 8 — Architecture distribuée multi-sites (doc ✓)
- [x] Étape 9 — ESPHome : service Docker + config zone1

## Structure du dépôt

```
serre-connecte/
├── cloud/          # Stack Docker VPS (production)
├── edge/           # Stack Docker RPi (site client)
├── firmware/       # Configs ESPHome par zone (YAML → C++)
├── bridge/         # Service Python — MQTT → ThingsBoard
├── collector/      # Service Python — MQTT → InfluxDB
├── simulator/      # Simulateurs Python — remplacent ESP32 en dev
├── docs/           # Documentation complète
└── dev/            # Stack Docker locale (dev uniquement)
    ├── docker-compose.yml
    └── docker/     # Volumes des services
```

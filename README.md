# Serre Connectée — Projet AIoT

Système de serre connectée local-first : acquisition de données environnementales,
pilotage automatique de l'irrigation et de la ventilation, dashboards en temps réel.

## Architecture

```
ESP32 (terrain)          PC local (Docker)
─────────────            ──────────────────────────────────────────────────────
SHT31 (T°/humidité) ─┐
Capteur sol capacitif─┤──MQTT──► Mosquitto ──► ThingsBoard CE (règles & alertes)
BH1750 (luminosité) ─┘              │
Pompe d'irrigation  ◄───────────────┤──► Node-RED (logique de contrôle)
Ventilateur         ◄───────────────┘
                                    │
                               InfluxDB (stockage TS)
                                    │
                               Grafana (dashboards)
```

## Stack technique

| Service | Rôle | Port |
|---|---|---|
| **Mosquitto 2.0** | Broker MQTT | 1883 |
| **ThingsBoard CE** | Plateforme IoT (règles, alertes, device management) | 8080 |
| **Node-RED** | Logique de contrôle automatisé | 1880 |
| **InfluxDB** | Base de données séries temporelles | 8086 |
| **Grafana** | Dashboards & visualisation | 3000 |
| **Simulateur Python** | Remplace l'ESP32 pendant le développement | — |

## Matériel cible (ESP32)

- **ESP32-WROOM-32** — microcontrôleur WiFi/BT
- **SHT31** — température & humidité de l'air (I²C)
- **Capteur sol capacitif** — humidité du sol (ADC)
- **BH1750** — luminosité (I²C)
- Pompe d'irrigation + relais
- Ventilateur + relais

## Topics MQTT

```
serre/capteurs/temperature       # °C
serre/capteurs/humidite_air      # %RH
serre/capteurs/humidite_sol      # % (0-100)
serre/capteurs/luminosite        # lux

serre/actionneurs/pompe          # "ON" / "OFF"
serre/actionneurs/ventilation    # "ON" / "OFF"
```

## Structure du dépôt

```
serre-connectee/
├── docker/
│   └── mosquitto/          # Config Mosquitto
├── simulator/              # Simulateur ESP32 (Python)
├── esp32/                  # Firmware MicroPython / Arduino
├── node-red/               # Flows Node-RED exportés
├── docs/                   # Documentation, schémas
├── scripts/                # Scripts utilitaires
└── docker-compose.yml
```

## Démarrage rapide

```bash
# Lancer Mosquitto
docker compose up -d

# Vérifier les logs
docker compose logs -f mosquitto

# Tester le broker (nécessite mosquitto-clients)
mosquitto_sub -h localhost -t "serre/#" -v
mosquitto_pub -h localhost -t "serre/capteurs/temperature" -m "22.5"
```

## Déploiement par étapes

- [x] **Étape 1** — Structure projet + Mosquitto
- [ ] **Étape 2** — Simulateur Python ESP32
- [ ] **Étape 3** — ThingsBoard CE + intégration MQTT
- [ ] **Étape 4** — InfluxDB + Grafana
- [ ] **Étape 5** — Node-RED (logique de contrôle)
- [ ] **Étape 6** — Firmware ESP32 réel

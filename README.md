# Serre Connectée — Projet AIoT

Système de serre connectée local-first : acquisition de données environnementales,
pilotage automatique de l'irrigation et de la ventilation, dashboards en temps réel.

Conçu pour supporter **plusieurs sites géographiques**, chacun contenant **plusieurs serres**,
chaque serre divisée en **plusieurs zones** avec ses propres capteurs et actionneurs.

## Architecture

```
ESP32 (terrain)          PC local (Docker)
────────────────         ──────────────────────────────────────────────────────
SHT31 (T°/humidité) ─┐                         ┌──► Bridge ──► ThingsBoard (9090)
Capteur sol         ──┼──MQTT──► Mosquitto ─────┤
BH1750 (luminosité) ─┘              ▲           └──► InfluxDB ──► Grafana (3000)
                                    │
Pompe / Ventilateur ◄───cmd/*───────┴─────────────── Node-RED (1880)
                                                      (seuils, délais, règles)

[Pendant le dev] Simulateur Python ──► remplace l'ESP32
```

**Flux de données**

```
Capteurs ──► Mosquitto ──► Bridge ──► ThingsBoard  (visualisation, alertes)
                 │
             Node-RED  (décision : seuils, cooldowns, règles)
                 │
             Mosquitto ──► Actionneurs  (pompe ON/OFF, ventilation 0-100%)
```

## Stack technique

| Service | Rôle | Port |
|---|---|---|
| **Mosquitto 2.0** | Broker MQTT | 1883 |
| **ThingsBoard CE** | Plateforme IoT (règles, alertes, device management) | 9090 (UI), 1884 (MQTT) |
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

## Architecture multi-customer (SaaS)

Chaque agriculteur (customer) est isolé : il ne voit que ses propres serres
dans l'app mobile ThingsBoard. Le Tenant Admin supervise l'ensemble.

```
Customer (c-jean)                Customer (c-acme)
└── Site (lyon)                  └── Site (marseille)
    └── Serre (serre1)               └── Serre (tunnel-nord)
        ├── Zone (zone1)                 └── Zone (zone1)
        └── Zone (zone-tomates)
```

> **App mobile** : ThingsBoard IoT Dashboard (Android / iOS).
> Se connecter avec les credentials du customer — seules ses serres apparaissent.

> **Node-RED** : les flows créés à l'étape 5 utilisent l'ancienne convention de topics
> (sans customer). Les mettre à jour manuellement dans l'UI Node-RED (http://localhost:1880)
> après la migration. Voir `scripts/setup-customers.md` → Étape 8 pour la table de correspondance.

## Convention de Topics MQTT — multi-customer

Structure : `serres/<customer>/<site>/<serre>/<zone>/<categorie>/<mesure>`

```
serres/c-jean/lyon/serre1/zone1/air/temperature   # float, °C
serres/c-jean/lyon/serre1/zone1/air/humidite       # float, %RH
serres/c-jean/lyon/serre1/zone1/sol/humidite       # float, %
serres/c-jean/lyon/serre1/zone1/lumiere/lux        # int, lux
serres/c-jean/lyon/serre1/zone1/co2                # int, ppm
serres/c-jean/lyon/serre1/zone1/status             # "online"/"offline" (retained, LWT)
serres/c-jean/lyon/serre1/zone1/etat/pompe         # "ON"/"OFF"
serres/c-jean/lyon/serre1/zone1/etat/ventilation   # int, % PWM
serres/c-jean/lyon/serre1/zone1/cmd/pompe          # commande : "ON"/"OFF"
serres/c-jean/lyon/serre1/zone1/cmd/ventilation    # commande : int 0-100
```

Documentation complète : [docs/mqtt-topics.md](docs/mqtt-topics.md)

## Structure du dépôt

```
serre-connectee/
├── docker/
│   ├── mosquitto/          # Config Mosquitto (mosquitto.conf)
│   └── thingsboard/        # Volumes TB (data/, logs/) — exclus de git
├── bridge/                 # Bridge Mosquitto → ThingsBoard (Python)
│   ├── bridge.py
│   ├── config/
│   │   ├── devices.yaml.example  # Template (versionné)
│   │   └── devices.yaml          # Tokens réels (gitignore — à créer)
├── simulator/              # Simulateur ESP32 (Python)
│   ├── simulator.py
│   ├── requirements.txt
│   ├── .env.example
│   └── README.md
├── esp32/                  # Firmware MicroPython / Arduino (à venir)
├── node-red/               # Flows Node-RED exportés (à venir)
├── docs/
│   └── mqtt-topics.md      # Convention de topics MQTT
├── scripts/                # Scripts utilitaires
└── docker-compose.yml
```

## Démarrage rapide

```bash
# Mosquitto seul
docker compose up -d

# Mosquitto + ThingsBoard
docker compose --profile tb up -d

# Tout le stack : Mosquitto + ThingsBoard + 3 simulateurs
docker compose --profile sim --profile tb up -d

# Suivre les logs en temps réel
docker compose --profile sim --profile tb logs -f

# Observer les messages MQTT (dans un autre terminal)
.\scripts\test-mqtt.ps1          # Windows
bash scripts/test-mqtt.sh        # Linux / macOS / WSL
```

> Les profils Docker Compose permettent de choisir ce qui démarre :
> - Pas de profil → **Mosquitto seul**
> - `--profile tb` → **+ ThingsBoard** (9090) + **Bridge** + **Node-RED** (1880)
> - `--profile sim` → **+ les simulateurs ESP32**
> - Les deux ensemble → **stack complet**

Pour le mode Python local ou ajouter une 4e zone, voir [simulator/README.md](simulator/README.md).

> **Avant de lancer le profil `tb`** : renseigner les tokens ThingsBoard dans
> `bridge/config/devices.yaml` (copier depuis `bridge/config/devices.yaml.example`).
> Sans tokens valides, le bridge démarre mais ne peut pas authentifier les devices.

## Déploiement par étapes

- [x] **Étape 1** — Structure projet + Mosquitto
- [x] **Étape 2** — Simulateur Python ESP32
- [x] **Étape 3** — ThingsBoard CE déployé
- [x] **Étape 4** — Bridge MQTT Mosquitto → ThingsBoard
- [x] **Étape 5** — Node-RED (logique de contrôle)
- [ ] **Étape 6** — Architecture multi-customer (SaaS)
- [ ] **Étape 7** — InfluxDB + Grafana
- [ ] **Étape 8** — Firmware ESP32 réel

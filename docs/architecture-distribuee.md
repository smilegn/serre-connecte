# Architecture distribuée multi-sites

## Vue d'ensemble

Le système est organisé en 3 niveaux hiérarchiques. Chaque niveau est autonome
par rapport aux niveaux supérieurs — un site continue de fonctionner sans internet.

## a) Schéma global

```
                ┌───────────────────────────────────────────────────┐
                │            NIVEAU CENTRAL  (VPS Cloud)            │
                │                                                   │
                │   [Mosquitto :8883 TLS]                           │
                │       ├──► [Bridge TB] ──► [ThingsBoard :9090]    │
                │       └──► [Collector] ──► [InfluxDB] ──► [Grafana]
                │                                                   │
                │   Sauvegardes → S3 / Backblaze (nuit)             │
                └──────────────┬────────────────────────────────────┘
                               │
                   MQTT over TLS  (port 8883, connexion sortante)
              ┌────────────────┴─────────────────────┐
              │                                      │
┌─────────────┴──────────────┐      ┌────────────────┴───────────────┐
│   NIVEAU EDGE              │      │   NIVEAU EDGE                  │
│   Site Lyon — c-jean       │      │   Site Marseille — c-acme      │
│                            │      │                                │
│  [Mosquitto local :1883]   │      │  [Mosquitto local :1883]       │
│  [Node-RED :1880]          │      │  [Node-RED :1880]              │
│  [InfluxDB local :8086]    │      │  [InfluxDB local :8086]        │
│  [Bridge ──────────────────┼─────►  [Bridge ──────────────────►]  │
└────────────┬───────────────┘      └────────────────┬───────────────┘
             │ MQTT plain / WiFi local               │ MQTT plain / WiFi local
    ┌────────┼────────┐                    ┌─────────┴──────────┐
┌───┴──┐ ┌───┴──┐ ┌───┴──┐           ┌────┴─┐             ┌────┴─┐
│ESP32 │ │ESP32 │ │ESP32 │           │ESP32 │             │ESP32 │
│zone1 │ │zone2 │ │zone3 │           │zone1 │             │zone2 │
└──────┘ └──────┘ └──────┘           └──────┘             └──────┘
```

Diagramme interactif : [`docs/diagrams/architecture-globale.mmd`](diagrams/architecture-globale.mmd)

---

## b) Description de chaque niveau

### Niveau Central (VPS Cloud — unique)

**Matériel recommandé**

| Fournisseur | Instance | vCPU | RAM | Stockage | Prix/mois |
|---|---|---|---|---|---|
| Hetzner | CX32 | 4 | 8 GB | 80 GB SSD | ~14 € |
| OVH | B2-15 | 4 | 15 GB | 100 GB SSD | ~22 € |
| Scaleway | PRO2-S | 3 | 12 GB | 20 GB + volume | ~18 € |

Hetzner CX32 est le meilleur rapport qualité/prix pour démarrer.
Passer à CX42 (8 vCPU, 16 GB) au-delà de 20 sites actifs.

**Services Docker**

| Service | Rôle | Port exposé |
|---|---|---|
| Mosquitto central | Broker MQTT TLS (point d'entrée des bridges Edge) | 8883 (TLS) |
| Bridge TB | Relaie Mosquitto → ThingsBoard (device mgmt) | interne |
| Collector | Relaie Mosquitto → InfluxDB (analytics) | interne |
| ThingsBoard CE | Device management, alertes, app mobile customer | 443 (HTTPS) |
| InfluxDB | Séries temporelles long terme | interne |
| Grafana | Dashboards admin cross-customer | 443 (HTTPS via reverse proxy) |

**Accessibilité**

- HTTPS via reverse proxy Nginx ou Traefik + Let's Encrypt
- MQTT TLS sur port 8883 uniquement (pas 1883)
- SSH restreint à la plage IP de l'admin (ou Tailscale)
- Sauvegardes nocturnes via `rclone` vers S3/Backblaze B2

---

### Niveau Edge (1 par site géographique)

**Matériel recommandé**

| Nb zones/site | Matériel | RAM | Notes |
|---|---|---|---|
| 1–5 | Raspberry Pi Zero 2 W | 512 MB | Suffisant pour quelques ESP32 |
| 6–15 | Raspberry Pi 4 (2 GB) | 2 GB | Confortable |
| 16–30 | Raspberry Pi 5 (4 GB) | 4 GB | Recommandé production |
| 30+ | Mini-PC x86 (Intel N100) | 8–16 GB | ~100 € |

**Services Docker (edge-stack)**

| Service | Rôle | Profil |
|---|---|---|
| Mosquitto local | Broker MQTT LAN (plaintext, WiFi privé) | toujours actif |
| Node-RED | Logique de contrôle locale (irrigation, ventilation) | toujours actif |
| InfluxDB local | Tampon court terme (7 jours), données offline | toujours actif |
| Bridge MQTT | Forward serres/<customer>/<site>/# vers Central | toujours actif |
| Collector local | Écrit dans InfluxDB local (analytics site) | toujours actif |

**Résilience offline**

La logique de contrôle critique (seuils d'arrosage, ventilation) tourne dans Node-RED **local**.
Si internet est coupé :
- ESP32 continuent de publier sur Mosquitto local ✓
- Node-RED continue d'envoyer les commandes ✓
- InfluxDB local continue d'enregistrer ✓
- Bridge MQTT bufferise les messages (`max_queued_messages 1000`) et les rejoue à la reconnexion ✓

**Connexion internet**

WiFi via le routeur du site, ou clé 4G USB en backup.
La connexion n'est utilisée que pour le bridge vers Central — pas de latence critique.

---

### Niveau Capteur (ESP32 par zone)

**Matériel**

| Modèle | Usage | Prix |
|---|---|---|
| ESP32-WROOM-32 | Standard — T°, humidité, sol, luminosité | ~3–5 € |
| ESP32-S3 | Vision (caméra) — futur | ~5–8 € |
| ESP32-C3 | Ultra low-power | ~2–4 € |

**Firmware Rust (esp-idf-svc)**

- Configuration embarquée via NVS : `customer`, `site`, `serre`, `zone`, `wifi_ssid`, `wifi_password`, `mqtt_broker`
- Topics MQTT construits dynamiquement au démarrage depuis NVS
- Deep sleep entre mesures (configurable — 5 s par défaut, 60 s en batterie)
- Last Will Testament (LWT) publié automatiquement par Mosquitto si connexion perdue

---

## c) Flux de données détaillé

```
┌─────────────────────────────────────────────────────────────────────────────┐
│  FLUX NORMAL (internet disponible)                                          │
│                                                                             │
│  ESP32 ──MQTT plain──► Mosquitto Edge ──bridge TLS──► Mosquitto Central    │
│                              │                               │              │
│                          Node-RED                      Bridge TB ──► ThingsBoard
│                          (seuils)                      Collector ──► InfluxDB
│                              │                                              │
│                         cmd/pompe ──► ESP32 ──► Pompe ON                   │
└─────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────┐
│  FLUX OFFLINE (internet coupé)                                              │
│                                                                             │
│  ESP32 ──MQTT plain──► Mosquitto Edge                                       │
│                              │                                              │
│                          Node-RED (fonctionne en autonomie)                 │
│                          InfluxDB local (continue d'enregistrer)            │
│                          Bridge MQTT (bufferise, max 1000 messages)         │
│                              │                                              │
│  ← Internet rétabli →   Bridge MQTT rejoue les messages bufferisés         │
└─────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────┐
│  FLUX ANALYTIQUE (admin)                                                    │
│                                                                             │
│  InfluxDB local ──► (export quotidien) ──► InfluxDB Central                │
│  InfluxDB Central ──► Grafana ──► Dashboard admin cross-customer            │
└─────────────────────────────────────────────────────────────────────────────┘
```

Diagramme MQTT publish/subscribe : [`docs/diagrams/flux-mqtt.mmd`](diagrams/flux-mqtt.mmd)

---

## d) Configuration du bridge MQTT

Le bridge est configuré côté Edge dans le `mosquitto.conf` du Raspberry Pi.

### Template `mosquitto.conf` Edge

```conf
# ── Écoute locale (ESP32 et services Edge) ────────────────────────────────────
listener 1883
allow_anonymous true   # WiFi privé du site — les ESP32 n'ont pas de credentials

# ── Bridge vers Mosquitto central ─────────────────────────────────────────────
# CUSTOMER et SITE sont substitués par envsubst au démarrage du container.

connection bridge-to-central
address ${CENTRAL_MQTT_HOST}:8883
clientid bridge-${CUSTOMER}-${SITE}

# Télémétrie : local → central (out)
topic serres/${CUSTOMER}/${SITE}/# out 1 "" ""

# Commandes : central → local (in) — ex: cmd depuis ThingsBoard ou alerte Grafana
topic serres/${CUSTOMER}/${SITE}/+/+/+/cmd/# in 1 "" ""

# TLS serveur (vérifie le certificat du central)
bridge_tls_insecure false
bridge_cafile /mosquitto/certs/ca.crt

# Authentification : username/password par site
# (ou certificat client pour la production)
remote_username bridge-${CUSTOMER}-${SITE}
remote_password ${BRIDGE_PASSWORD}

# Comportement de reconnexion
try_private false
restart_timeout 10
cleansession false
queue_qos0_messages false
max_queued_messages 1000
```

> **Variable substitution** : Mosquitto ne supporte pas `${VAR}` nativement.
> Le Dockerfile Edge utilise `envsubst` pour générer le fichier final au démarrage :
> ```dockerfile
> ENTRYPOINT ["sh", "-c", "envsubst < /template/mosquitto.conf > /mosquitto/config/mosquitto.conf && mosquitto -c /mosquitto/config/mosquitto.conf"]
> ```

### `.env` Edge (par site)

```bash
CUSTOMER=c-jean
SITE=lyon
CENTRAL_MQTT_HOST=mqtt.serres-saas.com
BRIDGE_PASSWORD=<générer avec openssl rand -hex 32>
```

### Ajouter un nouveau site sur le Central

```bash
# 1. Générer un password bridge
openssl rand -hex 32 > /tmp/bridge-c-jean-lyon.pwd

# 2. Ajouter dans le password_file Mosquitto central
docker exec serre-mosquitto-central \
  mosquitto_passwd -b /mosquitto/config/passwd \
  bridge-c-jean-lyon $(cat /tmp/bridge-c-jean-lyon.pwd)

# 3. Recharger Mosquitto central sans downtime
docker exec serre-mosquitto-central kill -HUP 1

# 4. Communiquer le password à l'admin Edge (canal sécurisé)
```

---

## e) Isolation réseau

### Topologie recommandée par site

```
Internet
    │
  Routeur/Box (NAT)
    │
    ├── VLAN 10 — Management  (192.168.10.0/24)
    │       └── Raspberry Pi (port eth0)
    │           SSH, Docker, Node-RED UI, InfluxDB UI
    │
    └── VLAN 20 — IoT  (192.168.20.0/24)
            ESP32 (WiFi AP dédié)
            Mosquitto local écoute sur eth0:1883 (accessible depuis VLAN IoT)
```

**Règles de pare-feu**

| Source | Destination | Port | Action |
|---|---|---|---|
| ESP32 (VLAN IoT) | Raspberry Pi (Mosquitto) | 1883 TCP | ✓ AUTORISER |
| Raspberry Pi | Internet (Central) | 8883 TCP | ✓ AUTORISER (sortant) |
| Internet | Raspberry Pi | Tout | ✗ BLOQUER (pas d'IP publique) |
| VLAN IoT | VLAN Management | Tout | ✗ BLOQUER |

**Accès distant (admin)**

Tailscale (recommandé pour le MVP) :
```bash
# Sur le Raspberry Pi
curl -fsSL https://tailscale.com/install.sh | sh
tailscale up --auth-key=<votre-auth-key>
# → Accessible depuis votre PC via son IP Tailscale (100.x.x.x)
```

WireGuard est une alternative si vous souhaitez auto-héberger le VPN sur le VPS Central.

> Les Raspberry Pi n'ont **jamais** d'IP publique.
> Seul le VPS Central est exposé sur Internet (ports 443 et 8883).

---

## f) Déploiement d'un nouveau site — procédure pas à pas

Diagramme de séquence : [`docs/diagrams/deploiement-site.mmd`](diagrams/deploiement-site.mmd)

### Étape 1 — Préparer le Raspberry Pi

```bash
# Flasher Raspberry Pi OS Lite 64-bit (sans bureau)
# Via Raspberry Pi Imager — activer SSH, configurer WiFi management
rpi-imager

# Première connexion SSH
ssh pi@<ip-rpi>
sudo apt-get update && sudo apt-get install -y docker.io docker-compose-plugin git
```

### Étape 2 — Déployer l'Edge Stack

```bash
git clone https://github.com/votre-org/serre-edge-stack /opt/serre-edge
cd /opt/serre-edge
cp .env.example .env
nano .env  # renseigner CUSTOMER, SITE, CENTRAL_MQTT_HOST, BRIDGE_PASSWORD
docker compose up -d
```

### Étape 3 — Créer les credentials bridge sur le Central

```bash
# Sur le VPS Central
openssl rand -hex 32 > /tmp/pwd.txt
docker exec serre-mosquitto-central \
  mosquitto_passwd -b /mosquitto/config/passwd bridge-${CUSTOMER}-${SITE} $(cat /tmp/pwd.txt)
docker exec serre-mosquitto-central kill -HUP 1
# Transmettre le contenu de /tmp/pwd.txt à l'admin Edge (canal chiffré)
```

### Étape 4 — Vérifier la connexion bridge

```bash
# Sur le Central — surveiller les connexions
docker exec serre-mosquitto-central mosquitto_sub -h localhost -t '$SYS/broker/clients/#' -v

# Sur l'Edge — surveiller le bridge
docker compose logs -f mosquitto
# → "bridge-to-central: connection established"
```

### Étape 5 — Flasher les ESP32 du site

```bash
# Pour chaque ESP32 (zone1, zone2, etc.)
# 1. Générer la partition NVS
python nvs_partition_gen.py generate nvs_zone1.csv nvs_zone1.bin 0x6000

# 2. Flasher firmware + config
espflash flash --monitor firmware.elf
espflash write-bin 0x9000 nvs_zone1.bin
```

### Étape 6 — Vérifier la remontée des données

```bash
# Sur le Central
docker exec serre-mosquitto-central \
  mosquitto_sub -h localhost -t "serres/${CUSTOMER}/${SITE}/#" -v
# → serres/c-jean/lyon/serre1/zone1/air/temperature 24.3
```

Vérifier dans ThingsBoard : Devices → zone correspondante → Latest telemetry.

### Étape 7 — Tester le mode offline

```bash
# Couper la connexion sortante (simulation)
sudo iptables -I OUTPUT -p tcp --dport 8883 -j DROP

# Vérifier que les ESP32 continuent localement
docker exec serre-mosquitto-local mosquitto_sub -h localhost -t "serres/#" -v

# Rétablir la connexion
sudo iptables -D OUTPUT -p tcp --dport 8883 -j DROP

# Les messages bufferisés se rejouent automatiquement
docker compose logs -f mosquitto
# → "bridge-to-central: reconnecting..."
# → "bridge-to-central: connection established"
```

---

## g) Matrice des responsabilités

| Tâche | Edge | Central |
|---|---|---|
| Acquisition capteurs (lecture ESP32) | ✓ | — |
| Logique irrigation / ventilation | ✓ | — |
| Historique court terme (7 jours) | ✓ | — |
| Historique long terme (années) | — | ✓ |
| Dashboard customer (app mobile) | — | ✓ |
| Analytics admin / IA prédictive | — | ✓ |
| Alertes critiques temps réel | ✓ | ✓ (Telegram via Central) |
| Mise à jour OTA firmware ESP32 | ✓ (relay local) | ✓ (origine du binaire) |
| Sauvegarde données | ✓ (InfluxDB local) | ✓ (S3/Backblaze) |
| Gestion des customers / users | — | ✓ (ThingsBoard) |

---

## h) Versions et scalabilité

| Nb sites | Nb zones total | Edge | Central |
|---|---|---|---|
| 1 | 1–5 | RPi Zero 2 W | PC local (dev) |
| 1 | 6–20 | RPi 4 2 GB | VPS 2 vCPU, 4 GB |
| 1–3 | 20–60 | RPi 5 4 GB | VPS 4 vCPU, 8 GB |
| 4–10 | 60–200 | RPi 5 / Mini-PC | VPS 8 vCPU, 16 GB |
| 10–50 | 200–1000 | Mini-PC | VPS dédié ou k3s |
| 50+ | 1000+ | Mini-PC | Kubernetes (k8s) |

**Goulot d'étranglement ThingsBoard** : ThingsBoard CE est monothread sur certains traitements.
Au-delà de 500 devices actifs, envisager ThingsBoard Professional ou une instance dédiée par région.

**InfluxDB Central** : au-delà de ~700 points/s, configurer un downsampling automatique
(Flux Tasks) : 1 point/min après 7 jours, 1 point/h après 30 jours.

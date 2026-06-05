# Serre Connectée AIoT — Instructions pour Claude Code

## Vision du projet

SaaS multi-tenant de supervision et d'automatisation de serres agricoles.
Les agriculteurs sont les clients (ex: c-jean, c-acme) — chaque client a ses propres
capteurs ESP32 et un Raspberry Pi on-premise (Edge), reliés à un Cloud mutualisé.
Moi (Lansana) = admin. Ajouter un client = configuration pure, pas de nouveau déploiement.

---

## Stack technique

| Couche | Technologie | Usage |
|--------|-------------|-------|
| Firmware capteurs | ESPHome YAML | Télémétrie ESP32 → MQTT, OTA, reconnexion |
| Simulation | Python 3.11 | Simulateur ESP32 (dev sans matériel) |
| Broker MQTT | Mosquitto 2.0 | Point central de messagerie |
| Bridge | Python 3.11 | Relaie MQTT → ThingsBoard CE |
| Collector | Python 3.11 | Relaie MQTT → InfluxDB (séries temporelles) |
| IoT Platform | ThingsBoard CE | App mobile clients, alertes, dashboards customer |
| Time-series DB | InfluxDB 2.7 | Historique long terme, analyse |
| Dashboards admin | Grafana | Vue cross-customer pour l'admin |
| Logique Edge | Node-RED | Règles irrigation/ventilation sur le RPi |
| Orchestration | Docker Compose | Profils par usage (voir ci-dessous) |

---

## Architecture (3 niveaux)

```
CLOUD (VPS unique — mutualisé)
  Mosquitto :8883 TLS
    ├─► bridge   (Python) ──► ThingsBoard :9090   (app clients)
    └─► collector(Python) ──► InfluxDB :8086 ──► Grafana :3000
          │ MQTT TLS :8883
EDGE (Raspberry Pi — 1 par site client)
  Mosquitto :1883 (WiFi local)
    ├─► Node-RED :1880  ──► cmd/pompe · cmd/ventilation
    └─► InfluxDB local  (tampon offline 7 jours)
          │ MQTT WiFi
CAPTEURS (ESP32 — 1 par zone)
  ESPHome YAML : déclare capteurs + WiFi + MQTT
  Publie télémétrie · Reçoit commandes cmd/*
```

**Principe multi-tenant :** le Cloud est unique et partagé. L'isolation est
garantie par ThingsBoard (chaque customer ne voit que ses devices) et par les
ACL Mosquitto (`serres/<customer>/#`). c-jean ne voit jamais les données de c-acme.

---

## Convention MQTT topics

```
serres/<customer>/<site>/<serre>/<zone>/<catégorie>/<mesure>
```

| Catégorie | Exemples concrets |
|-----------|-------------------|
| Télémétrie | `serres/c-jean/lyon/serre1/zone1/air/temperature` |
| | `serres/c-jean/lyon/serre1/zone1/sol/humidite` |
| | `serres/c-jean/lyon/serre1/zone1/lumiere/lux` |
| État | `serres/c-acme/marseille/tunnel-nord/zone1/etat/pompe` |
| Commandes | `serres/c-acme/marseille/tunnel-nord/zone1/cmd/pompe` |
| Préds (Phase 4) | `serres/c-jean/lyon/serre1/zone1/predictions/besoin-eau` |

**Règle absolue :** ne jamais modifier cette convention sans mettre à jour
`docs/mqtt-topics.md`, le simulateur, et les flows Node-RED en même temps.

---

## Profils Docker Compose (`dev/docker-compose.yml`)

| Profil | Services inclus | Commande |
|--------|-----------------|----------|
| *(aucun)* | Mosquitto seul | `docker compose up -d` |
| `tb` | + ThingsBoard + Bridge + Node-RED | `docker compose --profile tb up -d` |
| `analytics` | + InfluxDB + Grafana + Collector | `docker compose --profile analytics up -d` |
| `sim` | + 3 simulateurs (c-jean×2, c-acme×1) | `docker compose --profile sim up -d` |
| `firmware` | + ESPHome dashboard | `docker compose --profile firmware up -d` |

**Stack complète (dev) :**
```bash
cd dev
docker compose --profile tb --profile analytics --profile sim up -d
```

---

## Commandes courantes

```bash
# Depuis dev/
docker compose --profile tb --profile analytics --profile sim up -d   # tout démarrer
docker compose logs --tail=50 serre-bridge                             # logs d'un service
docker compose down                                                    # arrêter

# Test MQTT (pub/sub)
docker exec serre-mosquitto mosquitto_sub -t "serres/#" -v
docker exec serre-mosquitto mosquitto_pub -t "serres/c-jean/lyon/serre1/zone1/air/temperature" -m "22.5"

# Scripts de test
./dev/scripts/test-mqtt.sh       # Linux/Mac
./dev/scripts/test-mqtt.ps1      # Windows PowerShell

# ESPHome (compiler firmware)
docker compose --profile firmware up -d    # UI sur http://localhost:6052
```

**Ports des UIs :**
- ThingsBoard : http://localhost:9090 (sysadmin@thingsboard.org / sysadmin)
- Grafana : http://localhost:3000 (admin / Grafana2026!)
- InfluxDB : http://localhost:8086 (admin / Influx2026!)
- Node-RED : http://localhost:1880
- ESPHome : http://localhost:6052 (admin / Esphome2026!)

---

## Structure du projet

```
serre-connecte/
├── bridge/          # Service Python : MQTT → ThingsBoard (tokens dans config/devices.yaml)
├── collector/       # Service Python : MQTT → InfluxDB (tags : customer/site/serre/zone)
├── simulator/       # Simulateur Python des ESP32 (publie télémétrie fictive)
├── firmware/        # YAML ESPHome par zone (secrets dans secrets.yaml — non commité)
│   ├── common/base.yaml              # Config commune à tous les ESP32
│   └── zone1-c-jean-lyon.yaml        # Config spécifique zone
├── cloud/           # docker-compose.yml production Cloud
├── edge/            # docker-compose.yml + config Edge (RPi par site)
├── dev/             # docker-compose.yml dev local + scripts de test
│   └── docker/      # Volumes et configs des services (Mosquitto, InfluxDB, Grafana…)
└── docs/            # Documentation technique (architecture-cible.md = référence principale)
```

---

## Conventions de code

**Python (bridge, collector, simulator) :**
- Type hints sur toutes les fonctions publiques
- Docstrings une ligne pour les fonctions non triviales
- `logging` uniquement — jamais `print()`
- Variables d'environnement via `.env` + `python-dotenv` — jamais de valeurs en dur
- Tests avec pytest dans `tests/` (à mettre en place)
- Linter : `ruff check .`

**ESPHome (firmware/) :**
- Credentials exclusivement via `secrets.yaml` + `!secret` — jamais en clair dans les YAML
- `firmware/secrets.yaml` est dans `.gitignore` → utiliser `secrets.yaml.example` comme base
- Nommer les fichiers `<zone>-<customer>-<site>.yaml`

**Naming multi-customer :**
- Customer ID : préfixe `c-` + nom court kebab-case (`c-jean`, `c-acme`)
- Topics MQTT : kebab-case pour toutes les composantes
- Variables d'env Edge : `CUSTOMER`, `SITE`, `SERRE`, `ZONE` (voir `edge/.env.example`)

**Git :**
- Conventional Commits : `feat:` `fix:` `docs:` `refactor:` `chore:`
- Un commit par changement logique — pas de commits fourre-tout

---

## Workflow recommandé pour toute modification

1. **Lire** `docs/architecture-cible.md` si la modification est structurelle
2. **Proposer un plan** avant de coder (surtout si plusieurs fichiers impactés)
3. **Implémenter** par petits commits cohérents
4. **Tester** : lancer la stack sim + vérifier les topics MQTT
5. **Mettre à jour la doc** si les topics, ports ou commandes changent

---

## À toujours faire

- Vérifier l'isolation multi-tenant : c-jean ne doit jamais voir les données de c-acme
- Respecter la convention de topics MQTT (toute déviation casse le bridge ET le collector)
- Lire `bridge/config/devices.yaml.example` avant de toucher au bridge
- Utiliser `docs/architecture-cible.md` comme référence avant tout ajout de service

## À NE JAMAIS faire

- **Hardcoder des credentials** — utiliser `.env` (Python) ou `secrets.yaml` (ESPHome)
- **Modifier les flows Node-RED en JSON** — passer par l'UI http://localhost:1880
- **Casser la convention de topics MQTT** — tout le système en dépend
- **Commiter** `bridge/config/devices.yaml`, `firmware/secrets.yaml`, tout fichier `.env`
- **Supprimer des données InfluxDB** sans backup explicite

---

## Sécurité (CRITIQUE)

- Pas de secrets dans les logs (masquer les tokens dans les tracebacks)
- Valider les payloads MQTT entrants — un JSON mal formé ne doit pas crasher le service
- ACL Mosquitto par customer : `serres/<customer>/#` uniquement — pas de wildcard `#` global
- `bridge/config/devices.yaml` contient les tokens ThingsBoard — non commité, `.gitignore`
- En prod : TLS obligatoire sur le broker Cloud (port 8883)

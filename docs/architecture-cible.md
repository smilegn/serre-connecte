# Architecture cible — Serre Connectée

> **Principe fondateur : Multi-tenant cloud + Single-tenant edge**
>
> Le Cloud est un déploiement **unique et mutualisé** pour tous les clients.
> Chaque client Edge a son **propre RPi** (autonomie locale garantie).
>
> Ajouter un client = **configuration pure** (pas de nouveau déploiement) :
> créer le Customer dans ThingsBoard, ses Devices, ses tokens, lui livrer un RPi pré-configuré.
> L'isolation est native : ThingsBoard garantit que chaque customer ne voit que ses données.

---

## 1. Principe de simplification

**Un outil par besoin :**

| Périmètre | Technologie |
|---|---|
| Services Cloud (bridge-tb, collector, ml-inference) | **Python** |
| Logique de contrôle Edge (irrigation, ventilation, alertes) | **Node-RED** |
| Firmware ESP32 | **ESPHome** (YAML → C++ généré automatiquement) |
| Entraînement ML | **Python** (Jupyter, scikit-learn, Prophet) |

Node-RED reste pour la logique visuelle car les flows existent et fonctionnent.
Python n'est utilisé que pour les services qui nécessitent du code (bridge, collector, ML).
ESPHome génère le firmware C++ à partir d'un fichier YAML : on déclare les capteurs,
ESPHome gère WiFi, MQTT, OTA et reconnexion sans écrire une ligne de C.

**Produits configurés (pas de code applicatif) :**
Mosquitto · ThingsBoard · InfluxDB · Grafana · Node-RED

---

## 2. Schéma d'architecture (3 niveaux)

```
┌──────────────────────────────────────────────────────────────────────┐
│  CLOUD  (VPS — unique)                                               │
│                                                                      │
│  ┌─────────────────┐  produits       services Python (custom)       │
│  │ Mosquitto :8883 │ ─────────────► bridge-tb ──► ThingsBoard       │
│  │ (TLS)           │ ─────────────► collector ──► InfluxDB ──► Grafana
│  └────────┬────────┘                                                 │
│           │                         Phase 4 (futur)                 │
│           │◄─── prédictions ──────── ml-inference [Python/onnxruntime]
│                                     ml-training  [Python / Jupyter] │
└───────────┬──────────────────────────────────────────────────────────┘
            │ MQTT TLS :8883
┌───────────┴──────────────────────────────────────────────────────────┐
│  EDGE  (Raspberry Pi — 1 par site)                                   │
│                                                                      │
│  ┌──────────────────┐  produits                                      │
│  │ Mosquitto :1883  │ ─────────────► Node-RED ──► cmd/*             │
│  │ (WiFi local)     │ ─────────────► InfluxDB local (tampon 7j)     │
│  └────────┬─────────┘                                               │
└───────────┴──────────────────────────────────────────────────────────┘
            │ MQTT plain / WiFi
┌───────────┴──────────────────────────────────────────────────────────┐
│  CAPTEURS  (ESP32 — 1 par zone)                                      │
│                                                                      │
│  ESPHome (YAML déclaratif)                                           │
│  Config : customer · site · serre · zone · WiFi · mqtt_host         │
│  Publish : télémétrie toutes les N secondes                          │
│  Subscribe : cmd/pompe · cmd/ventilation                             │
└──────────────────────────────────────────────────────────────────────┘
```

Diagramme Mermaid : [`docs/diagrams/architecture-cible.mmd`](diagrams/architecture-cible.mmd)

---

## 3. Convention MQTT

```
serres/<customer>/<site>/<serre>/<zone>/<categorie>/<mesure>
```

**Topics actuels**

| Catégorie | Exemples |
|---|---|
| Télémétrie | `.../air/temperature` · `.../sol/humidite` · `.../lumiere/lux` · `.../co2` |
| État | `.../etat/pompe` · `.../etat/ventilation` · `.../status` |
| Commandes | `.../cmd/pompe` · `.../cmd/ventilation` |

**Topics futurs (Phase 4 — IA)**

| Catégorie | Exemples |
|---|---|
| Prédictions | `.../predictions/besoin-eau` · `.../predictions/temperature-max` |
| Alertes | `.../alerts/anomalie-capteur` · `.../alerts/risque-maladie` |

---

## 4. Responsabilités par niveau

| Tâche | ESP32 | Edge | Cloud |
|---|---|---|---|
| Lecture capteurs | ✓ | — | — |
| Exécution actionneurs | ✓ | — | — |
| Logique irrigation / ventilation | — | ✓ (Node-RED) | — |
| Détection anomalies temps réel | — | ✓ (Node-RED) | — |
| Bridge vers Cloud | — | ✓ (Mosquitto) | — |
| Tampon offline (7 jours) | — | ✓ (InfluxDB) | — |
| Historique long terme | — | — | ✓ |
| App mobile customer | — | — | ✓ (ThingsBoard) |
| Dashboard admin | — | — | ✓ (Grafana) |
| Entraînement ML | — | — | ✓ (Python) |
| Inférence ML (prédictions) | — | — | ✓ (Python + onnxruntime) |
| OTA firmware | — | ✓ (relay) | ✓ (origine) |

---

## 5. Workflow IA — Phase 4

```
Données historiques (InfluxDB Cloud)
    │
    ▼ export CSV / parquet
Entraînement [Python]
    scikit-learn / Prophet / XGBoost
    Jupyter notebooks
    │
    ▼ export modèle (.onnx ou .pkl)
    │
    ▼ déploiement
Inférence [Python]
    onnxruntime ou FastAPI + scikit-learn
    souscrit à serres/# → calcule prédictions
    publie sur serres/<customer>/.../predictions/<type>
    │
    ▼
ThingsBoard → alertes · dashboard prédictif
```

---

## 6. Bootstrapping d'un nouveau site (8 étapes)

| # | Où | Action |
|---|---|---|
| 1 | Cloud | Créer Customer + User + Dashboard customer dans ThingsBoard |
| 2 | Cloud | Créer les Devices, copier les tokens |
| 3 | Cloud | Créer user MQTT bridge sur Mosquitto avec ACL `serres/<customer>/#` |
| 4 | Edge | Provisionner RPi (OS + Docker), git clone, `.env` (CUSTOMER/SITE/credentials), `docker compose up` |
| 5 | Edge | Tester le bridge MQTT (publier en local, vérifier arrivée cloud) |
| 6 | Firmware | Adapter YAML ESPHome (customer/site/serre/zone + IP RPi), compiler, flasher ESP32 |
| 7 | Test | Vérifier données dans cloud + tester mode offline |
| 8 | Activation | Transmettre credentials app mobile au client + onboarding |

> Scriptable à terme — pour l'instant, checklist manuelle.

**Variables d'environnement clés (`.env` Edge)**

```bash
CUSTOMER=c-jean             # identifiant client
SITE=lyon                   # identifiant site
SERRE=serre1                # identifiant serre
MQTT_BROKER_IP=192.168.1.x  # IP RPi (dev : IP PC)
CLOUD_MQTT_HOST=mqtt.serres-saas.com
CLOUD_MQTT_USER=bridge-c-jean-lyon
CLOUD_MQTT_PASS=<secret>
```

Pour ESPHome : `firmware/secrets.yaml` (jamais commité, dans `.gitignore`) + `!secret` dans les YAMLs de zone.

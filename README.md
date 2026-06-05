# 🌱 Serre Connectée AIoT — SaaS multi-tenant

> Plateforme IoT complète pour superviser et automatiser des serres agricoles.
> Architecture distribuée Cloud + Edge + ESP32, multi-tenant, local-first.

![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![ESPHome](https://img.shields.io/badge/ESPHome-YAML_firmware-41BDF5?logo=esphome)
![Docker](https://img.shields.io/badge/Docker_Compose-orchestration-2496ED?logo=docker&logoColor=white)
![MQTT](https://img.shields.io/badge/MQTT-Mosquitto_2.0-660066)
![Status](https://img.shields.io/badge/Status-MVP_en_cours-yellow)

---

## ✨ Aperçu

Cette plateforme permet à des agriculteurs de piloter leurs serres à distance :
mesure de température, humidité, luminosité et CO₂ ; déclenchement automatique
de l'irrigation et de la ventilation selon des seuils configurables ; dashboards
temps réel et alertes via app mobile. Actuellement : **3 zones simulées sur 2
sites clients** (c-jean / Lyon et c-acme / Marseille), entièrement fonctionnelles
en local avec Docker Compose.

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────┐
│  CLOUD  (VPS — mutualisé pour tous les clients)     │
│  Mosquitto :8883 TLS                                │
│    ├─► bridge (Python) ──► ThingsBoard  :9090       │
│    └─► collector (Python) ─► InfluxDB ──► Grafana   │
└──────────────────────┬──────────────────────────────┘
                       │ MQTT TLS
┌──────────────────────┴──────────────────────────────┐
│  EDGE  (Raspberry Pi — 1 par site client)           │
│  Mosquitto :1883 · Node-RED · InfluxDB local        │
│  → Fonctionne en autonomie complète hors connexion  │
└──────────────────────┬──────────────────────────────┘
                       │ MQTT WiFi
┌──────────────────────┴──────────────────────────────┐
│  CAPTEURS  (ESP32 — 1 par zone de culture)          │
│  ESPHome YAML : T° · humidité · luminosité · CO₂   │
│  Actionneurs : pompe irrigation · ventilation       │
└─────────────────────────────────────────────────────┘
```

**Principes clés :**
- **Local-first** : l'Edge continue de piloter la serre sans internet
- **Multi-tenant cloud, single-tenant edge** : un VPS pour N clients, un RPi par site
- **Convention MQTT** : `serres/<customer>/<site>/<serre>/<zone>/<categorie>/<mesure>`

---

## 🛠️ Stack technique

| Couche | Technologie | Rôle |
|--------|-------------|------|
| Firmware | ESPHome (YAML → C++) | Capteurs ESP32, OTA, reconnexion automatique |
| Broker MQTT | Mosquitto 2.0 | Point central de messagerie |
| IoT Platform | ThingsBoard CE | App mobile clients, alertes, device management |
| Time-series DB | InfluxDB 2.7 | Historique long terme, analytics |
| Dashboards | Grafana | Vue admin cross-tenant |
| Logique Edge | Node-RED | Règles irrigation / ventilation sur le RPi |
| Services | Python 3.11 | Bridge, collector, simulateur |
| Orchestration | Docker Compose | Profils par usage (dev, prod, firmware) |

---

## 🚀 Quick start

```bash
git clone <repo>
cd serre-connecte/dev

# Stack complète avec simulateurs (pas de matériel requis)
docker compose --profile sim --profile tb --profile analytics up -d

# Vérifier les données MQTT en direct
docker exec serre-mosquitto mosquitto_sub -t "serres/#" -v
```

| Interface | URL | Rôle |
|-----------|-----|------|
| ThingsBoard | http://localhost:9090 | App client (device management) |
| Grafana | http://localhost:3000 | Dashboards admin |
| Node-RED | http://localhost:1880 | Logique de contrôle |
| ESPHome | http://localhost:6052 | Compilation firmware |

> Guide complet : [docs/dev-quickstart.md](docs/dev-quickstart.md)

---

## 📚 Documentation

- [Architecture cible](docs/architecture-cible.md) — schémas Cloud / Edge / Capteurs
- [Architecture distribuée multi-sites](docs/architecture-distribuee.md) — déploiement production
- [Convention MQTT](docs/mqtt-topics.md) — structure des topics, exemples, wildcards
- [Decisions d'architecture (ADR)](docs/decisions/) — pourquoi ces choix technologiques
- [InfluxDB + Grafana](docs/influxdb-grafana-setup.md) — setup analytics
- [ESPHome + Wokwi](docs/esphome-wokwi-test.md) — test firmware sans matériel

---

## 🧠 Concepts mis en œuvre

- **Multi-tenancy SaaS** — isolation stricte par customer (ACL MQTT + ThingsBoard Customers)
- **Event-driven architecture** — MQTT pub/sub entre tous les composants
- **Edge computing** — logique de contrôle critique déportée sur le Raspberry Pi
- **Local-first resilience** — buffer offline 7 jours, rejeu automatique à la reconnexion
- **Time-series analytics** — InfluxDB avec tags multi-dimensionnels + Flux queries
- **Infrastructure as code** — stack complète reproductible en une commande Docker Compose
- **Décisions documentées** — [8 ADR](docs/decisions/) expliquant les choix d'architecture

---

## 📈 Roadmap

- [x] Stack infrastructure complète (Mosquitto, ThingsBoard, InfluxDB, Grafana, Node-RED)
- [x] Architecture multi-tenant validée avec isolation customer
- [x] Simulateurs ESP32 (3 zones, 2 customers)
- [x] Bridge MQTT → ThingsBoard + Collector MQTT → InfluxDB
- [x] Dashboards Grafana temps réel avec filtres customer/site
- [x] Logique de contrôle automatique (irrigation, ventilation) via Node-RED
- [x] Architecture distribuée documentée (Cloud + Edge + Capteurs)
- [x] ESPHome : firmware YAML pour ESP32 réel + test Wokwi
- [ ] Déploiement Edge sur Raspberry Pi (matériel à acquérir)
- [ ] Firmware ESP32 physique (matériel à acquérir)
- [ ] MCP Server pour interaction conversationnelle avec la plateforme
- [ ] Module IA prédictive (Prophet — prédiction besoins en eau)

---

## 🛡️ Sécurité

- TLS obligatoire sur le broker Cloud (port 8883)
- ACL MQTT par customer — `serres/c-jean/#` inaccessible depuis `c-acme`
- Credentials dans `.env` et `secrets.yaml`, jamais committés
- VLAN dédié IoT recommandé en production
- Pas d'IP publique sur les Raspberry Pi (accès via Tailscale ou WireGuard)

---

## 👤 Auteur

**Lansana Condé** — Développeur Python & IA, passionné d'IoT et de systèmes distribués.

Projet personnel / MVP — contributions et retours bienvenus.

[![LinkedIn](https://img.shields.io/badge/LinkedIn-Lansana_Condé-0077B5?logo=linkedin)](https://linkedin.com/in/lansana-conde)

---

## 📄 Licence

MIT — voir [LICENSE](LICENSE) pour les détails.

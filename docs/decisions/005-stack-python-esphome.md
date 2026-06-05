# ADR-005 — Python pour les services Cloud/Edge, ESPHome pour le firmware

- **Date :** 2026-05-14
- **Status :** Accepted
- **Décideur :** Lansana Condé

## Contexte

Le projet nécessite deux types de code : des services d'intégration côté
serveur (bridge MQTT→ThingsBoard, collector MQTT→InfluxDB, simulateur),
et du firmware pour les microcontrôleurs ESP32. Il faut choisir les
langages qui maximisent la productivité tout en étant maintenables
par un développeur solo.

## Décision

Utiliser Python 3.11 pour tous les services Cloud et Edge (bridge, collector,
simulateur, futur ML). Utiliser ESPHome (YAML déclaratif → C++ généré) pour
tous les firmwares ESP32. Ne pas écrire de C/C++ ou Rust manuellement pour
le firmware.

## Alternatives considérées

| Option | Raison du rejet |
|--------|----------------|
| Rust pour le firmware (esp-idf-svc) | Performance excellente mais courbe d'apprentissage forte. ESPHome couvre 100% des besoins actuels (capteurs, MQTT, OTA, reconnexion) sans écrire une ligne de C. |
| MicroPython pour l'ESP32 | Support OTA fragile. Bibliothèques moins matures que ESPHome. Performances limitées pour les capteurs I2C/SPI. |
| Node.js pour les services serveur | Moins naturel pour le traitement de données numériques et le futur ML (scikit-learn, Prophet). Écosystème IoT moins riche qu'en Python. |
| Go pour les services serveur | Typage strict bénéfique, mais bibliothèques InfluxDB/MQTT moins matures. Moins de code réutilisable avec le futur ML. |

## Conséquences

**Positives :**
- ESPHome : un fichier YAML par zone, WiFi/MQTT/OTA/reconnexion gérés automatiquement
- ESPHome : OTA (Over-The-Air) sans manipulation physique après le premier flash
- Python : large écosystème IoT (paho-mqtt, influxdb-client) et ML (scikit-learn, Prophet) dans le même langage
- Simulateur Python peut reproduire fidèlement le comportement ESP32 pour le dev sans matériel

**Négatives / risques :**
- ESPHome génère du C++ verbeux — difficile à déboguer si le comportement dépasse ce que le YAML supporte
- Python n'est pas typé strictement — discipline sur les type hints nécessaire
- Si un besoin firmware dépasse ESPHome (ex: protocoles custom, bas niveau), il faudra revenir au C/C++

**ADR liées :** ADR-002 (Docker Compose — ESPHome tourne dans un container)

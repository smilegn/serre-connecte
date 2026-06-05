# Firmware ESPHome

Configurations YAML des nœuds ESP32. ESPHome compile chaque YAML en firmware C++ .bin.

## Lancement ESPHome

```bash
# Depuis dev/
docker compose --profile firmware up -d
```

UI : **http://localhost:6052** — admin / Esphome2026!

## Première utilisation

```bash
# 1. Copier les secrets
cp firmware/secrets.yaml.example firmware/secrets.yaml
# 2. Remplir secrets.yaml avec l'IP de ton broker MQTT, les credentials WiFi, etc.
nano firmware/secrets.yaml   # ou ouvrir dans ton éditeur
```

## Créer une nouvelle zone

1. Copier un YAML existant : `cp zone1-c-jean-lyon.yaml zone2-c-jean-lyon.yaml`
2. Adapter les substitutions en tête de fichier (`zone`, `device_name`, `friendly_name`)
3. Ajuster les pins si le câblage diffère
4. Dans l'UI ESPHome → cliquer sur le device → **Install**

**Convention de nommage des fichiers** : `<zone>-<customer>-<site>.yaml`

## Tester sans matériel physique

→ Voir [docs/esphome-wokwi-test.md](../docs/esphome-wokwi-test.md) pour simuler l'ESP32 dans Wokwi.

Fallback : le simulateur Python dans `simulator/` publie sur les mêmes topics MQTT.

## Structure

```
firmware/
├── common/
│   └── base.yaml          ← WiFi, MQTT base, OTA, API, métriques système
├── zone1-c-jean-lyon.yaml ← Zone 1 du site de Jean à Lyon
├── secrets.yaml.example   ← Template (versionné)
├── secrets.yaml           ← Secrets réels (gitignore)
└── README.md
```

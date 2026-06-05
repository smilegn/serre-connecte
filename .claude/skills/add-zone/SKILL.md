---
name: add-zone
description: |
  Ajoute une nouvelle zone de culture à la serre connectée : crée la config
  ESPHome, ajoute le simulateur dans docker-compose, ajoute l'entrée dans
  bridge/config/devices.yaml, et fournit les instructions pour ThingsBoard.
  Utiliser quand l'utilisateur dit : "ajoute une zone", "nouvelle zone",
  "créer une zone", "nouvelle serre", "ajoute un ESP32".
triggers:
  - "ajoute une zone"
  - "nouvelle zone"
  - "créer une zone"
  - "nouvelle serre"
  - "ajoute un ESP32"
parameters:
  - name: customer
    description: "Identifiant client (format c-<nom>, ex: c-jean)"
    required: true
  - name: site
    description: "Identifiant site géographique (ex: lyon, marseille)"
    required: true
  - name: serre
    description: "Identifiant serre dans le site (ex: serre1, tunnel-nord)"
    required: true
  - name: zone
    description: "Identifiant de la zone (ex: zone2, zone-tomates, germoir)"
    required: true
  - name: friendly_name
    description: "Nom lisible pour l'UI ThingsBoard (ex: Zone Tomates Lyon)"
    required: true
---

## Objectif

Ajouter une nouvelle zone de capteurs en cohérence sur les 4 couches :
firmware ESPHome, simulateur Docker, bridge ThingsBoard, et dashboard Grafana.

## Étape 0 — Demander les paramètres manquants

Si l'utilisateur n'a pas précisé tous les paramètres, demander :

```
Pour créer la zone, j'ai besoin de :
1. customer (ex: c-jean)  → identifiant ThingsBoard Customer
2. site     (ex: lyon)    → localisation géographique
3. serre    (ex: serre1)  → bâtiment ou tunnel
4. zone     (ex: zone2)   → sous-espace de culture
5. friendly_name          → nom affiché dans l'UI (ex: "Zone 2 Tomates Lyon")
```

## Étape 1 — Créer la config ESPHome

Créer le fichier `firmware/<zone>-<customer>-<site>.yaml` en copiant
le template `templates/zone-esphome.yaml.tmpl` et en remplaçant les variables.

Nom de fichier : `{{zone}}-{{customer}}-{{site}}.yaml`
Exemple : `zone2-c-jean-lyon.yaml`

## Étape 2 — Ajouter le simulateur dans docker-compose

Ajouter le bloc suivant dans `dev/docker-compose.yml`, sous les simulateurs
existants (profil `sim`), en respectant la convention `simulator-<customer>-<zone>` :

```yaml
  simulator-{{customer}}-{{zone}}:
    build: ../simulator
    container_name: serre-sim-{{customer}}-{{zone}}
    environment:
      MQTT_BROKER: mosquitto
      MQTT_PORT: "1883"
      CUSTOMER: {{customer}}
      SITE: {{site}}
      SERRE: {{serre}}
      ZONE: {{zone}}
      INTERVAL_SECONDS: "5"
    depends_on:
      mosquitto:
        condition: service_healthy
    restart: unless-stopped
    profiles: ["sim"]
    networks:
      - serre-net
```

## Étape 3 — Ajouter l'entrée dans bridge/config/devices.yaml

Ajouter à la fin de la liste `devices:` dans `bridge/config/devices.yaml` :

```yaml
  - customer: {{customer}}
    site: {{site}}
    serre: {{serre}}
    zone: {{zone}}
    tb_device_name: "{{zone}}-{{customer}}-{{site}}"
    tb_token: "REMPLACER_PAR_TOKEN_REEL"
```

> Le token sera copié depuis ThingsBoard à l'étape 4.

## Étape 4 — Créer le device dans ThingsBoard (manuel)

Afficher ces instructions à l'utilisateur :

```
Actions manuelles dans ThingsBoard UI (http://localhost:9090) :

1. Se connecter en Tenant Admin
2. Entities → Devices → "+ Add device"
   - Name : {{zone}}-{{customer}}-{{site}}
   - Device profile : default (ou profil serre si créé)
3. Assigner au Customer :
   - Ouvrir le device → "Manage customers" → assigner à {{customer}}
4. Copier le token d'accès :
   - Device → "Copy access token"
   - Coller dans bridge/config/devices.yaml (champ tb_token)
5. Redémarrer le bridge :
   docker compose restart serre-bridge
```

## Étape 5 — Vérifier la remontée des données

```bash
# Lancer le simulateur de la nouvelle zone
cd dev
docker compose --profile sim up -d

# Vérifier les topics MQTT
docker exec serre-mosquitto mosquitto_sub \
  -t "serres/{{customer}}/{{site}}/{{serre}}/{{zone}}/#" -v

# Vérifier dans InfluxDB
# → Data Explorer → bucket telemetry → filtrer customer={{customer}}, zone={{zone}}
```

## Étape 6 — Mettre à jour la documentation

- [ ] Ajouter la zone dans `docs/mqtt-topics.md` (section exemples)
- [ ] Si c'est le premier site d'un nouveau customer, créer un ADR si la décision est structurelle

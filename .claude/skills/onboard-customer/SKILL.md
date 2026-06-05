---
name: onboard-customer
description: |
  Onboard un nouveau client agriculteur : génère la config docker-compose Edge,
  le fichier .env RPi, l'entrée devices.yaml initiale, et fournit la procédure
  complète ThingsBoard. Utiliser quand : "ajoute un client", "nouveau customer",
  "onboard <nom>", "nouveau client agriculteur", "ajouter un site".
triggers:
  - "ajoute un client"
  - "nouveau customer"
  - "onboard"
  - "nouveau client agriculteur"
  - "ajouter un site"
parameters:
  - name: customer_id
    description: "Identifiant technique (format c-<nom>, ex: c-ferme-dupont)"
    required: true
  - name: customer_name
    description: "Nom complet du client (ex: Ferme Dupont)"
    required: true
  - name: customer_email
    description: "Email du client (pour son compte ThingsBoard)"
    required: true
  - name: site
    description: "Identifiant du premier site (ex: bordeaux)"
    required: true
  - name: nb_zones
    description: "Nombre de zones pour le premier site (défaut : 1)"
    required: false
---

## Objectif

Provisionner un nouveau client de A à Z : configuration Cloud (ThingsBoard +
MQTT ACL), génération des fichiers Edge (docker-compose, .env RPi), et
checklist de remise du matériel. Référence : `docs/architecture-cible.md`
section "Bootstrapping d'un nouveau site".

## Étape 0 — Demander les paramètres manquants

```
Pour onboarder un nouveau client, j'ai besoin de :
1. customer_id   (ex: c-ferme-dupont)    → identifiant technique
2. customer_name (ex: Ferme Dupont)      → affiché dans ThingsBoard
3. customer_email                         → compte app mobile client
4. site          (ex: bordeaux)          → premier site géographique
5. nb_zones      (défaut: 1)             → nombre de zones initiales
```

## Étape 1 — Actions manuelles ThingsBoard (Cloud)

Afficher ces instructions :

```
Dans ThingsBoard UI (http://localhost:9090 ou https://votre-domaine) :

1. Créer le Customer
   Customers → "+ Add customer"
   - Title : {{customer_id}}          ← DOIT correspondre exactement au CUSTOMER du simulateur
   - Description : {{customer_name}}

2. Créer le compte utilisateur du client
   Customers → {{customer_id}} → "Manage users" → "+ Add user"
   - Email : {{customer_email}}
   - Role : Customer User
   - Activer "Send activation email"

3. Pour chaque zone (répéter {{nb_zones}} fois)
   Entities → Devices → "+ Add device"
   - Name : zone<N>-{{customer_id}}-{{site}}
   - Assigner au Customer {{customer_id}}
   - Copier le token d'accès → noter pour devices.yaml

4. Créer le Dashboard client
   Dashboards → dupliquer le template "Serre — Vue client"
   → Assigner au Customer {{customer_id}}
```

## Étape 2 — Configurer l'ACL MQTT sur le broker Cloud

Ajouter dans le fichier de mots de passe Mosquitto :

```bash
# Sur le VPS Central
docker exec serre-mosquitto-central \
  mosquitto_passwd -b /mosquitto/config/passwd \
  bridge-{{customer_id}}-{{site}} <GENERER_AVEC: openssl rand -hex 32>

# Ajouter dans le fichier ACL
# topic readwrite serres/{{customer_id}}/#

# Recharger sans downtime
docker exec serre-mosquitto-central kill -HUP 1
```

## Étape 3 — Générer les fichiers de configuration

### 3a — Entrée(s) dans bridge/config/devices.yaml

Pour chaque zone, ajouter à la fin de la liste `devices:` :

```yaml
  - customer: {{customer_id}}
    site: {{site}}
    serre: serre1
    zone: zone<N>
    tb_device_name: "zone<N>-{{customer_id}}-{{site}}"
    tb_token: "TOKEN_COPIE_DEPUIS_THINGSBOARD"
```

### 3b — Fichier .env pour le Raspberry Pi Edge

Créer et transmettre au client (canal sécurisé) :

```bash
# .env — Edge Gateway {{customer_name}} — Site {{site}}
CUSTOMER={{customer_id}}
SITE={{site}}
SERRE=serre1
MQTT_BROKER_IP=192.168.1.X          # IP du RPi sur le réseau local du site
CENTRAL_MQTT_HOST=mqtt.serres-saas.com
BRIDGE_USERNAME=bridge-{{customer_id}}-{{site}}
BRIDGE_PASSWORD=<PASSWORD_GENERE_ETAPE_2>
```

### 3c — Simulateur de recette (dev uniquement)

Ajouter dans `dev/docker-compose.yml` pour valider l'onboarding en local
avant la mise en production :

```yaml
  simulator-{{customer_id}}-zone1:
    build: ../simulator
    container_name: serre-sim-{{customer_id}}-zone1
    environment:
      MQTT_BROKER: mosquitto
      MQTT_PORT: "1883"
      CUSTOMER: {{customer_id}}
      SITE: {{site}}
      SERRE: serre1
      ZONE: zone1
      INTERVAL_SECONDS: "5"
    depends_on:
      mosquitto:
        condition: service_healthy
    restart: unless-stopped
    profiles: ["sim"]
    networks:
      - serre-net
```

## Étape 4 — Tester l'intégration

```bash
# Démarrer le simulateur du nouveau customer
cd dev
docker compose --profile sim up -d

# Vérifier les topics
docker exec serre-mosquitto mosquitto_sub \
  -t "serres/{{customer_id}}/#" -v

# Vérifier dans ThingsBoard : Devices → zone1-{{customer_id}}-{{site}} → Latest telemetry
```

## Étape 5 — Remise du matériel et onboarding client

Utiliser le template `templates/welcome-email.md.tmpl` pour composer
l'email de bienvenue avec les accès app mobile.

Checklist de remise :
- [ ] RPi configuré avec le `.env` et déployé sur site
- [ ] ESP32 flashé avec le bon `secrets.yaml` (IP RPi, WiFi site)
- [ ] Client peut se connecter à l'app ThingsBoard et voir ses données
- [ ] Premier arrosage automatique testé manuellement
- [ ] Numéro d'urgence admin communiqué au client

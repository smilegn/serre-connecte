# Simulateur ESP32

Remplace l'ESP32 physique pendant le développement. Publie des données de capteurs
réalistes sur MQTT et répond aux commandes pompe/ventilation.

---

## Lancement via Docker (recommandé)

Pas besoin d'installer Python. Tout passe par Docker Compose depuis la racine du projet.

```bash
# Construire l'image et lancer Mosquitto + les 3 simulateurs
docker compose --profile sim up -d

# Suivre les logs de tous les simulateurs
docker compose --profile sim logs -f

# Logs d'un seul simulateur
docker compose logs -f simulator-zone1

# Arrêter les simulateurs (sans toucher à Mosquitto)
docker compose --profile sim stop simulator-zone1 simulator-zone2 simulator-marseille
```

### Différence localhost vs mosquitto

| Mode | `MQTT_BROKER` | Pourquoi |
|---|---|---|
| **Docker** | `mosquitto` | Résolution DNS interne au réseau `serre-network` |
| **Local Python** | `localhost` | Mosquitto est joignable sur le port 1883 de la machine hôte |

En Docker, les containers partagent le réseau `serre-net` et se trouvent par **nom de service**.
`mosquitto` dans le compose est le DNS hostname du broker pour tous les autres containers.

---

## Lancement local Python (pour debug)

Utile pour itérer rapidement sur le code sans reconstruire l'image.

### Prérequis

- Python 3.10+
- Mosquitto en cours d'exécution (`docker compose up -d` à la racine)

### Installation

```bash
cd simulator
python -m venv .venv

# Windows
.venv\Scripts\activate
# Linux / macOS
source .venv/bin/activate

pip install -r requirements.txt
```

### Configuration

```bash
cp .env.example .env
# Éditer .env : MQTT_BROKER=localhost, puis SITE/SERRE/ZONE
```

| Variable | Description | Défaut |
|---|---|---|
| `MQTT_BROKER` | Adresse du broker | `localhost` |
| `MQTT_PORT` | Port MQTT | `1883` |
| `SITE` | Site géographique | — (obligatoire) |
| `SERRE` | Identifiant de la serre | — (obligatoire) |
| `ZONE` | Identifiant de la zone | — (obligatoire) |
| `INTERVAL_SECONDS` | Fréquence de publication | `5` |

### Lancer

```bash
python simulator.py

# Ou en passant les variables directement
SITE=marseille SERRE=tunnel-nord ZONE=germoir python simulator.py
```

---

## Lancer plusieurs simulateurs en parallèle

### Via Docker (préféré)

Les 3 services du `docker-compose.yml` tournent simultanément avec une seule commande :

```bash
docker compose --profile sim up -d
# → simulator-zone1   : lyon / serre1 / zone1
# → simulator-zone2   : lyon / serre1 / zone-tomates
# → simulator-marseille : marseille / tunnel-nord / zone1
```

### Ajouter un 4e simulateur dans docker-compose.yml

Copier un bloc existant et changer le nom + les 3 variables d'identité :

```yaml
  simulator-paris:                          # nom du service (unique)
    build: ./simulator
    container_name: serre-simulator-paris   # nom du container (unique)
    environment:
      MQTT_BROKER: mosquitto
      MQTT_PORT: "1883"
      SITE: paris
      SERRE: serre-b
      ZONE: zone-laitue
      INTERVAL_SECONDS: "5"
    depends_on:
      mosquitto:
        condition: service_healthy
    restart: unless-stopped
    profiles: ["sim"]
    networks:
      - serre-net
```

Puis reconstruire si l'image a changé :

```bash
docker compose --profile sim up -d --build
```

### Via Python local (plusieurs terminaux)

```bash
# Terminal 1
SITE=lyon SERRE=serre1 ZONE=zone-tomates python simulator.py

# Terminal 2
SITE=marseille SERRE=tunnel-nord ZONE=germoir python simulator.py
```

---

## Comportement simulé

| Capteur | Modèle |
|---|---|
| Température air | Sinusoïde jour/nuit : 18 °C (minuit) → 28 °C (midi) + bruit σ=0.3 °C |
| Humidité air | Inverse de la température : 40 % (28 °C) → 80 % (18 °C) |
| Humidité sol | Séchage −1 %/min ; remonte vers 80 % en 30 s si pompe ON |
| Luminosité | Demi-sinusoïde 6 h–18 h, pic 50 000 lux à midi |
| CO₂ | Gaussienne centrée à 1 000 ppm, σ=80 ppm |

## Commandes disponibles (via MQTT)

```bash
# Activer la pompe (arrosage 30 s)
mosquitto_pub -h localhost -t "serres/lyon/serre1/zone1/cmd/pompe" -m "ON"

# Couper la pompe
mosquitto_pub -h localhost -t "serres/lyon/serre1/zone1/cmd/pompe" -m "OFF"

# Régler la ventilation à 60 %
mosquitto_pub -h localhost -t "serres/lyon/serre1/zone1/cmd/ventilation" -m "60"
```

## Arrêt propre

`Ctrl+C` publie `offline` sur le topic `status` (retained) avant de se déconnecter.
Le Last Will Testament (LWT) déclenche la même publication si la connexion est perdue brutalement.

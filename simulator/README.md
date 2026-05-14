# Simulateur ESP32

Remplace l'ESP32 physique pendant le développement. Publie des données de capteurs
réalistes sur MQTT et répond aux commandes pompe/ventilation.

## Prérequis

- Python 3.10+
- Mosquitto en cours d'exécution (`docker compose up -d` à la racine du projet)

## Installation

```bash
cd simulator
python -m venv .venv

# Windows
.venv\Scripts\activate

# Linux / macOS
source .venv/bin/activate

pip install -r requirements.txt
```

## Configuration

Copiez `.env.example` en `.env` et ajustez les valeurs :

```bash
cp .env.example .env
```

| Variable | Description | Défaut |
|---|---|---|
| `MQTT_BROKER` | Adresse du broker Mosquitto | `localhost` |
| `MQTT_PORT` | Port MQTT | `1883` |
| `SITE` | Identifiant du site géographique | — |
| `SERRE` | Identifiant de la serre | — |
| `ZONE` | Identifiant de la zone | — |
| `INTERVAL_SECONDS` | Fréquence de publication (s) | `5` |

`SITE`, `SERRE` et `ZONE` sont **obligatoires** — le simulateur refuse de démarrer sans eux.

## Lancer un simulateur

```bash
# Avec le .env par défaut
python simulator.py

# Ou en passant les variables directement
SITE=marseille SERRE=tunnel-nord ZONE=germoir python simulator.py
```

## Lancer plusieurs simulateurs en parallèle

Chaque simulateur représente **une zone** avec un ESP32 distinct.
Lancez-les dans des terminaux séparés avec des identités différentes.

### Terminal 1 — Lyon, serre1, zone-tomates

```bash
SITE=lyon SERRE=serre1 ZONE=zone-tomates python simulator.py
```

### Terminal 2 — Lyon, serre1, zone-concombres

```bash
SITE=lyon SERRE=serre1 ZONE=zone-concombres python simulator.py
```

### Terminal 3 — Marseille, tunnel-nord, germoir

```bash
SITE=marseille SERRE=tunnel-nord ZONE=germoir python simulator.py
```

Chaque instance publie sur son propre topic base (`serres/<site>/<serre>/<zone>/...`)
et s'inscrit uniquement sur ses propres topics de commande — ils ne s'interfèrent pas.

### Avec des fichiers .env distincts

Si vous préférez éviter les variables inline, créez un `.env` par instance :

```
.env.lyon-tomates      SITE=lyon  SERRE=serre1  ZONE=zone-tomates
.env.lyon-concombres   SITE=lyon  SERRE=serre1  ZONE=zone-concombres
.env.marseille         SITE=marseille  SERRE=tunnel-nord  ZONE=germoir
```

Puis lancez avec :

```bash
# PowerShell
(Get-Content .env.lyon-tomates) | ForEach-Object { $_ } | Set-Content .env; python simulator.py

# bash / WSL
env $(cat .env.lyon-tomates | xargs) python simulator.py
```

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
mosquitto_pub -h localhost -t "serres/lyon/serre1/zone-tomates/cmd/pompe" -m "ON"

# Couper la pompe
mosquitto_pub -h localhost -t "serres/lyon/serre1/zone-tomates/cmd/pompe" -m "OFF"

# Régler la ventilation à 60 %
mosquitto_pub -h localhost -t "serres/lyon/serre1/zone-tomates/cmd/ventilation" -m "60"
```

## Arrêt propre

`Ctrl+C` publie `offline` sur le topic `status` (retained) avant de se déconnecter.
Le Last Will Testament (LWT) assure la même publication si la connexion est perdue brutalement.

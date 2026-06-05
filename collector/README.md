# Collector MQTT → InfluxDB

Abonné à `serres/#` sur Mosquitto, parse les topics multi-customer,
et écrit les valeurs numériques dans InfluxDB 2.x (bucket `telemetry`).

## Topics consommés

Tous les topics `serres/<customer>/<site>/<serre>/<zone>/<categorie>[/<mesure>]`.

Seules les valeurs convertibles en `float` sont stockées.
Les payloads textuels (`ON`/`OFF`, `online`/`offline`) et les topics `cmd/*` sont ignorés.

## Modèle InfluxDB

```
measurement = <categorie>      ex: "air", "sol", "lumiere", "co2", "etat"
tags        = customer, site, serre, zone
field       = <mesure>         ex: "temperature", "humidite", "lux"
```

## Variables d'environnement

| Variable | Défaut | Description |
|---|---|---|
| `MQTT_BROKER` | `localhost` | Hôte Mosquitto |
| `MQTT_PORT` | `1883` | Port MQTT |
| `INFLUX_URL` | `http://localhost:8086` | URL InfluxDB |
| `INFLUX_TOKEN` | — | Token admin (**obligatoire**) |
| `INFLUX_ORG` | `serres` | Organisation InfluxDB |
| `INFLUX_BUCKET` | `telemetry` | Bucket cible |

## Lancement local

```bash
cd collector
pip install -r requirements.txt
INFLUX_TOKEN=my-super-secret-admin-token-CHANGE-ME python collector.py
```

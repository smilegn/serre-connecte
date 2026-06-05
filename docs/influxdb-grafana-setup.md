# InfluxDB + Grafana — Guide analytics admin

## Architecture du flow

```
Mosquitto (serres/#)
      │
      ▼
 Collector (Python)
      │  parse topic → tags (customer, site, serre, zone)
      │  payload float → field value
      ▼
 InfluxDB 2.x
  bucket: telemetry
  measurement: categorie (air, sol, co2, lumiere...)
  tags: customer, site, serre, zone
  field: mesure (temperature, humidite, lux...)
      │
      ▼
 Grafana
  datasource: InfluxDB Serres (Flux)
  dashboard: "Serre — Vue d'ensemble"
  filtres: $customer, $site
```

## Lancement

```bash
# Analytics seul (+ Mosquitto nécessaire)
docker compose --profile analytics up -d

# Stack complet
docker compose --profile sim --profile tb --profile analytics up -d

# Vérifier que le collector reçoit des données
docker compose logs -f collector
# → "MQTT connecté ... — abonné à serres/#  →  InfluxDB ..."
# (le reste des logs est en DEBUG — pas visible par défaut)
```

## Accès

| Service | URL | Identifiants |
|---|---|---|
| InfluxDB | http://localhost:8086 | admin / Influx2026! |
| Grafana | http://localhost:3000 | admin / Grafana2026! |

## Vérifier les données dans InfluxDB

### Via l'UI (Data Explorer)

1. http://localhost:8086 → **Data Explorer** (icône graphe, menu gauche)
2. Sélectionner **bucket** : `telemetry`
3. Cliquer **Script Editor** (pour écrire du Flux directement)
4. Requête de vérification rapide :

```flux
from(bucket: "telemetry")
  |> range(start: -5m)
  |> limit(n: 20)
```

### Via le CLI (dans le container)

```bash
docker exec serre-influxdb influx query \
  --org serres \
  --token my-super-secret-admin-token-CHANGE-ME \
  'from(bucket:"telemetry") |> range(start: -5m) |> limit(n:10)'
```

### Via l'API HTTP (curl)

```bash
curl -s -XPOST http://localhost:8086/api/v2/query?org=serres \
  -H "Authorization: Token my-super-secret-admin-token-CHANGE-ME" \
  -H "Content-Type: application/vnd.flux" \
  --data 'from(bucket:"telemetry") |> range(start: -5m) |> count()'
```

## Requêtes Flux utiles

```flux
// Toutes les températures du customer c-jean, dernière heure
from(bucket: "telemetry")
  |> range(start: -1h)
  |> filter(fn: (r) => r._measurement == "air" and r._field == "temperature")
  |> filter(fn: (r) => r.customer == "c-jean")

// Moyenne horaire de l'humidité sol, toutes zones
from(bucket: "telemetry")
  |> range(start: -24h)
  |> filter(fn: (r) => r._measurement == "sol" and r._field == "humidite")
  |> aggregateWindow(every: 1h, fn: mean, createEmpty: false)

// Dernière valeur de chaque capteur (tableau récap)
from(bucket: "telemetry")
  |> range(start: -5m)
  |> last()
  |> keep(columns: ["customer", "site", "serre", "zone", "_measurement", "_field", "_value"])
```

## Grafana — ajouter un panel

1. **Dashboard → Edit** → bouton **Add panel**
2. Sélectionner la datasource **InfluxDB Serres**
3. Cliquer **Code** (basculer en mode éditeur Flux)
4. Écrire la requête Flux (voir exemples ci-dessus)
5. Configurer le type de visualisation, les unités, les couleurs
6. **Apply** → **Save dashboard** → **Export** → écraser `docker/grafana/dashboards/serre-overview.json`

## Changer le token pour la production

Le token `my-super-secret-admin-token-CHANGE-ME` est un token de dev lisible.
Pour un déploiement réel :

1. Générer un token fort (ex: `openssl rand -hex 32`)
2. Remplacer dans **3 endroits** en même temps :
   - `docker-compose.yml` → `DOCKER_INFLUXDB_INIT_ADMIN_TOKEN` (service influxdb)
   - `docker-compose.yml` → `INFLUX_TOKEN` (service collector)
   - `docker/grafana/provisioning/datasources/influxdb.yaml` → `token`
3. Supprimer `docker/influxdb/data/` et `docker/influxdb/config/` (reset InfluxDB)
4. Relancer : `docker compose --profile analytics up -d`

À terme, externaliser ces valeurs dans un fichier `.env` non versionné.

## Rétention des données

`DOCKER_INFLUXDB_INIT_RETENTION: "0"` = conservation infinie (MVP).

Pour limiter à 30 jours en production :

```bash
docker exec serre-influxdb influx bucket update \
  --name telemetry \
  --retention 720h \
  --org serres \
  --token my-super-secret-admin-token-CHANGE-ME
```

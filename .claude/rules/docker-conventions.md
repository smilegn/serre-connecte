# Rule : Docker — Conventions Docker Compose

## Nommage des containers

Toujours définir `container_name` avec le préfixe `serre-`.

```yaml
# ✓ Correct
container_name: serre-mosquitto
container_name: serre-bridge
container_name: serre-influxdb

# ✗ Interdit
container_name: mosquitto
container_name: my-bridge
```

## Profils

Chaque service appartient à un profil logique. Ne pas mélanger les profils.

| Profil | Services |
|--------|----------|
| *(aucun)* | Mosquitto — toujours démarré |
| `tb` | ThingsBoard, Bridge, Node-RED |
| `analytics` | InfluxDB, Grafana, Collector |
| `sim` | Simulateurs ESP32 |
| `firmware` | ESPHome |

```yaml
# ✓ Correct — service dans son profil
profiles: ["analytics"]

# ✗ Interdit — service sans profil autre que Mosquitto
# (ralentit tous les démarrages)
```

## Volumes

Utiliser des chemins relatifs sous `./docker/<service>/` pour la persistance.

```yaml
# ✓ Correct
volumes:
  - ./docker/influxdb/data:/var/lib/influxdb2
  - ./docker/influxdb/config:/etc/influxdb2

# ✗ Interdit — volumes anonymes (données perdues au down)
volumes:
  - /var/lib/influxdb2
```

## Healthchecks

Obligatoires sur tous les services critiques (Mosquitto, ThingsBoard, InfluxDB).
Les services dépendants utilisent `condition: service_healthy`.

```yaml
# ✓ Correct
healthcheck:
  test: ["CMD", "influx", "ping"]
  interval: 10s
  timeout: 5s
  retries: 5
  start_period: 30s

depends_on:
  influxdb:
    condition: service_healthy
```

## Variables d'environnement

Toujours passer par des variables d'environnement, jamais de valeurs hardcodées
directement dans le fichier `docker-compose.yml` (sauf pour les valeurs de dev
non sensibles comme les ports).

```yaml
# ✓ Correct — valeur par défaut non sensible
environment:
  MQTT_PORT: "1883"
  CUSTOMER: c-jean

# ✗ Interdit — credential dans le compose
environment:
  INFLUX_TOKEN: mon-vrai-token-secret
```

## `network_mode: host`

À éviter sauf justification explicite. ESPHome en est exempté sur Linux
(mDNS + scan LAN natif). Sur Windows/Docker Desktop, utiliser `ports` + `networks`.

## `restart: unless-stopped`

Toujours présent sur les services de production. Pas nécessaire sur les
simulateurs (profil `sim`) si on les arrête manuellement.

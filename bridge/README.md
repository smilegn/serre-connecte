# Bridge MQTT

Relaie les mesures de Mosquitto vers ThingsBoard CE. S'abonne à `serres/#` sur
Mosquitto, accumule les mesures par device pendant 1 s, puis les publie groupées
vers l'API MQTT de ThingsBoard.

## Architecture

```
Mosquitto :1883               Bridge Python              ThingsBoard :1883
──────────────────            ─────────────────          ─────────────────────
serres/lyon/serre1/
  zone1/air/temp    ─────────►  parse_topic()
serres/lyon/serre1/            buffer 1 s (lock)  ─────► v1/devices/me/telemetry
  zone1/co2         ─────────►  lookup token               token: zone1_token
                                                    ─────► v1/devices/me/telemetry
serres/marseille/              buffer 1 s (lock)           token: marseille_token
  tunnel-nord/      ─────────►  flush → publish
  zone1/sol/hum                                     ──X──  (TB indisponible → log)
```

## Prérequis

- ThingsBoard démarré et accessible (`docker compose --profile tb up -d`)
- Devices créés dans ThingsBoard avec leurs access tokens

## Configuration

```bash
cd bridge
cp config/devices.yaml.example config/devices.yaml
# Renseigner les vrais tokens dans devices.yaml
```

> `config/devices.yaml` est dans `.gitignore` — ne **jamais** le versionner.

### Trouver les tokens ThingsBoard

```
ThingsBoard UI → Tenant Admin → Devices → [clic sur le device] → Copy access token
```

### Ajouter un nouveau device

1. Créer le device dans l'UI ThingsBoard
2. Copier son token
3. Ajouter un bloc dans `bridge/config/devices.yaml` :

```yaml
  - site: nouveau-site
    serre: nouvelle-serre
    zone: nouvelle-zone
    tb_token: "LE_TOKEN_COPIE"
```

4. Relancer le bridge :

```bash
# Via Docker
docker compose --profile tb restart bridge

# En local
python bridge.py
```

## Lancement

### Via Docker (recommandé)

Le bridge est inclus dans le profil `tb` :

```bash
docker compose --profile tb up -d
docker compose logs -f bridge
```

### En local Python (pour debug)

```bash
cd bridge
python -m venv .venv && .venv\Scripts\activate   # Windows
pip install -r requirements.txt

# Créer un .env
MQTT_BROKER=localhost
MQTT_PORT=1883
TB_BROKER=localhost
TB_PORT=1884            # 1884 = port hôte du TB docker (pas 1883 déjà pris par Mosquitto)
DEVICES_CONFIG=config/devices.yaml

python bridge.py
```

### Mode debug verbeux

```bash
LOG_LEVEL=DEBUG python bridge.py
```

## Convention de translation des topics

| Topic Mosquitto | Clé ThingsBoard |
|---|---|
| `serres/…/air/temperature` | `air_temperature` |
| `serres/…/air/humidite` | `air_humidite` |
| `serres/…/sol/humidite` | `sol_humidite` |
| `serres/…/lumiere/lux` | `lumiere_lux` |
| `serres/…/co2` | `co2` |
| `serres/…/status` | `status` |
| `serres/…/etat/pompe` | `etat_pompe` |
| `serres/…/etat/ventilation` | `etat_ventilation` |
| `serres/…/cmd/*` | — (ignoré) |

La règle générale : `<categorie>/<mesure>` → `<categorie>_<mesure>` (underscore).
Pour les topics sans mesure (`co2`, `status`) : la clé est la catégorie seule.

## Tester avec un seul token

1. Configurer un seul device dans `devices.yaml`
2. Lancer le bridge — il ignore (avec WARNING) les topics des zones non configurées
3. Vérifier dans ThingsBoard que le device reçoit des données
4. Ajouter les autres tokens progressivement

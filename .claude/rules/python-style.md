# Rule : Python — Style et conventions

## Formatage

- Suivre PEP 8 strictement. Linter : `ruff check .`
- Longueur de ligne : 100 caractères maximum
- 2 lignes vides entre les fonctions/classes de premier niveau, 1 ligne entre les méthodes

## Type hints

Toujours annoter les signatures des fonctions et méthodes publiques.

```python
# ✓ Correct
def parse_topic(topic: str) -> dict[str, str]:
    ...

async def write_point(measurement: str, tags: dict[str, str], value: float) -> None:
    ...

# ✗ Interdit
def parse_topic(topic):
    ...
```

## Docstrings

Format Google style. Obligatoires sur les fonctions publiques non triviales.

```python
def parse_topic(topic: str) -> dict[str, str]:
    """Parse un topic MQTT en ses composantes.

    Args:
        topic: Topic MQTT au format serres/<customer>/...

    Returns:
        Dictionnaire avec les clés customer, site, serre, zone, categorie, mesure.

    Raises:
        ValueError: Si le topic ne respecte pas la convention à 7 segments.
    """
```

## Logging

Toujours utiliser le module `logging`. Jamais `print()` dans les services.

```python
import logging

log = logging.getLogger(__name__)

# ✓ Correct
log.info("Point écrit : %s %s=%.2f", measurement, field, value)
log.error("Connexion MQTT échouée : %s", err)

# ✗ Interdit
print(f"Point écrit : {measurement}")
```

## Ordre des imports

```python
# 1. Bibliothèques standard
import json
import logging
from typing import Any

# 2. Bibliothèques tierces
import paho.mqtt.client as mqtt
from influxdb_client import InfluxDBClient

# 3. Modules locaux
from .config import Settings
```

Un groupe par section, séparés par une ligne vide. Pas de mélange entre groupes.

## Constantes

Nommer en `UPPER_SNAKE_CASE`, définir en haut du module ou dans un fichier `constants.py`.

```python
# ✓ Correct
TOPIC_SEPARATOR = "/"
CUSTOMER_PREFIX = "c-"
MAX_RECONNECT_DELAY = 60

# ✗ Interdit
if len(parts) == 7:   # magic number
```

## Variables d'environnement

Lire avec `os.environ.get()` ou via un modèle Pydantic Settings. Ne jamais hardcoder.

```python
# ✓ Correct
MQTT_BROKER = os.environ.get("MQTT_BROKER", "localhost")

# ✗ Interdit
MQTT_BROKER = "mosquitto"
```

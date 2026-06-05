# Rule : Tests — pytest

## Framework et structure

Toujours utiliser **pytest**. Pas d'unittest, pas de tests inline dans `__main__`.

```
tests/
├── unit/
│   ├── test_collector.py
│   ├── test_bridge.py
│   └── test_simulator.py
└── integration/
    └── test_mqtt_flow.py
```

Convention de nommage : `test_<nom_de_la_fonction_testée>.py`
Chaque test : `def test_<ce_que_ça_fait>_<dans_quel_cas>():`

```python
# ✓ Noms expressifs
def test_parse_topic_returns_all_segments_for_valid_input():
def test_parse_topic_raises_on_missing_customer_prefix():

# ✗ Noms vagues
def test_parse():
def test_1():
```

## Couverture cible

80% minimum sur les services Python (`bridge/`, `collector/`, `simulator/`).
Mesurer avec `pytest --cov=. --cov-report=term-missing`.

## Mocks pour les dépendances externes

Mocker toujours MQTT, InfluxDB et ThingsBoard dans les tests unitaires.
Ne pas se connecter à un service réel dans les tests unitaires.

```python
from unittest.mock import MagicMock, patch

def test_on_message_writes_to_influx():
    mock_influx = MagicMock()
    with patch("collector.get_influx_client", return_value=mock_influx):
        on_message(client=None, userdata=None, msg=make_msg(
            topic="serres/c-jean/lyon/serre1/zone1/air/temperature",
            payload="22.5",
        ))
    mock_influx.write_api.return_value.write.assert_called_once()
```

## Fixtures

Définir les fixtures communes dans `tests/conftest.py`.

```python
# conftest.py
import pytest

@pytest.fixture
def valid_topic() -> str:
    return "serres/c-jean/lyon/serre1/zone1/air/temperature"

@pytest.fixture
def sample_point() -> dict:
    return {"customer": "c-jean", "site": "lyon", "value": 22.5}
```

## Tests d'intégration

Séparés dans `tests/integration/`. Ne tournent pas dans le CI par défaut
(nécessitent Docker). Lancer manuellement :

```bash
pytest tests/integration/ -v
```

## Ce qu'il faut tester en priorité

1. `parse_topic()` — cas valides, invalides, edge cases
2. `parse_payload()` — validation des plages de valeurs
3. Isolation multi-tenant — vérifier que le tag `customer` est toujours posé
4. Comportement sur payload malformé — pas de crash, log d'avertissement

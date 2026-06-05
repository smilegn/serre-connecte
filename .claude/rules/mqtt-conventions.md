# Rule : MQTT — Convention des topics

## Structure obligatoire

```
serres/<customer>/<site>/<serre>/<zone>/<catégorie>/<mesure>
```

7 segments exactement pour la télémétrie et les commandes.

## Règles de nommage

- Tout en **minuscules**
- Séparateur de mots : **tiret** `-` (jamais underscore `_`, jamais espace)
- Customer : toujours préfixé `c-` (ex: `c-jean`, `c-acme`, `c-ferme-dupont`)
- Pas d'accents, pas de caractères spéciaux

## Catégories reconnues

| Catégorie | Topics | Payload |
|-----------|--------|---------|
| `air` | `/air/temperature`, `/air/humidite` | float |
| `sol` | `/sol/humidite` | float |
| `lumiere` | `/lumiere/lux` | int |
| `co2` | `/co2` | int (ppm) |
| `etat` | `/etat/pompe`, `/etat/ventilation` | string / int |
| `cmd` | `/cmd/pompe`, `/cmd/ventilation` | string / int |
| `status` | `/status` | `"online"` / `"offline"` |
| `predictions` | `/predictions/besoin-eau` | float (Phase 4) |

## Topics spéciaux

**Status (LWT) :** publier avec `retain=True`. Mosquitto publie automatiquement
`"offline"` si la connexion est perdue sans déconnexion propre.

```
serres/c-jean/lyon/serre1/zone1/status   →   "online"  (retained)
```

**Commandes :** toujours sous `.../cmd/<actuateur>`. Payload : `"ON"` / `"OFF"` pour la pompe,
entier 0–100 pour la ventilation (% PWM).

## Exemples valides

```
serres/c-jean/lyon/serre1/zone1/air/temperature
serres/c-jean/lyon/serre1/zone-tomates/sol/humidite
serres/c-acme/marseille/tunnel-nord/zone1/cmd/pompe
serres/c-ferme-dupont/bordeaux/serre-b/germoir/lumiere/lux
```

## Exemples invalides

```
serres/jean/lyon/serre1/zone1/air/temperature     ✗  customer sans préfixe "c-"
serres/c-Jean/Lyon/Serre_1/Zone1/air/temperature  ✗  majuscules et underscore
serres/c-acme/temperature                         ✗  trop peu de segments
serres/c-jean/lyon/serre1/zone1/Air/Temp          ✗  majuscules dans catégorie/mesure
```

## Wildcards utiles

```
serres/#                      → tout le réseau (supervision admin)
serres/c-jean/#               → tout le périmètre de c-jean
serres/+/lyon/#               → tout Lyon, tous customers
serres/+/+/+/+/status         → statut de tous les ESP32
serres/+/+/+/+/air/temperature → toutes les températures
```

## Règle absolue

Ne jamais modifier cette convention sans mettre à jour simultanément :
`docs/mqtt-topics.md`, le simulateur, le bridge, le collector, et les flows Node-RED.

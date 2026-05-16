# Convention de Topics MQTT — Serre Connectée

## Structure hiérarchique

```
serres/<customer>/<site>/<serre>/<zone>/<categorie>/<mesure>
```

### Niveaux et rôles

| Niveau | Rôle | Convention | Exemples |
|---|---|---|---|
| `customer` | Client final (agriculteur ou entreprise) | Préfixe `c-` obligatoire | `c-jean`, `c-acme`, `c-ferme-dupont` |
| `site` | Emplacement géographique | Minuscules, tirets | `lyon`, `marseille`, `bordeaux-nord` |
| `serre` | Bâtiment ou tunnel | Minuscules, tirets | `serre1`, `tunnel-nord`, `serre-b` |
| `zone` | Sous-espace de culture | Minuscules, tirets | `zone1`, `zone-tomates`, `germoir` |

### Justification multi-customer (SaaS)

Le niveau `customer` est le premier segment pour permettre un filtrage efficace par client :
- Un agriculteur `c-jean` voit **uniquement** `serres/c-jean/#` dans son app mobile ThingsBoard
- L'administrateur (Tenant Admin) voit `serres/#` pour superviser tous les clients
- Deux customers peuvent avoir des sites/serres/zones homonymes sans collision

---

## Topics de télémétrie (ESP32 / simulateur → Broker)

| Topic | Type payload | Unité | Exemple |
|---|---|---|---|
| `serres/<customer>/<site>/<serre>/<zone>/air/temperature` | float | °C | `23.4` |
| `serres/<customer>/<site>/<serre>/<zone>/air/humidite` | float | %RH | `65.2` |
| `serres/<customer>/<site>/<serre>/<zone>/sol/humidite` | float | % | `72.0` |
| `serres/<customer>/<site>/<serre>/<zone>/lumiere/lux` | int | lux | `32400` |
| `serres/<customer>/<site>/<serre>/<zone>/co2` | int | ppm | `1050` |
| `serres/<customer>/<site>/<serre>/<zone>/status` | string | — | `online` / `offline` |
| `serres/<customer>/<site>/<serre>/<zone>/etat/pompe` | string | — | `ON` / `OFF` |
| `serres/<customer>/<site>/<serre>/<zone>/etat/ventilation` | int | % PWM | `75` |

> **`status`** est publié avec `retain=true` et configuré comme **Last Will Testament (LWT)** :
> Mosquitto publie automatiquement `offline` si la connexion est perdue sans déconnexion propre.

---

## Topics de commande (Broker / Node-RED → ESP32)

| Topic | Type payload | Valeurs acceptées | Exemple |
|---|---|---|---|
| `serres/<customer>/<site>/<serre>/<zone>/cmd/pompe` | string | `ON` / `OFF` | `ON` |
| `serres/<customer>/<site>/<serre>/<zone>/cmd/ventilation` | int | 0–100 (%) | `60` |

---

## Exemples concrets sur 2 customers

### Customer c-jean — Site Lyon

```
serres/c-jean/lyon/serre1/zone1/air/temperature        → 25.3
serres/c-jean/lyon/serre1/zone1/air/humidite           → 58.1
serres/c-jean/lyon/serre1/zone1/sol/humidite           → 67.5
serres/c-jean/lyon/serre1/zone1/lumiere/lux            → 41200
serres/c-jean/lyon/serre1/zone1/co2                    → 980
serres/c-jean/lyon/serre1/zone1/status                 → online       (retained)
serres/c-jean/lyon/serre1/zone1/etat/pompe             → OFF
serres/c-jean/lyon/serre1/zone1/cmd/pompe              → ON           (commande Node-RED)

serres/c-jean/lyon/serre1/zone-tomates/air/temperature → 26.1
serres/c-jean/lyon/serre1/zone-tomates/sol/humidite    → 45.2
```

### Customer c-acme — Site Marseille

```
serres/c-acme/marseille/tunnel-nord/zone1/air/temperature → 22.0
serres/c-acme/marseille/tunnel-nord/zone1/sol/humidite     → 80.0
serres/c-acme/marseille/tunnel-nord/zone1/status           → online    (retained)
serres/c-acme/marseille/tunnel-nord/zone1/etat/ventilation → 40
```

---

## Wildcards utiles

| Wildcard | Portée | Cas d'usage |
|---|---|---|
| `serres/#` | Tout le réseau, tous les customers | Supervision globale (Tenant Admin) |
| `serres/c-jean/#` | Toutes les serres de c-jean | Dashboard customer, app mobile |
| `serres/c-jean/lyon/#` | Toutes les serres de c-jean à Lyon | Dashboard site |
| `serres/+/lyon/#` | Tout Lyon, tous les customers | Comparaison inter-customers sur un site |
| `serres/+/+/+/+/status` | Statut de connexion de tous les ESP32 | Monitoring disponibilité |
| `serres/+/+/+/+/air/temperature` | Toutes les températures, tous customers | Comparaison globale |
| `serres/+/+/+/+/cmd/#` | Toutes les commandes émises | Audit/debug |
| `serres/c-acme/+/+/+/sol/humidite` | Humidité sol de tous les sites c-acme | Planification irrigation |

---

## Règles de nommage

1. **Minuscules uniquement** — pas de majuscules
2. **Tiret `-`** pour séparer les mots — pas de `_`, pas d'espaces
3. **Pas d'accents ni de caractères spéciaux**
4. **Customer** : toujours préfixé `c-` pour éviter toute ambiguïté avec les sites
5. **Segments courts** — max ~20 caractères par segment

**Valide :**
```
serres/c-jean/lyon/serre1/zone-tomates/air/temperature
serres/c-acme/marseille/tunnel-nord/zone1/cmd/pompe
serres/c-ferme-dupont/bordeaux/serre-b/germoir/lumiere/lux
```

**Invalide :**
```
serres/jean/lyon/serre1/zone1/air/temperature     ✗  customer sans préfixe "c-"
serres/c-Jean/Lyon/Serre_1/Zone1/air/temperature  ✗  majuscules, underscore
serres/c-acme/bordeaux/serre2/zone_légumes/co2    ✗  underscore, accent
```

---

## Hiérarchie des données

```
Customer (c-jean)
├── Site (lyon)
│   └── Serre (serre1)
│       ├── Zone (zone1)         ← ESP32 #1 + capteurs
│       └── Zone (zone-tomates)  ← ESP32 #2 + capteurs
└── Site (aix)
    └── ...

Customer (c-acme)
└── Site (marseille)
    └── Serre (tunnel-nord)
        └── Zone (zone1)         ← ESP32 #3 + capteurs
```

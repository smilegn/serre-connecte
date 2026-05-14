# Convention de Topics MQTT — Serre Connectée

## Structure hiérarchique

```
serres/<site>/<serre>/<zone>/<categorie>/<mesure>
```

### Justification multi-tenant

Trois niveaux d'isolation permettent de déployer la même stack pour N sites :

| Niveau | Rôle | Exemple |
|---|---|---|
| `site` | Entité géographique ou organisationnelle | `lyon`, `marseille`, `paris` |
| `serre` | Bâtiment ou tunnel au sein du site | `serre1`, `tunnel-nord`, `serre-b` |
| `zone` | Sous-espace cultivé avec ses propres capteurs | `zone-tomates`, `germoir`, `zone-laitue` |

Chaque ESP32 est responsable d'**une zone**. Un site peut avoir N serres, chaque serre N zones.

---

## Topics de télémétrie (ESP32 → Broker)

| Topic | Type payload | Unité | Exemple |
|---|---|---|---|
| `serres/<site>/<serre>/<zone>/air/temperature` | float | °C | `23.4` |
| `serres/<site>/<serre>/<zone>/air/humidite` | float | %RH | `65.2` |
| `serres/<site>/<serre>/<zone>/sol/humidite` | float | % | `72.0` |
| `serres/<site>/<serre>/<zone>/lumiere/lux` | int | lux | `32400` |
| `serres/<site>/<serre>/<zone>/co2` | int | ppm | `1050` |
| `serres/<site>/<serre>/<zone>/status` | string | — | `online` / `offline` |
| `serres/<site>/<serre>/<zone>/etat/pompe` | string | — | `ON` / `OFF` |
| `serres/<site>/<serre>/<zone>/etat/ventilation` | int | % PWM | `75` |

> **`status`** est publié avec `retain=true` et configuré comme **Last Will Testament (LWT)** :
> Mosquitto publie automatiquement `offline` si la connexion est perdue sans déconnexion propre.

---

## Topics de commande (Broker → ESP32)

| Topic | Type payload | Valeurs acceptées | Exemple |
|---|---|---|---|
| `serres/<site>/<serre>/<zone>/cmd/pompe` | string | `ON` / `OFF` | `ON` |
| `serres/<site>/<serre>/<zone>/cmd/ventilation` | int | 0–100 (%) | `60` |

---

## Exemples concrets sur 3 sites

### Site Lyon — serre1 — zone-tomates

```
serres/lyon/serre1/zone-tomates/air/temperature   → 25.3
serres/lyon/serre1/zone-tomates/air/humidite       → 58.1
serres/lyon/serre1/zone-tomates/sol/humidite       → 67.5
serres/lyon/serre1/zone-tomates/lumiere/lux        → 41200
serres/lyon/serre1/zone-tomates/co2                → 980
serres/lyon/serre1/zone-tomates/status             → online       (retained)
serres/lyon/serre1/zone-tomates/etat/pompe         → OFF
serres/lyon/serre1/zone-tomates/etat/ventilation   → 50
serres/lyon/serre1/zone-tomates/cmd/pompe          → ON           (commande reçue)
serres/lyon/serre1/zone-tomates/cmd/ventilation    → 70           (commande reçue)
```

### Site Marseille — tunnel-nord — germoir

```
serres/marseille/tunnel-nord/germoir/air/temperature  → 22.0
serres/marseille/tunnel-nord/germoir/air/humidite      → 74.3
serres/marseille/tunnel-nord/germoir/sol/humidite      → 80.0
serres/marseille/tunnel-nord/germoir/lumiere/lux       → 0
serres/marseille/tunnel-nord/germoir/co2               → 850
serres/marseille/tunnel-nord/germoir/status            → online    (retained)
serres/marseille/tunnel-nord/germoir/etat/pompe        → ON
serres/marseille/tunnel-nord/germoir/etat/ventilation  → 40
```

### Site Paris — serre-b — zone-laitue (hors ligne)

```
serres/paris/serre-b/zone-laitue/status            → offline      (retained, LWT déclenché)
```

---

## Wildcards utiles

| Wildcard | Portée | Cas d'usage |
|---|---|---|
| `serres/#` | Tout le réseau | Supervision globale |
| `serres/lyon/#` | Tout le site Lyon | Dashboard d'un site |
| `serres/lyon/serre1/#` | Toute la serre1 | Dashboard d'une serre |
| `serres/+/+/+/air/temperature` | Températures air de toutes les zones | Comparaison multi-sites |
| `serres/+/+/+/status` | Statut de connexion de tous les ESP32 | Monitoring disponibilité |
| `serres/+/+/+/cmd/#` | Toutes les commandes émises | Audit/debug |
| `serres/lyon/+/+/sol/humidite` | Humidité sol de toutes les zones Lyon | Planification irrigation |

---

## Règles de nommage

1. **Minuscules uniquement** — pas de majuscules
2. **Tiret `-`** pour séparer les mots — pas de `_`, pas d'espaces
3. **Pas d'accents ni de caractères spéciaux**
4. **Segments courts et descriptifs** — max ~20 caractères par segment

**Valide :**
```
serres/lyon/serre1/zone-tomates/air/temperature
serres/marseille/tunnel-nord/germoir/cmd/pompe
serres/paris/serre-b/zone-laitue/lumiere/lux
```

**Invalide :**
```
serres/Lyon/Serre_1/Zone Tomates/air/temperature   ✗  majuscules, underscore, espace
serres/bordeaux/serre2/zone_légumes/sol/humidité   ✗  underscore, accents
serres/PARIS/SerreB/ZoneLaitue/lumiere/lux         ✗  majuscules, pas de séparateur
```

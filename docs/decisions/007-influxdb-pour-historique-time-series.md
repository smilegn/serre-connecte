# ADR-007 — InfluxDB pour le stockage des séries temporelles

- **Date :** 2026-05-14
- **Status :** Accepted
- **Décideur :** Lansana Condé

## Contexte

Les capteurs (température, humidité, luminosité) produisent des points de
données toutes les 5 secondes. Il faut stocker cet historique pour les
dashboards Grafana (admin) et pour le futur module ML (entraînement de
modèles prédictifs). ThingsBoard stocke les données récentes mais son
stockage n'est pas optimisé pour les requêtes analytiques longue durée.

## Décision

Utiliser InfluxDB 2.7 comme base de données principale pour l'historique
temps réel, alimentée par un service Python dédié (collector) qui souscrit
à `serres/#` sur Mosquitto et écrit chaque point avec les tags
`customer`, `site`, `serre`, `zone`.

## Alternatives considérées

| Option | Raison du rejet |
|--------|----------------|
| PostgreSQL avec TimescaleDB | Gestion de la rétention et du downsampling plus complexe. Requêtes analytiques plus lourdes à écrire (SQL vs Flux). |
| ThingsBoard uniquement | ThingsBoard CE stocke les données en PostgreSQL sans optimisation time-series. Requêtes lentes au-delà de quelques mois d'historique. Pas d'accès direct pour Grafana. |
| Prometheus | Conçu pour les métriques d'infrastructure (pull-based), pas pour les données capteurs IoT (push-based). Modèle de données inadapté. |
| ClickHouse | Excellent pour l'analytique, mais surdimensionné pour un MVP. Pas de client Python aussi mature qu'InfluxDB. |

## Conséquences

**Positives :**
- Requêtes Flux natives pour les agrégations temporelles (moyenne/heure, max/jour)
- Rétention et downsampling configurables (Tasks InfluxDB) — ex: 1 point/min après 7 jours
- Tags multi-dimensionnels (`customer`, `site`, `serre`, `zone`) pour filtrer efficacement
- Datasource Grafana native — configuration triviale
- Client Python officiel (`influxdb-client`) bien maintenu
- InfluxDB Edge (tampon 7 jours) + InfluxDB Cloud (historique long terme) : même API

**Négatives / risques :**
- Flux (langage de requête) a une syntaxe non standard — courbe d'apprentissage
- InfluxDB 2.x n'a pas de moteur ML intégré — il faudra exporter en CSV/Parquet pour l'entraînement
- Le token admin (`my-super-secret-admin-token`) doit impérativement être changé avant la mise en prod

**ADR liées :** ADR-006 (InfluxDB aussi déployé sur l'Edge comme tampon), ADR-004 (tags customer)

# ADR — Architectural Decision Records

Ce dossier documente les décisions d'architecture importantes du projet
Serre Connectée. Chaque décision est enregistrée une fois, avec son contexte
et ses conséquences, pour éviter de rejouer les mêmes débats plus tard.

## Pourquoi documenter les décisions ?

Une décision prise sans contexte est incompréhensible 6 mois après.
Ces fichiers répondent à "pourquoi ce choix ?" — pas à "comment ça marche ?"
(la doc technique couvre ça). Ils permettent aussi de réévaluer une décision
si les contraintes changent.

## Format

```markdown
# ADR-NNN — Titre court

- **Date :** AAAA-MM-JJ
- **Status :** Accepted | Superseded by ADR-NNN | Deprecated
- **Décideur :** (qui a pris la décision)

## Contexte
Pourquoi ce choix était nécessaire — contraintes, objectifs, état du projet.

## Décision
Ce qu'on a décidé, en une phrase directe.

## Alternatives considérées
| Option | Raison du rejet |
|--------|----------------|
| ... | ... |

## Conséquences
**Positives :** ...
**Négatives / risques :** ...
**ADR liées :** ADR-NNN, ADR-NNN
```

## Numérotation

Fichiers nommés `NNN-titre-court-kebab-case.md` (NNN = 001, 002, …).
Ne pas réutiliser un numéro — préférer "Superseded by ADR-NNN" plutôt que modifier.

## Status possibles

| Status | Signification |
|--------|---------------|
| `Accepted` | Décision active, toujours valide |
| `Superseded by ADR-NNN` | Remplacée par une décision plus récente |
| `Deprecated` | Abandonnée sans remplacement direct |
| `Proposed` | En discussion, pas encore tranchée |

## Index

| # | Titre | Status | Date |
|---|-------|--------|------|
| [001](001-choix-thingsboard-vs-home-assistant.md) | Choix ThingsBoard comme plateforme IoT | Accepted | 2026-05-14 |
| [002](002-stack-docker-compose-monorepo.md) | Stack Docker Compose en monorepo | Accepted | 2026-05-14 |
| [003](003-convention-mqtt-topics-multi-tenant.md) | Convention MQTT topics multi-tenant | Accepted | 2026-05-14 |
| [004](004-architecture-multi-customer-saas.md) | Architecture multi-customer SaaS | Accepted | 2026-05-16 |
| [005](005-stack-python-esphome.md) | Python pour les services, ESPHome pour le firmware | Accepted | 2026-05-14 |
| [006](006-multi-tenant-cloud-single-tenant-edge.md) | Cloud mutualisé + Edge single-tenant | Accepted | 2026-05-14 |
| [007](007-influxdb-pour-historique-time-series.md) | InfluxDB pour l'historique temps réel | Accepted | 2026-05-14 |
| [008](008-nodered-conserve-pour-logique-controle.md) | Node-RED conservé pour la logique de contrôle | Accepted | 2026-05-14 |

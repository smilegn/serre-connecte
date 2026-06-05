# ADR-002 — Stack Docker Compose en monorepo

- **Date :** 2026-05-14
- **Status :** Accepted
- **Décideur :** Lansana Condé

## Contexte

Le projet comprend plusieurs services interdépendants (Mosquitto, ThingsBoard,
InfluxDB, Grafana, Node-RED, bridge Python, collector Python, simulateur Python,
ESPHome). Il faut un moyen de les orchestrer localement pour le développement
et de les déployer sur le VPS et les Raspberry Pi. Le projet est développé
seul, sans équipe DevOps dédiée.

## Décision

Organiser tous les services dans un monorepo avec Docker Compose,
structuré en profils (`tb`, `analytics`, `sim`, `firmware`) pour démarrer
uniquement les services nécessaires selon le contexte.

## Alternatives considérées

| Option | Raison du rejet |
|--------|----------------|
| Kubernetes (k8s) | Sur-dimensionné pour un MVP solo. Courbe d'apprentissage et complexité opérationnelle injustifiées à ce stade. |
| Multi-repo (un repo par service) | Synchronisation inter-repos fastidieuse pour un développeur solo. Les versions des services sont liées. |
| Docker Compose sans profils | Forcerait à démarrer tous les services (dont ThingsBoard lourd) même pour un test MQTT simple. |
| Ansible + bare metal | Pas de reproductibilité locale. Débogage plus difficile. |

## Conséquences

**Positives :**
- `docker compose --profile sim up -d` : stack de test en 30 secondes
- Tous les services versionnés ensemble — pas de dérive de configuration
- Profils distincts : dev léger (Mosquitto + sim) vs. stack complète
- Volumes dans `docker/` → données persistées entre redémarrages
- Transition vers Kubernetes possible en réutilisant les images Docker

**Négatives / risques :**
- Monorepo plus lourd à cloner avec le temps (volumes gitignorés, mais configs présentes)
- Docker Compose n'est pas un orchestrateur de production : pas de rolling update, pas de health-based restart avancé
- Les volumes ThingsBoard et InfluxDB sont lourds (plusieurs Go) — pas versionnés mais présents sur le disque

**ADR liées :** ADR-001 (ThingsBoard), ADR-006 (Cloud mutualisé / Edge single-tenant)

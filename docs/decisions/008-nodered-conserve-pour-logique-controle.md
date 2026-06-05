# ADR-008 — Node-RED conservé pour la logique de contrôle Edge

- **Date :** 2026-05-14
- **Status :** Accepted
- **Décideur :** Lansana Condé

## Contexte

La logique de contrôle (déclencher l'irrigation quand l'humidité du sol passe
sous un seuil, activer la ventilation si la température dépasse un maximum)
doit tourner sur l'Edge pour garantir l'autonomie offline. Il faut choisir
entre écrire cette logique en Python ou conserver Node-RED, déjà présent
dans la stack et dont les flows existent et fonctionnent.

## Décision

Conserver Node-RED pour la logique de contrôle Edge. Ne pas réécrire
les flows en Python. Node-RED est configuré via son UI (`http://localhost:1880`)
uniquement — jamais en éditant le JSON des flows directement.

## Alternatives considérées

| Option | Raison du rejet |
|--------|----------------|
| Service Python dédié (règles codées) | Logique de contrôle moins visible et modifiable sans déploiement. Node-RED permet aux non-développeurs d'ajuster les seuils. |
| ESPHome automation | Limité aux règles simples locales à un ESP32. Pas de corrélation inter-zones ni de règles complexes multi-capteurs. |
| ThingsBoard Rule Engine | Tourne sur le Cloud — dépend d'internet. Inacceptable pour la logique critique de contrôle (voir ADR-006). |
| Home Assistant Automations | Conçu pour la domotique personnelle, pas adapté au multi-customer industriel (voir ADR-001). |

## Conséquences

**Positives :**
- Les flows Node-RED existants fonctionnent — pas de rewriting
- Logique de contrôle visible et modifiable via UI (pas de redéploiement Python)
- Idéal pour les seuils ajustables par le client ou le technicien sur site
- Nœuds MQTT natifs — abonnement à `serres/<customer>/<site>/#` trivial
- Persistance des flows dans `docker/nodered/data/` (volume Docker)

**Négatives / risques :**
- Flows Node-RED non versionnés dans Git de manière lisible (le JSON est lourd et non diff-friendly)
- Logique métier dans un outil visuel — moins testable qu'un service Python
- Dépendance forte : migrer vers Python nécessiterait de réécrire toute la logique
- Règle absolue : ne jamais éditer le JSON `flows.json` directement — les changements doivent passer par l'UI

**ADR liées :** ADR-006 (logique de contrôle sur l'Edge), ADR-002 (Node-RED dans le Docker Compose)

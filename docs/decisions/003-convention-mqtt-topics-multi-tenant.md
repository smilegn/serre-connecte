# ADR-003 — Convention MQTT topics multi-tenant

- **Date :** 2026-05-14
- **Status :** Accepted
- **Décideur :** Lansana Condé

## Contexte

Le broker Mosquitto est partagé entre plusieurs clients (customers). Sans
convention stricte sur les topics, deux customers pourraient publier sur des
topics identiques, ThingsBoard ne saurait pas à quel customer affecter un
message, et les ACL seraient impossibles à écrire proprement. La convention
doit aussi être lisible pour un humain qui debug en ligne de commande.

## Décision

Adopter la structure hiérarchique suivante, avec `customer` en premier niveau :

```
serres/<customer>/<site>/<serre>/<zone>/<catégorie>/<mesure>
```

Avec la règle de nommage : minuscules, tirets, préfixe `c-` obligatoire
sur les customer IDs. Voir `docs/mqtt-topics.md` pour la spécification complète.

## Alternatives considérées

| Option | Raison du rejet |
|--------|----------------|
| `serres/<serre>/<zone>/...` (sans customer) | Impossible de filtrer par customer côté ThingsBoard ou ACL Mosquitto. Collision si deux customers ont la même serre. |
| `<customer>/serres/<site>/...` (sans préfixe "serres") | Moins lisible dans les logs. Le préfixe `serres/` permet un wildcard global `serres/#` pour la supervision admin. |
| Topics plats `<customer>-<site>-<zone>-temperature` | Non hiérarchique — impossible d'utiliser les wildcards MQTT `+` et `#`. |
| UUIDs plutôt que noms lisibles | Debug impossible en ligne de commande (`mosquitto_sub`). |

## Conséquences

**Positives :**
- ACL Mosquitto triviale : `serres/c-jean/#` pour le customer c-jean
- ThingsBoard reçoit le customer depuis le topic — pas besoin de métadonnées supplémentaires
- Wildcard admin `serres/#` pour surveiller tout le réseau
- Lisible sans outil lors d'un debug MQTT
- Deux customers peuvent avoir des sites/zones homonymes sans collision

**Négatives / risques :**
- Topics longs (jusqu'à 7 segments) — verbeux dans les logs
- La convention est immuable : la changer rétroactivement impacterait bridge, collector, firmware et Node-RED simultanément
- Le préfixe `c-` sur les customers est une contrainte d'onboarding à documenter

**ADR liées :** ADR-004 (multi-customer SaaS), ADR-006 (Cloud mutualisé)

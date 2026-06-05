# ADR-004 — Architecture multi-customer SaaS

- **Date :** 2026-05-16
- **Status :** Accepted
- **Décideur :** Lansana Condé

## Contexte

Le projet a démarré avec une architecture mono-customer (une serre, un client
fictif). En mai 2026, le projet est refactorisé pour devenir un vrai SaaS
multi-tenant : plusieurs agriculteurs clients, chacun avec ses propres serres
et capteurs. Il faut décider comment structurer le code, les dossiers, les
variables d'environnement et les conventions de nommage pour supporter N
customers sans duplication de code ni d'infrastructure.

## Décision

Un seul déploiement Cloud pour tous les customers (infrastructure mutualisée),
chaque customer identifié par son `customer_id` préfixé `c-`. L'isolation
est assurée par les ACL MQTT, ThingsBoard Customers et les tags InfluxDB.
Ajouter un customer = configuration pure (pas de nouveau déploiement).

## Alternatives considérées

| Option | Raison du rejet |
|--------|----------------|
| Une instance complète par customer (stack dédiée) | Coût infrastructure linéaire avec le nombre de customers. Ingérable au-delà de 5 clients. |
| Isolation par base de données séparée (database-per-tenant) | Complexité opérationnelle forte. ThingsBoard CE ne le supporte pas nativement. |
| Namespace Kubernetes par customer | Prématuré pour un MVP. Introduit Kubernetes trop tôt (voir ADR-002). |

## Conséquences

**Positives :**
- Onboarding d'un nouveau customer sans déploiement : créer le Customer ThingsBoard + ACL MQTT + provisionner un RPi
- Coût infra constant quelle que soit la croissance du nombre de customers
- Code et services partagés → une seule codebase à maintenir
- InfluxDB tags (`customer`, `site`, `serre`, `zone`) permettent des requêtes cross-customer pour l'admin

**Négatives / risques :**
- Un bug dans le bridge ou le collector peut impacter tous les customers simultanément
- La performance ThingsBoard est partagée — un customer "bruyant" peut dégrader les autres
- L'isolation repose sur la discipline de configuration (ACL, tags) — une erreur d'attribution expose les données d'un customer

**ADR liées :** ADR-003 (convention MQTT), ADR-006 (Cloud mutualisé / Edge single-tenant)

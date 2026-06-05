# ADR-001 — Choix de ThingsBoard CE comme plateforme IoT

- **Date :** 2026-05-14
- **Status :** Accepted
- **Décideur :** Lansana Condé

## Contexte

Le projet nécessite une plateforme pour gérer les devices IoT (ESP32),
visualiser les données capteurs côté client agriculteur, envoyer des alertes
et exposer une app mobile sans développement custom. Le projet est orienté
SaaS multi-tenant dès le départ, ce qui implique une gestion native
des customers et de leurs périmètres de données.

## Décision

Utiliser ThingsBoard Community Edition comme plateforme IoT pour la gestion
des devices, les dashboards clients et les alertes.

## Alternatives considérées

| Option | Raison du rejet |
|--------|----------------|
| Home Assistant | Conçu pour la domotique personnelle, pas multi-tenant. Pas d'API device management ni de gestion customers. |
| Grafana seul | Visualisation uniquement — pas de device management, pas d'app mobile, pas d'alertes natives IoT. |
| Développement custom (FastAPI + Vue.js) | Trop long à développer pour un MVP. ThingsBoard offre dashboards, alertes et app mobile out-of-the-box. |
| AWS IoT Core | SaaS payant, vendor lock-in fort, complexité d'intégration disproportionnée pour un MVP. |

## Conséquences

**Positives :**
- App mobile clients disponible sans développement (ThingsBoard mobile app)
- Gestion native des Customers/Tenants — isolation par design
- Alertes configurables sans code (règles dans l'UI)
- MQTT natif — pas de proxy supplémentaire
- Auto-hébergeable → pas de coût par message

**Négatives / risques :**
- Premier démarrage lent (~2 minutes, initialisation PostgreSQL embarqué)
- ThingsBoard CE est monothread sur certains traitements — limite ~500 devices actifs
- UI d'administration complexe et peu intuitive
- Dépendance forte : migrer hors de ThingsBoard serait coûteux

**ADR liées :** ADR-002 (Docker Compose), ADR-006 (architecture Cloud mutualisé)

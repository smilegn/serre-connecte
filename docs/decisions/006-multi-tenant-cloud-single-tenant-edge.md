# ADR-006 — Cloud mutualisé, Edge single-tenant par site

- **Date :** 2026-05-14
- **Status :** Accepted
- **Décideur :** Lansana Condé

## Contexte

Un projet IoT agricole doit fonctionner même sans internet (les serres sont
parfois en zone rurale à connectivité médiocre). Il faut décider comment
répartir les responsabilités entre un éventuel cloud centralisé et un
déploiement local chez le client. La décision impacte la résilience,
le coût d'infrastructure et la complexité d'onboarding.

## Décision

Un seul déploiement Cloud mutualisé (VPS unique) pour tous les customers.
Chaque site client dispose d'un Raspberry Pi autonome (Edge) avec sa propre
stack locale (Mosquitto + Node-RED + InfluxDB tampon). L'Edge fonctionne
en autonomie complète si internet est coupé.

## Alternatives considérées

| Option | Raison du rejet |
|--------|----------------|
| Cloud only (pas d'Edge) | Dépendance totale à internet. Panne internet = perte de contrôle des actionneurs (pompe, ventilation). Inacceptable pour une serre. |
| Edge only (pas de Cloud) | Pas d'accès distant pour le client (app mobile). Pas d'historique long terme. Impossible de gérer N sites depuis un point central. |
| Cloud par customer (instance dédiée) | Coût infra multiplié par N customers. Voir ADR-004. |

## Conséquences

**Positives :**
- Résilience offline : Node-RED continue d'arroser même sans internet
- InfluxDB Edge conserve 7 jours de données — pas de perte si connexion coupée
- Bridge MQTT bufferise (max 1000 messages) et rejoue à la reconnexion
- Séparation claire des responsabilités : logique de contrôle sur Edge, analytics et app mobile sur Cloud
- Scalabilité Cloud indépendante du nombre de sites Edge

**Négatives / risques :**
- Deux stacks à maintenir : Cloud (VPS) et Edge (RPi par site)
- Onboarding plus lourd : provisionner un RPi physiquement avant la mise en service
- Dépendance matérielle (RPi) chez chaque client : pannes hardware à gérer sur site
- Latence de synchronisation Edge→Cloud (dépend de la qualité internet du site)

**ADR liées :** ADR-001 (ThingsBoard sur le Cloud), ADR-003 (convention MQTT bridge), ADR-004 (multi-customer)

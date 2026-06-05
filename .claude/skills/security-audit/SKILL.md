---
name: security-audit
description: |
  Effectue un audit de sécurité complet du projet : vérifie les secrets exposés,
  la configuration TLS, les ACL MQTT, la validation des inputs, les logs,
  les dépendances Python. Produit un rapport structuré par sévérité.
  Référence formation : Module 13 — Sécurité des systèmes IA.
  Utiliser quand : "audit sécurité", "vérifie la sécurité", "scan sécurité",
  "cherche des secrets", "est-ce que le projet est sécurisé ?".
triggers:
  - "audit sécurité"
  - "vérifie la sécurité"
  - "scan sécurité"
  - "cherche des secrets"
  - "est-ce que le projet est sécurisé"
parameters: []
---

## Objectif

Identifier les risques de sécurité par ordre de sévérité et produire
un rapport actionnable. Référence : `.claude/rules/security.md`.

## Instructions d'exécution

Lancer d'abord le script automatique :
```bash
bash .claude/skills/security-audit/scripts/scan.sh
```
Puis compléter avec les vérifications manuelles ci-dessous.

---

## Checklist d'audit — 22 points

### CRITIQUE — À corriger immédiatement

- [ ] **C1** Aucun token/mot de passe en clair dans les fichiers versionnés
  ```bash
  git log --all --full-history -- "*.yaml" "*.env" "*.py" | grep -i "token\|password\|secret"
  ```
- [ ] **C2** `bridge/config/devices.yaml` absent du repo (dans `.gitignore`)
  ```bash
  git ls-files bridge/config/devices.yaml   # doit retourner vide
  ```
- [ ] **C3** `firmware/secrets.yaml` absent du repo
  ```bash
  git ls-files firmware/secrets.yaml        # doit retourner vide
  ```
- [ ] **C4** Aucun fichier `.env` (non `.example`) commité
  ```bash
  git ls-files | grep "\.env$"              # doit retourner vide
  ```
- [ ] **C5** Pas de `eval()` ou `exec()` sur des données MQTT externes
  ```bash
  grep -rn "eval(\|exec(" --include="*.py" bridge/ collector/ simulator/
  ```
- [ ] **C6** Pas de `subprocess(..., shell=True)` avec données externes
  ```bash
  grep -rn "shell=True" --include="*.py" .
  ```

### ÉLEVÉ — À corriger avant mise en production

- [ ] **E1** Token InfluxDB dev (`my-super-secret-admin-token`) changé en prod
  ```bash
  grep -rn "my-super-secret-admin-token" --include="*.yml" --include="*.yaml" .
  ```
- [ ] **E2** Broker Cloud configuré avec `allow_anonymous false`
  Vérifier la config Mosquitto production (pas le dev local)
- [ ] **E3** ACL MQTT définies par customer (`serres/c-jean/#`, pas `serres/#`)
  Vérifier `docker/mosquitto/config/mosquitto.conf`
- [ ] **E4** TLS activé sur le port 8883 (broker Cloud)
  Vérifier la présence des certificats et `cafile`, `certfile`, `keyfile`
- [ ] **E5** Pas de secrets dans les logs Python
  ```bash
  grep -rn "log.*token\|log.*password\|log.*secret" --include="*.py" -i .
  ```
- [ ] **E6** Validation des payloads MQTT (pas de crash sur payload malformé)
  Vérifier que chaque `on_message` a un try/except + validation de plage

### MOYEN — Bonne pratique, améliorer dès que possible

- [ ] **M1** Tous les `*.example` sont présents pour les fichiers secrets
  ```bash
  ls bridge/config/devices.yaml.example
  ls firmware/secrets.yaml.example
  ls simulator/.env.example
  ls edge/.env.example
  ```
- [ ] **M2** `.gitignore` couvre tous les fichiers sensibles
  Vérifier : `*.env`, `.env`, `devices.yaml`, `secrets.yaml`, `*.key`, `*.pem`
- [ ] **M3** Dépendances Python sans vulnérabilités connues
  ```bash
  pip install safety && safety check -r bridge/requirements.txt
  pip install safety && safety check -r collector/requirements.txt
  ```
- [ ] **M4** Pas de port admin exposé sur 0.0.0.0 en production
  Vérifier les `ports:` dans `cloud/docker-compose.yml`
- [ ] **M5** Passwords InfluxDB/Grafana changés par rapport aux valeurs dev
  (`Influx2026!`, `Grafana2026!` ne doivent pas être utilisés en prod)

### BAS — Amélioration de la posture de sécurité

- [ ] **B1** HTTPS activé sur ThingsBoard et Grafana (via reverse proxy)
- [ ] **B2** Accès SSH aux Raspberry Pi restreint (clé uniquement, pas de password)
- [ ] **B3** VLAN IoT séparé du réseau management sur les sites clients
- [ ] **B4** Rotation des tokens ThingsBoard documentée (fréquence recommandée : 1 an)

---

## Format du rapport à produire

```markdown
# Rapport d'audit sécurité — Serre Connectée
Date : AAAA-MM-JJ

## Résumé
- Critique : N points
- Élevé    : N points
- Moyen    : N points
- Bas      : N points

## Points critiques
### C2 — devices.yaml commité par erreur
Risque : exposition de tous les tokens ThingsBoard.
Correction : `git rm --cached bridge/config/devices.yaml && git commit`

## Points élevés
...

## Points conformes (OK)
...
```

## Après l'audit

Pour chaque point critique ou élevé trouvé :
1. Créer une issue GitHub (ou note de suivi)
2. Corriger dans une branche dédiée `fix/security-<point>`
3. Relancer `scan.sh` pour valider la correction

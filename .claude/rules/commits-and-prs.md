# Rule : Commits et Pull Requests

## Convention de commits (Conventional Commits)

Format : `<type>: <description courte en minuscules>`

| Type | Usage |
|------|-------|
| `feat` | Nouvelle fonctionnalité |
| `fix` | Correction de bug |
| `docs` | Documentation uniquement |
| `refactor` | Refactoring sans changement de comportement |
| `test` | Ajout ou correction de tests |
| `chore` | Maintenance, dépendances, config CI |

```bash
# ✓ Exemples corrects
feat: ajouter le collector MQTT → InfluxDB
fix: corriger le parsing des topics sans préfixe c-
docs: ajouter ADR-009 sur le choix de ChromaDB
refactor: extraire la validation des topics dans un module dédié
test: couvrir les cas d'erreur de parse_payload
chore: mettre à jour paho-mqtt vers 2.1

# ✗ Exemples incorrects
Mise à jour du code
fix bug
wip
feat: Ajouter le Collector MQTT vers InfluxDB.  (majuscule + point final)
```

## Corps du commit (optionnel mais recommandé)

Expliquer **pourquoi**, pas ce que le diff montre déjà.

```
fix: ignorer les payloads hors plage plutôt que crasher

Le simulateur peut émettre des valeurs aberrantes pendant le démarrage
(température à 0.0 avant calibration). Un crash du collector coupe
l'enregistrement pour tous les customers — mieux vaut logger et continuer.
```

## Granularité

Un commit = un changement logique cohérent.

```bash
# ✓ Correct — commits atomiques
git commit -m "feat: ajouter le tag zone sur les points InfluxDB"
git commit -m "test: couvrir parse_topic avec les nouveaux segments"

# ✗ Interdit — fourre-tout
git commit -m "feat: collector + fix bug + update doc + new tests"
```

## Pull Requests

**1 PR = 1 sujet.** Pas de features supplémentaires dans un bugfix.

Description minimale d'une PR :

```markdown
## Contexte
Pourquoi cette PR est nécessaire.

## Changements
- Quoi a été modifié (liste bullet)

## Tests effectués
- [ ] Stack sim démarrée, données reçues dans InfluxDB
- [ ] Tests unitaires passent : `pytest tests/unit/`
- [ ] Isolation multi-tenant vérifiée (c-jean ne voit pas c-acme)
```

## Avant de commiter

```bash
ruff check .              # pas d'erreur de lint
pytest tests/unit/        # tous les tests passent
git diff --staged         # relire le diff — pas de secret, pas de debug
```

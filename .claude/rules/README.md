# .claude/rules/ — Règles projet pour Claude Code

## Ce que sont les rules

Les rules sont des instructions précises et contextuelles qui étendent CLAUDE.md.
Là où CLAUDE.md donne la vue d'ensemble (vision, stack, commandes), les rules
donnent les règles métier et les conventions par domaine.

**CLAUDE.md** = "qui est ce projet, comment il fonctionne"
**rules/** = "comment écrire du code correct dans ce projet"

## Comment Claude les lit

Claude Code charge automatiquement les fichiers de ce dossier comme contexte
additionnel. Chaque fichier est court et ciblé — une rule par domaine,
pas de redondance avec CLAUDE.md.

## Quand mettre quelque chose dans rules/ vs CLAUDE.md

| Dans CLAUDE.md | Dans rules/ |
|----------------|-------------|
| Stack technique | Conventions de style Python |
| Commandes Docker | Convention de nommage MQTT exacte |
| Ports des services | Règles de sécurité par cas |
| Architecture globale | Checklist avant chaque PR |
| À ne jamais faire (liste courte) | Règles détaillées par domaine |

Règle générale : si la règle tient en 1 ligne dans CLAUDE.md, elle y reste.
Si elle nécessite des exemples ou une checklist, elle va dans rules/.

## Convention de nommage

```
<domaine>-<sujet>.md
```

Exemples : `python-style.md`, `mqtt-conventions.md`, `docker-conventions.md`

## Index des rules

| Fichier | Domaine |
|---------|---------|
| [python-style.md](python-style.md) | Style et conventions Python |
| [mqtt-conventions.md](mqtt-conventions.md) | Convention des topics MQTT |
| [docker-conventions.md](docker-conventions.md) | Docker Compose et containers |
| [security.md](security.md) | Sécurité, secrets, validation |
| [multi-tenancy.md](multi-tenancy.md) | Isolation customer SaaS |
| [testing.md](testing.md) | Tests pytest, couverture, mocks |
| [commits-and-prs.md](commits-and-prs.md) | Commits et pull requests |
| [documentation.md](documentation.md) | Mise à jour de la documentation |

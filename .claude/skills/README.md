# .claude/skills/ — Skills custom pour ce projet

## Qu'est-ce qu'un skill ?

Un skill est une procédure réutilisable que Claude suit pour automatiser
une tâche récurrente et multi-étapes. Là où les rules (`.claude/rules/`)
définissent *comment* coder, les skills définissent *quoi faire* pour
accomplir une tâche métier complète.

**Différences avec les rules :**

| rules/ | skills/ |
|--------|---------|
| Conventions de style | Procédures d'action |
| Toujours actives | Activées sur demande |
| "Comment écrire du code" | "Comment accomplir cette tâche" |
| Passives | Interactives (Claude pose des questions) |

## Structure d'un skill

```
.claude/skills/<nom-skill>/
├── SKILL.md              ← description + procédure (obligatoire)
├── templates/            ← fichiers à générer (optionnel)
│   └── *.tmpl            ← variables entre {{doubles accolades}}
├── scripts/              ← scripts à exécuter (optionnel)
│   └── *.sh / *.py
└── examples/             ← exemples de sorties attendues (optionnel)
```

## Format de SKILL.md

```markdown
---
name: nom-du-skill
description: |
  Description courte du skill.
  Mots-clés déclencheurs : "phrase 1", "phrase 2".
triggers:
  - "phrase déclencheuse 1"
  - "phrase déclencheuse 2"
parameters:
  - name: param1
    description: Description du paramètre
    required: true
---

## Objectif
...

## Étapes
...
```

## Comment Claude détecte qu'il doit utiliser un skill

Claude lit les `triggers` du frontmatter et la section `description`.
Si la demande de l'utilisateur contient un mot-clé listé, Claude charge
le skill correspondant et suit sa procédure.

**En pratique :** si tu dis "ajoute une zone pour c-jean", Claude charge
`add-zone/SKILL.md` et te demande les paramètres manquants avant d'agir.

## Ajouter un nouveau skill

1. Créer le dossier `.claude/skills/<nom-skill>/`
2. Écrire `SKILL.md` avec frontmatter + procédure
3. Ajouter les templates/scripts si besoin
4. Mettre à jour l'index ci-dessous

## Index des skills

| Skill | Description | Déclencheurs |
|-------|-------------|--------------|
| [add-zone](add-zone/SKILL.md) | Ajouter une zone de culture | "ajoute une zone", "nouvelle zone" |
| [onboard-customer](onboard-customer/SKILL.md) | Onboarder un nouveau client | "nouveau client", "onboard" |
| [security-audit](security-audit/SKILL.md) | Audit sécurité du projet | "audit sécurité", "scan sécurité" |

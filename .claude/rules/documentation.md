# Rule : Documentation

## Principe

Le code change, la doc doit changer en même temps — pas dans un commit suivant.
Un PR sans mise à jour de doc n'est complet que si la feature n'impacte
aucun comportement observable (refactoring interne, tests, style).

## Quand mettre à jour quoi

| Changement | Doc à mettre à jour |
|------------|---------------------|
| Nouveau topic MQTT ou modification | `docs/mqtt-topics.md` |
| Nouveau service Docker ou nouveau profil | `CLAUDE.md` + `docs/dev-quickstart.md` |
| Nouveau port exposé | `CLAUDE.md` |
| Décision d'architecture importante | Nouvel ADR dans `docs/decisions/` |
| Nouvelle commande de setup ou démarrage | `docs/dev-quickstart.md` |
| Nouvelle convention ou règle de code | Fichier correspondant dans `.claude/rules/` |
| Schéma d'architecture modifié | `docs/architecture-cible.md` + diagramme `.mmd` |

## ADR (Architectural Decision Records)

Créer un nouvel ADR dans `docs/decisions/` pour :
- Tout choix de technologie (nouvelle lib, nouveau service)
- Toute décision structurelle qui impacte plusieurs modules
- Tout changement de convention (MQTT, naming, etc.)
- Tout choix non évident qui pourrait être remis en question plus tard

Ne pas créer d'ADR pour : les refactorings internes, les corrections de bugs,
les mises à jour de dépendances mineures.

Copier `docs/decisions/_template.md`, incrémenter le numéro, mettre à jour
l'index dans `docs/decisions/README.md`.

## Commentaires dans le code

Écrire un commentaire uniquement quand le **pourquoi** n'est pas évident
à la lecture du code.

```python
# ✓ Commentaire utile — contrainte non évidente
# QoS 1 requis : le broker bufferise les messages en cas de déconnexion Edge.
# QoS 0 ferait perdre les données pendant les coupures internet.
client.subscribe("serres/#", qos=1)

# ✗ Commentaire inutile — le code parle de lui-même
# Sépare le topic par "/"
parts = topic.split("/")
```

Ne pas documenter ce que font les variables ou fonctions bien nommées.
Ne pas laisser de commentaires "TODO" sans issue GitHub associée.

## README

Mettre à jour `README.md` si :
- L'état d'avancement change (cocher une étape dans la Roadmap)
- Une nouvelle section Documentation est disponible
- Le Quick start change

Mettre à jour `docs/dev-quickstart.md` si :
- Une commande Docker Compose change
- Un nouveau profil est ajouté
- Les credentials de dev changent

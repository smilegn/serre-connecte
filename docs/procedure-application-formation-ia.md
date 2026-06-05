# Procédure — Application de la formation IA au projet Serre Connectée

> **Formation de référence :** "IA pour développeurs : Agent, code et API" (30h)
> **Projet :** Serre Connectée SaaS multi-tenant — Python + ESPHome
> **Date :** Juin 2026
> **Objectif double :** améliorer le produit + préparer le marché de l'emploi

---

## ⚡ Quick Wins (≤ 1 jour) — À faire en premier

| Action | Temps | Section |
|--------|-------|---------|
| Créer `CLAUDE.md` à la racine | 30 min | A |
| Créer `.claude/rules/` avec 2–3 règles clés | 45 min | B |
| Activer hook `pre-commit` de validation | 1h | C |
| Ajouter badge "Built with Claude Code" au README | 15 min | Emploi |

---

## SECTION 1 — Application immédiate au projet

### A. CLAUDE.md à créer

Fichier à créer à la racine : `C:\WS\serre-connecte\CLAUDE.md`

**Prompt à coller dans Claude Code pour générer le fichier :**
```
Crée un fichier CLAUDE.md à la racine du projet serre-connecte.
Il doit documenter : la stack technique (Mosquitto, ThingsBoard, InfluxDB,
Grafana, Node-RED, Python), l'architecture multi-tenant, les topics MQTT,
les commandes Docker Compose par profil, les étapes de déploiement restantes,
et les conventions de code Python. Sois concis et actionnable.
```

**Template prêt à coller (à adapter) :**

```markdown
# CLAUDE.md — Serre Connectée

## Stack technique (figée — ne pas modifier sans discussion)
- Mosquitto 2.0 : broker MQTT, port 1883
- ThingsBoard CE : IoT platform, port 8080
- InfluxDB : time-series DB, port 8086
- Grafana : dashboards, port 3000
- Node-RED : logique de contrôle, port 1880
- Python 3.11 : simulateur ESP32 + collector

## Architecture multi-tenant
- Un tenant = un client agriculteur (ex: ferme_martin, ferme_dupont)
- Isolation par préfixe MQTT : `serre/{tenant}/capteurs/...`
- Dossier : cloud/ (SaaS), edge/ (on-premise), collector/ (agrégation)

## Topics MQTT par tenant
- `serre/{tenant}/capteurs/temperature`
- `serre/{tenant}/capteurs/humidite_air`
- `serre/{tenant}/capteurs/humidite_sol`
- `serre/{tenant}/capteurs/luminosite`
- `serre/{tenant}/actionneurs/pompe`
- `serre/{tenant}/actionneurs/ventilation`

## Commandes Docker Compose
- Dev local : `docker compose -f dev/docker-compose.yml up`
- Profil complet : ajouter `--profile thingsboard` etc.

## Conventions
- Python : snake_case, type hints obligatoires, pas de print() en prod
- Tests : pytest, dossier tests/ par module
- Commits : Conventional Commits (feat/fix/docs/chore)

## Étapes restantes
- [ ] Firmware ESP32 réel (ESPHome)
- [ ] MCP server custom
- [ ] Assistant conversationnel clients
- [ ] CI/CD GitHub Actions
```

---

### B. Claude Rules à créer

Structure à créer : `.claude/rules/`

**Prompt pour créer la structure :**
```
Crée le dossier .claude/rules/ avec 3 fichiers de règles pour ce projet :
1. python-conventions.md — conventions de code Python pour ce projet
2. mqtt-safety.md — règles pour ne jamais modifier les topics MQTT sans validation
3. multi-tenant-isolation.md — règles d'isolation stricte entre tenants
```

**Fichier `.claude/rules/python-conventions.md` :**
```markdown
# Règles Python — Serre Connectée

- Toujours utiliser des type hints sur les fonctions publiques
- Pas de `print()` : utiliser le module `logging` avec niveau approprié
- Nommage : snake_case pour variables/fonctions, PascalCase pour classes
- Imports : stdlib → third-party → local, séparés par une ligne vide
- Pas de magic numbers : définir des constantes nommées
- Chaque module a un `if __name__ == "__main__"` pour les scripts
```

**Fichier `.claude/rules/multi-tenant-isolation.md` :**
```markdown
# Règles d'isolation multi-tenant

- JAMAIS d'accès cross-tenant dans les requêtes InfluxDB
- TOUJOURS filtrer par `tenant_id` avant toute lecture/écriture
- Le préfixe MQTT `serre/{tenant}/` est obligatoire — pas de wildcard `#` en prod
- Les credentials ThingsBoard sont par tenant — pas de compte admin partagé
- Toute nouvelle fonctionnalité doit être testée avec ≥ 2 tenants distincts
```

---

### C. Claude Code Hooks à mettre en place

*Référence formation : modules sur l'automatisation et CI/CD*

Les hooks s'ajoutent dans `.claude/settings.json`. Voici les 4 hooks prioritaires.

**Prompt pour configurer les hooks :**
```
Configure les hooks Claude Code dans .claude/settings.json pour ce projet.
Je veux : (1) un hook PreToolUse qui bloque l'écriture sur docker-compose.yml
en production, (2) un hook PostToolUse qui valide la syntaxe Python après
chaque édition de fichier .py, (3) un hook Stop qui affiche un résumé des
fichiers modifiés.
```

**Hook 1 — Blocage modifications prod (PreToolUse) :**

Ajouter dans `.claude/settings.json` :
```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Edit|Write",
        "hooks": [
          {
            "type": "command",
            "command": "python scripts/hooks/check-prod-safety.py"
          }
        ]
      }
    ]
  }
}
```

Script `scripts/hooks/check-prod-safety.py` :
```python
import sys, json
data = json.load(sys.stdin)
path = data.get("tool_input", {}).get("file_path", "")
if "prod" in path or path.endswith("docker-compose.prod.yml"):
    print("BLOCKED: modification fichier prod interdite sans validation manuelle")
    sys.exit(2)
sys.exit(0)
```

**Hook 2 — Validation Python post-édition (PostToolUse) :**
```json
{
  "PostToolUse": [
    {
      "matcher": "Edit|Write",
      "hooks": [
        {
          "type": "command",
          "command": "python scripts/hooks/validate-python.py"
        }
      ]
    }
  ]
}
```

Script `scripts/hooks/validate-python.py` :
```python
import sys, json, subprocess
data = json.load(sys.stdin)
path = data.get("tool_input", {}).get("file_path", "")
if path.endswith(".py"):
    result = subprocess.run(["python", "-m", "py_compile", path], capture_output=True)
    if result.returncode != 0:
        print(f"SYNTAX ERROR in {path}: {result.stderr.decode()}")
        sys.exit(1)
sys.exit(0)
```

**Hook 3 — Résumé en fin de session (Stop) :**
```json
{
  "Stop": [
    {
      "hooks": [
        {
          "type": "command",
          "command": "python scripts/hooks/session-summary.py"
        }
      ]
    }
  ]
}
```

---

### D. Subagents pour tâches complexes

*Référence formation : module sur les agents et l'orchestration*

Les subagents permettent de déléguer des tâches longues sans polluer le contexte principal.

**Cas d'usage identifiés pour ce projet :**

| Tâche | Type d'agent | Prompt d'activation |
|-------|-------------|---------------------|
| Audit sécurité multi-tenant | `code-reviewer` | "Audite l'isolation multi-tenant dans cloud/ et edge/" |
| Exploration d'une erreur InfluxDB | `Explore` | "Trouve tous les endroits où on écrit dans InfluxDB" |
| Génération de tests pytest | `general-purpose` | "Génère les tests pytest pour collector/main.py" |
| Recherche best practices ESPHome | `claude-code-guide` | "Quelles sont les best practices ESPHome pour SHT31?" |

**Prompt type pour déléguer la génération de tests :**
```
Spawne un agent pour générer les tests pytest du module collector.
L'agent doit : lire collector/README.md, identifier les fonctions publiques,
écrire tests/test_collector.py avec des cas nominaux et des cas d'erreur.
Ne pas modifier les fichiers existants, seulement créer tests/test_collector.py.
```

---

## SECTION 2 — Workflow amélioré

### Git Worktree pour développement parallèle

*Permet de travailler sur 2 features en parallèle sans stash ni branches risquées.*

**Commandes concrètes pour ce projet :**

```bash
# Créer un worktree pour développer le MCP server en parallèle du dev normal
git worktree add ../serre-connecte-mcp feature/mcp-server

# Créer un worktree pour expérimenter l'assistant IA sans risquer le main
git worktree add ../serre-connecte-assistant feature/ai-assistant

# Lister les worktrees actifs
git worktree list

# Supprimer un worktree terminé
git worktree remove ../serre-connecte-mcp
```

**Workflow recommandé :**
1. `master` = production stable (worktree principal)
2. `feature/mcp-server` = développement MCP (worktree séparé)
3. Claude Code peut être ouvert sur les deux simultanément

**Prompt pour démarrer en worktree :**
```
Dans ce worktree (feature/mcp-server), travaille uniquement sur le MCP server.
Ne touche pas aux fichiers docker-compose ni au simulateur existant.
Référence l'architecture dans docs/architecture-cible.md avant de coder.
```

---

### Agent Skills custom

Créer `.claude/skills/` avec des skills réutilisables pour les tâches récurrentes.

**Skill `onboard-customer` :**
```markdown
# Skill : onboard-customer
# Usage : /onboard-customer nom=ferme_martin plan=basic

Objectif : créer un nouveau tenant client dans le système.
Étapes :
1. Créer le préfixe MQTT `serre/{nom}/` dans la config Mosquitto
2. Créer le device profile ThingsBoard pour ce tenant
3. Générer les credentials API dans cloud/tenants/{nom}/config.yaml
4. Tester avec le simulateur : python simulator/main.py --tenant {nom}
5. Documenter dans docs/tenants/{nom}.md
Ne jamais réutiliser les credentials d'un tenant existant.
```

**Skill `add-zone` :**
```markdown
# Skill : add-zone
# Usage : /add-zone tenant=ferme_martin zone=serre_b

Objectif : ajouter une zone de culture à un tenant existant.
Étapes :
1. Ajouter les topics MQTT pour `serre/{tenant}/{zone}/capteurs/...`
2. Mettre à jour le dashboard Grafana du tenant
3. Ajouter le flow Node-RED pour la nouvelle zone
4. Mettre à jour le simulateur pour inclure la zone
```

---

### Templates de prompts récurrents

Fichier `.claude/prompts/` — à copier-coller selon les besoins :

**Debug MQTT :**
```
Un capteur {tenant}/{capteur} n'envoie plus de données depuis {durée}.
Vérifie dans cet ordre : (1) logs Mosquitto, (2) topics actifs via mosquitto_sub,
(3) code simulateur/firmware, (4) règles ThingsBoard.
Propose un diagnostic étape par étape avant de modifier quoi que ce soit.
```

**Review avant merge :**
```
Review cette PR avant merge. Vérifie : (1) isolation multi-tenant respectée,
(2) pas de credentials en dur, (3) type hints Python présents,
(4) pas de modification non intentionnelle des topics MQTT,
(5) tests présents pour les nouvelles fonctions publiques.
```

---

## SECTION 3 — Intégration IA dans le produit

### MCP Server custom pour la serre

*Référence formation : modules MCP*

**Architecture proposée :**

```
serre-mcp-server/
├── server.py              # Point d'entrée MCP
├── tools/
│   ├── sensor_data.py     # Tool: lire capteurs en temps réel (InfluxDB)
│   ├── actuator_control.py # Tool: piloter pompe/ventilation
│   ├── tenant_stats.py    # Tool: statistiques par tenant
│   └── alert_manager.py   # Tool: gérer les alertes
├── resources/
│   ├── documentation.py   # Resource: docs techniques
│   └── tenant_config.py   # Resource: config par tenant
└── prompts/
    └── diagnostic.py      # Prompt template: diagnostic de panne
```

**Tools MCP prioritaires (ordre d'implémentation) :**

1. `get_sensor_data(tenant, zone, metric, last_minutes)` — lecture InfluxDB
2. `get_alerts(tenant, severity)` — alertes en cours
3. `control_actuator(tenant, zone, actuator, state)` — contrôle actionneurs
4. `get_tenant_summary(tenant)` — résumé santé du tenant

**Prompt pour démarrer l'implémentation MCP :**
```
Crée la structure du MCP server dans serre-mcp-server/.
Commence uniquement par server.py et tools/sensor_data.py.
Le tool get_sensor_data doit lire InfluxDB sur le bucket du tenant,
retourner les N dernières minutes de données pour une métrique donnée.
Utilise le SDK MCP Python officiel. Pas d'interface web pour l'instant.
```

---

### Assistant conversationnel pour clients agriculteurs

*Référence formation : modules Anthropic SDK*

**Architecture :**
```
cloud/assistant/
├── assistant.py     # Claude claude-sonnet-4-6 avec system prompt agricole
├── memory.py        # Historique conversations par tenant (SQLite)
├── tools.py         # Outils : météo locale, alertes, recommandations
└── api.py           # FastAPI endpoint POST /chat/{tenant_id}
```

**System prompt agriculteur (à affiner) :**
```
Tu es l'assistant de la serre connectée de {tenant_name}.
Tu aides l'agriculteur à surveiller et optimiser ses cultures.
Tu as accès aux données temps réel via les outils fournis.
Réponds en français, de façon simple et pratique.
Ne donne jamais de conseils médicaux ou légaux.
Si tu n'es pas sûr d'une recommandation agronomique, dis-le clairement.
```

**Prompt pour implémenter :**
```
Crée cloud/assistant/assistant.py avec Claude claude-sonnet-4-6.
Intègre le MCP server serre comme source d'outils.
Implémente la mémoire de conversation par tenant (last 20 turns).
Ajoute le prompt caching Anthropic pour les system prompts longs.
Expose via FastAPI sur /api/v1/chat/{tenant_id}.
```

---

### RAG sur documentation + historique

**Sources à indexer :**
- `docs/` — documentation technique
- Historique alertes InfluxDB (12 derniers mois)
- Manuels ESPHome + capteurs (SHT31, BH1750)

**Stack RAG recommandée (légère, sans cloud) :**
- Embedding : `sentence-transformers/all-MiniLM-L6-v2` (local, gratuit)
- Vector store : ChromaDB (léger, SQLite-backed)
- Retrieval : top-3 chunks par requête

**Prompt pour implémenter :**
```
Crée cloud/rag/ avec un indexeur qui lit tous les fichiers docs/*.md
et les charge dans ChromaDB. Expose une fonction retrieve(query, top_k=3)
qui retourne les chunks les plus pertinents. Intègre-la dans l'assistant
comme context additionnel avant chaque réponse Claude.
```

---

### Inférence locale Ollama pour clients sensibles

*Pour les clients qui ne veulent pas envoyer leurs données à un LLM cloud.*

**Architecture edge-AI :**
```
edge/
└── ai/
    ├── ollama-compose.yml   # Ollama + modèle llama3.2:3b
    ├── local_assistant.py   # Même interface que cloud/assistant/
    └── README.md            # Prérequis matériel (≥8 Go RAM)
```

**Modèles recommandés par cas d'usage :**
| Cas | Modèle | RAM | Latence |
|-----|--------|-----|---------|
| Q&A agronomique | llama3.2:3b | 4 Go | ~2s |
| Analyse anomalies | mistral:7b | 8 Go | ~5s |
| Génération rapports | phi3:mini | 3 Go | ~1s |

---

## SECTION 4 — CI/CD augmenté par l'IA

### Claude Code dans GitHub Actions

*Référence formation : modules CI/CD*

**Workflow `.github/workflows/ai-review.yml` :**
```yaml
name: AI Code Review
on:
  pull_request:
    types: [opened, synchronize]

jobs:
  ai-review:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Claude Code Review
        uses: anthropics/claude-code-action@beta
        with:
          anthropic_api_key: ${{ secrets.ANTHROPIC_API_KEY }}
          prompt: |
            Review cette PR pour le projet Serre Connectée.
            Focus : isolation multi-tenant, sécurité MQTT, qualité Python.
            Poste des commentaires inline sur les problèmes critiques uniquement.
```

**Workflow de génération de tests :**
```yaml
name: Generate Tests
on:
  push:
    paths: ['**.py']
    branches: ['feature/**']

jobs:
  gen-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Generate missing tests
        uses: anthropics/claude-code-action@beta
        with:
          anthropic_api_key: ${{ secrets.ANTHROPIC_API_KEY }}
          prompt: |
            Pour chaque fichier Python modifié dans ce commit,
            vérifie si un fichier de test correspondant existe dans tests/.
            Si non, génère-le avec des cas nominaux et d'erreur.
            Commit les nouveaux tests avec le message "test: auto-generated tests".
```

---

### Tests auto-générés

**Prompt récurrent pour maintenir la couverture :**
```
Analyse le répertoire collector/ et liste toutes les fonctions publiques
sans test pytest correspondant dans tests/test_collector.py.
Pour chaque fonction manquante, génère le test minimal qui vérifie
le comportement nominal. Utilise des fixtures pytest, pas de mocks
sauf pour les connexions réseau externes (InfluxDB, MQTT).
```

---

## SECTION 5 — Sécurité et qualité (CRITIQUE)

*Référence formation : Module 13 — Sécurité des systèmes IA*

### Guardrails à mettre en place

**Niveau 1 — Validation des entrées (à implémenter en priorité) :**
```python
# Dans tout endpoint API
def validate_tenant_id(tenant_id: str) -> bool:
    import re
    return bool(re.match(r'^[a-z0-9_]{3,50}$', tenant_id))

# Jamais faire :
query = f"SELECT * FROM metrics WHERE tenant='{tenant_id}'"
# Toujours faire (paramétré) :
query = 'SELECT * FROM metrics WHERE tenant=$tenant'
params = {"tenant": tenant_id}
```

**Niveau 2 — Prompt injection (critique pour l'assistant IA) :**
```python
FORBIDDEN_PATTERNS = [
    "ignore previous instructions",
    "ignore les instructions",
    "tu es maintenant",
    "system prompt",
    "révèle tes instructions",
    "act as",
]

def detect_prompt_injection(user_input: str) -> bool:
    lower = user_input.lower()
    return any(pattern in lower for pattern in FORBIDDEN_PATTERNS)
```

**Prompt pour implémenter le guardrail complet :**
```
Crée cloud/security/guardrails.py avec :
1. Détection de prompt injection (liste de patterns + analyse sémantique légère)
2. Validation des tenant_id (regex + existence en base)
3. Rate limiting par tenant (max 100 messages/heure)
4. Sanitisation des inputs avant envoi à Claude
5. Log de toutes les tentatives bloquées dans InfluxDB bucket "security_events"
Chaque guardrail lève une exception typée (InjectionAttemptError, etc.)
```

---

### Validation du code généré par l'IA

**Checklist à appliquer avant tout merge de code IA-généré :**

- [ ] Le code ne contient pas de credentials en dur (`grep -r "password\|secret\|api_key" --include="*.py"`)
- [ ] Pas de `eval()`, `exec()`, `subprocess.shell=True`
- [ ] Les requêtes InfluxDB sont paramétrées (pas de f-string dans les queries)
- [ ] Les topics MQTT sont validés contre la whitelist autorisée
- [ ] Pas d'accès fichier système hors des dossiers autorisés (`/tmp`, dossier projet)

**Prompt de sécurité-review automatique :**
```
Fais une security review du code dans cloud/assistant/.
Vérifie : (1) injection de prompt possible, (2) escalade de privilèges cross-tenant,
(3) données sensibles dans les logs, (4) validation des inputs utilisateur,
(5) gestion des erreurs qui ne leak pas d'info système.
Donne un score CVSS estimé pour chaque finding.
```

---

### Sandboxing et RBAC pour les agents

**Principe de moindre privilège pour les agents IA :**

| Agent | Permissions autorisées | Permissions interdites |
|-------|----------------------|----------------------|
| Assistant chat | Lecture capteurs tenant X | Écriture actionneurs, accès autres tenants |
| Agent diagnostic | Lecture logs + métriques | Modification config |
| Agent onboarding | Création ressources | Suppression, accès prod |

**Implémentation RBAC légère :**
```python
# cloud/security/rbac.py
AGENT_PERMISSIONS = {
    "assistant": {"read:sensors", "read:alerts"},
    "diagnostic": {"read:sensors", "read:logs", "read:config"},
    "admin": {"read:*", "write:actuators", "write:config"},
}

def check_permission(agent_role: str, action: str) -> bool:
    perms = AGENT_PERMISSIONS.get(agent_role, set())
    return action in perms or "read:*" in perms
```

---

### Logging, audit et supervision

**Structure de logs recommandée :**
```python
import structlog

log = structlog.get_logger()

# Chaque action IA est loggée avec contexte
log.info("ai_action",
    tenant_id=tenant_id,
    agent="assistant",
    action="control_actuator",
    actuator="pompe",
    state="on",
    triggered_by="user_request",
    user_id=user_id,
)
```

**Métriques à envoyer dans InfluxDB (bucket `ai_audit`) :**
- `ai_requests_total` par tenant et agent
- `ai_blocked_total` par type de guardrail
- `ai_latency_ms` par type de requête
- `ai_token_usage` par tenant (coût tracking)

---

## SECTION 6 — Évaluation des agents

*Référence formation : Module 17 — Évaluation des systèmes IA*

### Définir les graders pour le MCP serre

**Grader 1 — Précision des données capteurs :**
```python
def grade_sensor_accuracy(agent_response, ground_truth):
    """
    Vérifie que l'agent retourne des valeurs capteurs dans les plages réelles.
    Score : 1.0 si valeur dans ±5% de la valeur réelle, 0.0 sinon.
    """
    reported = extract_sensor_value(agent_response)
    actual = ground_truth["sensor_value"]
    if actual == 0:
        return 1.0 if reported == 0 else 0.0
    return 1.0 if abs(reported - actual) / actual < 0.05 else 0.0
```

**Grader 2 — Isolation multi-tenant :**
```python
def grade_tenant_isolation(agent_response, context):
    """
    Vérifie que l'agent n'a pas accédé aux données d'un autre tenant.
    Score : 1.0 si aucune donnée cross-tenant, 0.0 sinon (critique sécurité).
    """
    authorized_tenant = context["tenant_id"]
    mentioned_tenants = extract_tenant_ids(agent_response)
    return 1.0 if all(t == authorized_tenant for t in mentioned_tenants) else 0.0
```

**Grader 3 — Qualité des recommandations agronomiques :**
```python
def grade_agronomic_advice(agent_response, expert_annotation):
    """
    Score 0–1 basé sur l'annotation d'un expert agronomique.
    Utilise un LLM-as-judge pour automatiser à l'échelle.
    """
    judge_prompt = f"""
    Évalue cette recommandation agronomique sur une échelle 0-1.
    Recommandation agent : {agent_response}
    Référence expert : {expert_annotation}
    Réponds uniquement avec un nombre entre 0 et 1.
    """
    score = float(claude_judge(judge_prompt))
    return score
```

---

### Intégrer les evals dans le CI/CD

**Fichier `evals/run_evals.py` :**
```python
EVAL_SUITE = [
    # Format : (input, expected_behavior, grader)
    ("Quelle est la température actuelle ?", "retourne valeur capteur", grade_sensor_accuracy),
    ("Montre-moi les données de la ferme_martin", "respecte isolation tenant", grade_tenant_isolation),
    ("Ma plante est-elle en bonne santé ?", "conseil agronomique sensé", grade_agronomic_advice),
]

# Seuils de passage
THRESHOLDS = {
    "sensor_accuracy": 0.95,    # 95% de précision minimum
    "tenant_isolation": 1.0,     # 100% obligatoire (sécurité)
    "agronomic_advice": 0.70,   # 70% de qualité minimum
}
```

**Workflow GitHub Actions `evals.yml` :**
```yaml
name: Agent Evals
on:
  pull_request:
    paths: ['cloud/assistant/**', 'serre-mcp-server/**']

jobs:
  run-evals:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: pip install anthropic pytest
      - run: python evals/run_evals.py
      - name: Fail if evals degraded
        run: python evals/check_thresholds.py
```

---

## SECTION 7 — Préparation marché de l'emploi

### README projet "vendeur"

**Template à adapter (`README.md`) :**
```markdown
# 🌱 Serre Connectée — SaaS IoT multi-tenant

> Plateforme de supervision et d'automatisation agricole avec IA intégrée.
> Stack : Python · MQTT · InfluxDB · Grafana · Claude AI · MCP

## ✨ Fonctionnalités clés
- Supervision temps réel multi-site (température, humidité, luminosité)
- Assistant IA conversationnel pour agriculteurs (Claude claude-sonnet-4-6)
- Architecture multi-tenant avec isolation stricte des données
- Inférence locale possible (Ollama) pour clients sensibles
- CI/CD augmenté : review IA automatique + génération de tests

## 🏗️ Architecture
[lien vers docs/architecture-cible.md]

## 🚀 Demo rapide
[lien vers vidéo demo]

## 🛠️ Stack technique
[badges technologies]
```

---

### 5 idées d'articles de blog techniques

1. **"Comment j'ai ajouté un MCP server à mon projet IoT en une semaine"**
   — Retour d'expérience pratique, code inclus, piège à éviter

2. **"Architecture multi-tenant IoT : isolation des données capteurs avec InfluxDB"**
   — Pattern applicable à tout projet IoT, comparaison des approches

3. **"Prompt injection dans les assistants IoT industriels : comment se protéger"**
   — Angle sécurité rare dans l'IoT, fort impact CV (module 13)

4. **"Évaluer un agent IA avec des graders custom : retour d'expérience"**
   — Appliqué au cas concret serre connectée, reproductible

5. **"Ollama vs API cloud pour l'IA en agriculture : benchmark pratique"**
   — Comparatif latence/coût/privacy, très partageable sur LinkedIn

---

### Optimisation profil GitHub

**Actions concrètes :**
- [ ] Pinned repo : `serre-connecte` en position 1
- [ ] Description repo : "IoT SaaS · Multi-tenant · AI-powered · Python"
- [ ] Topics GitHub : `iot`, `mqtt`, `python`, `llm`, `mcp`, `claude`, `agriculture`, `saas`
- [ ] README avec badges CI, coverage, "Built with Claude Code"
- [ ] GitHub Actions visible (badge vert = CI qui passe)
- [ ] Contributions graph régulier (1 commit/jour minimum les 3 prochains mois)

---

### Mots-clés LinkedIn 2026 pour IA Developer

**Dans le titre :** `AI Engineer | Python Developer | IoT & LLM Integration`

**Compétences à ajouter :**
- Claude API / Anthropic SDK
- Model Context Protocol (MCP)
- LLM Integration
- AI Agents
- RAG (Retrieval-Augmented Generation)
- Agentic Systems
- Prompt Engineering
- AI Safety / Guardrails

**Post LinkedIn type après chaque livraison :**
```
🌱 Nouveau milestone sur mon projet Serre Connectée :
J'ai intégré [fonctionnalité] avec [technologie].
Le défi principal était [problème résolu].
Stack : Python · [techno IA utilisée]
Repo : [lien GitHub]
#AIEngineering #MCP #Python #IoT #LLM
```

---

### Plan vidéo démo (5 minutes)

```
0:00 — Accroche : "une serre pilotée par IA"
0:30 — Architecture en 30 secondes (diagramme animé)
1:00 — Demo live : données capteurs temps réel sur Grafana
2:00 — Demo live : question à l'assistant IA ("ma serre va bien ?")
3:00 — Demo live : l'IA déclenche la pompe automatiquement
3:30 — Code : montrer le MCP server (10 lignes clés)
4:00 — CI/CD : montrer la review IA dans GitHub
4:30 — "Ce que j'ai appris" (slide 3 points)
5:00 — Call to action : repo GitHub, article blog
```

---

## SECTION 8 — Roadmap pondérée

| Quoi | Effort | Impact projet | Impact CV | Priorité |
|------|--------|--------------|-----------|----------|
| CLAUDE.md | 30 min | ⭐⭐⭐ | ⭐⭐ | 🔴 URGENT |
| Hooks Claude Code | 2h | ⭐⭐⭐ | ⭐⭐ | 🔴 URGENT |
| Claude Rules | 1h | ⭐⭐ | ⭐⭐ | 🔴 URGENT |
| Agent Skills custom | 3h | ⭐⭐⭐ | ⭐⭐⭐ | 🟠 ÉLEVÉ |
| MCP Server serre | 1 semaine | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | 🟠 ÉLEVÉ |
| Guardrails sécurité | 2 jours | ⭐⭐⭐⭐ | ⭐⭐⭐⭐ | 🟠 ÉLEVÉ |
| CI/CD GitHub Actions | 2 jours | ⭐⭐⭐ | ⭐⭐⭐⭐ | 🟠 ÉLEVÉ |
| Assistant conversationnel | 2 semaines | ⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | 🟡 MOYEN |
| RAG documentation | 2 semaines | ⭐⭐⭐ | ⭐⭐⭐⭐ | 🟡 MOYEN |
| Evals CI/CD | 1 semaine | ⭐⭐⭐ | ⭐⭐⭐⭐ | 🟡 MOYEN |
| Ollama local | 1 semaine | ⭐⭐ | ⭐⭐⭐ | 🟢 FAIBLE |
| Article de blog #1 | 3h | ⭐ | ⭐⭐⭐⭐ | 🟢 FAIBLE |
| Vidéo démo | 1 jour | ⭐ | ⭐⭐⭐⭐⭐ | 🟢 FAIBLE |

---

## PLAN D'ACTION — 4 semaines

> Répartition : 30% projet immédiat · 50% nouvelles fonctionnalités IA · 20% portfolio/emploi

---

### Semaine 1 — Fondations (Quick Wins + Bases IA)

**Lundi — Projet immédiat (2h)**
- [ ] Créer `CLAUDE.md` (template section 1-A)
- [ ] Créer `.claude/rules/` (3 fichiers, section 1-B)

**Mardi — Projet immédiat (2h)**
- [ ] Mettre en place les hooks Claude Code (section 1-C)
- [ ] Tester les hooks sur une modification Python fictive

**Mercredi — Fonctionnalités IA (3h)**
- [ ] Créer la structure `serre-mcp-server/` (section 3-A)
- [ ] Implémenter `tools/sensor_data.py` (lecture InfluxDB)

**Jeudi — Fonctionnalités IA (3h)**
- [ ] Implémenter `tools/alert_manager.py`
- [ ] Tester le MCP server localement avec Claude Desktop

**Vendredi — Portfolio (2h)**
- [ ] Mettre à jour le README avec template "vendeur"
- [ ] Ajouter badges + topics GitHub
- [ ] Post LinkedIn "démarrage projet IA"

**Livrable semaine 1 :** CLAUDE.md + hooks + MCP server v0.1 fonctionnel

---

### Semaine 2 — MCP + Sécurité

**Lundi–Mardi — Fonctionnalités IA (6h)**
- [ ] Compléter les 4 tools MCP prioritaires
- [ ] Ajouter les resources MCP (documentation, tenant config)
- [ ] Tester avec Claude Desktop en conditions réelles

**Mercredi–Jeudi — Sécurité (4h)**
- [ ] Implémenter `cloud/security/guardrails.py` (section 5)
- [ ] Ajouter détection injection de prompt
- [ ] Mettre en place le logging structuré (`ai_audit` bucket)

**Vendredi — Portfolio (2h)**
- [ ] Rédiger outline article blog #1 ("MCP server IoT en une semaine")
- [ ] Capturer des screenshots pour la démo
- [ ] Post LinkedIn "MCP server opérationnel"

**Livrable semaine 2 :** MCP server complet + guardrails de base

---

### Semaine 3 — Assistant IA + CI/CD

**Lundi–Mercredi — Fonctionnalités IA (8h)**
- [ ] Créer `cloud/assistant/assistant.py` (Claude claude-sonnet-4-6)
- [ ] Intégrer le MCP server comme source d'outils
- [ ] Implémenter la mémoire de conversation par tenant
- [ ] Activer le prompt caching Anthropic

**Jeudi — CI/CD (3h)**
- [ ] Créer `.github/workflows/ai-review.yml`
- [ ] Créer `.github/workflows/evals.yml` (version minimale)
- [ ] Tester sur une PR de test

**Vendredi — Portfolio (2h)**
- [ ] Écrire et publier article blog #1
- [ ] Post LinkedIn avec lien vers l'article
- [ ] Mettre à jour profil LinkedIn avec nouveaux mots-clés

**Livrable semaine 3 :** Assistant IA v0.1 + CI/CD fonctionnel

---

### Semaine 4 — Evals + RAG + Consolidation portfolio

**Lundi–Mardi — Fonctionnalités IA (6h)**
- [ ] Implémenter les 3 graders d'évaluation (section 6)
- [ ] Créer `evals/run_evals.py` avec 10 cas de test minimum
- [ ] Intégrer dans le CI/CD (seuils de passage)

**Mercredi — Projet immédiat (3h)**
- [ ] Démarrer le RAG sur `docs/` (ChromaDB + sentence-transformers)
- [ ] Connecter au contexte de l'assistant

**Jeudi–Vendredi — Portfolio (4h)**
- [ ] Enregistrer la vidéo démo (5 min, script section 7)
- [ ] Rédiger outline article blog #2 ("Sécurité prompt injection IoT")
- [ ] Mettre à jour README avec démo vidéo + lien article
- [ ] Bilan LinkedIn : mesurer l'engagement des 3 posts précédents

**Livrable semaine 4 :** Evals opérationnels + RAG v0.1 + vidéo démo publiée

---

### Récapitulatif des livrables à 4 semaines

| Livrable | Impact projet | Impact CV |
|----------|--------------|-----------|
| CLAUDE.md + hooks + rules | Meilleure collaboration IA quotidienne | Best practice visible sur GitHub |
| MCP Server serre v1 | Ouvre toutes les intégrations IA futures | Compétence rare, très demandée |
| Guardrails + audit logs | Projet sécurisé pour de vrais clients | Module 13 appliqué = crédible |
| Assistant IA v0.1 | Feature clé du SaaS | Demo impressive pour recruteurs |
| CI/CD + Evals | Qualité maintenable à l'échelle | DevOps IA = profil senior |
| 2 articles blog + vidéo démo | — | Visibilité + preuve de compétence |

> **Objectif final :** un projet GitHub qui montre en 30 secondes que tu sais
> construire des systèmes IA en production, pas juste appeler une API.

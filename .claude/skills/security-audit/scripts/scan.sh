#!/usr/bin/env bash
# scan.sh — Scan de sécurité automatique du projet Serre Connectée
# Usage : bash .claude/skills/security-audit/scripts/scan.sh
# Référence : .claude/rules/security.md

set -euo pipefail

ROOT="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
cd "$ROOT"

RED='\033[0;31m'
YELLOW='\033[0;33m'
GREEN='\033[0;32m'
BLUE='\033[0;34m'
NC='\033[0m'

CRITICAL=0
HIGH=0
MEDIUM=0
OK=0

pass()     { echo -e "  ${GREEN}[OK]${NC}      $1"; OK=$((OK+1)); }
critical() { echo -e "  ${RED}[CRITIQUE]${NC} $1"; CRITICAL=$((CRITICAL+1)); }
high()     { echo -e "  ${YELLOW}[ÉLEVÉ]${NC}    $1"; HIGH=$((HIGH+1)); }
medium()   { echo -e "  ${BLUE}[MOYEN]${NC}    $1"; MEDIUM=$((MEDIUM+1)); }

echo "════════════════════════════════════════════"
echo " Scan de sécurité — Serre Connectée"
echo " $(date '+%Y-%m-%d %H:%M:%S')"
echo "════════════════════════════════════════════"
echo ""

# ── C1 : Patterns de secrets dans les fichiers versionnés ──────────────────
echo -e "${BLUE}[C1]${NC} Recherche de secrets dans les fichiers versionnés..."
SECRETS=$(git grep -l -i -E \
  "(password|token|secret|api_key|apikey|passwd)\s*[:=]\s*['\"][^'\"\$\{]" \
  -- "*.py" "*.yaml" "*.yml" "*.env" "*.json" "*.conf" 2>/dev/null \
  | grep -v "\.example$" \
  | grep -v "test" || true)
if [ -n "$SECRETS" ]; then
  critical "Patterns de secrets détectés dans : $SECRETS"
else
  pass "Aucun pattern de secret évident dans les fichiers versionnés"
fi

# ── C2 : devices.yaml commité ──────────────────────────────────────────────
echo -e "${BLUE}[C2]${NC} Vérification bridge/config/devices.yaml..."
if git ls-files --error-unmatch bridge/config/devices.yaml &>/dev/null; then
  critical "bridge/config/devices.yaml est VERSIONNÉ (contient des tokens ThingsBoard)"
else
  pass "bridge/config/devices.yaml non versionné"
fi

# ── C3 : firmware/secrets.yaml commité ────────────────────────────────────
echo -e "${BLUE}[C3]${NC} Vérification firmware/secrets.yaml..."
if git ls-files --error-unmatch firmware/secrets.yaml &>/dev/null; then
  critical "firmware/secrets.yaml est VERSIONNÉ (contient WiFi + MQTT credentials)"
else
  pass "firmware/secrets.yaml non versionné"
fi

# ── C4 : fichiers .env committés ──────────────────────────────────────────
echo -e "${BLUE}[C4]${NC} Recherche de fichiers .env versionnés..."
ENV_FILES=$(git ls-files | grep -E "^\.env$|/\.env$" || true)
if [ -n "$ENV_FILES" ]; then
  critical "Fichiers .env versionnés : $ENV_FILES"
else
  pass "Aucun fichier .env versionné"
fi

# ── C5 : eval()/exec() dans le code Python ────────────────────────────────
echo -e "${BLUE}[C5]${NC} Recherche de eval()/exec() dans les services Python..."
EVAL_FOUND=$(grep -rn --include="*.py" -E "^[^#]*\beval\(|^[^#]*\bexec\(" \
  bridge/ collector/ simulator/ 2>/dev/null || true)
if [ -n "$EVAL_FOUND" ]; then
  critical "eval()/exec() trouvé :\n$EVAL_FOUND"
else
  pass "Aucun eval()/exec() dans les services Python"
fi

# ── C6 : subprocess shell=True ────────────────────────────────────────────
echo -e "${BLUE}[C6]${NC} Recherche de subprocess shell=True..."
SHELL_TRUE=$(grep -rn --include="*.py" "shell=True" . 2>/dev/null || true)
if [ -n "$SHELL_TRUE" ]; then
  high "subprocess shell=True trouvé (vérifier si données externes) :\n$SHELL_TRUE"
else
  pass "Aucun subprocess shell=True"
fi

# ── E1 : Token InfluxDB dev non changé ────────────────────────────────────
echo -e "${BLUE}[E1]${NC} Vérification du token InfluxDB par défaut..."
DEV_TOKEN=$(grep -rn "my-super-secret-admin-token" \
  --include="*.yml" --include="*.yaml" . 2>/dev/null || true)
if [ -n "$DEV_TOKEN" ]; then
  high "Token InfluxDB dev détecté (OK en dev, INTERDIT en prod) :\n$DEV_TOKEN"
else
  pass "Token InfluxDB dev non trouvé (changé ou absent)"
fi

# ── E5 : Secrets dans les logs ────────────────────────────────────────────
echo -e "${BLUE}[E5]${NC} Recherche de secrets dans les appels logging..."
LOG_SECRETS=$(grep -rn --include="*.py" -iE \
  "log\.(debug|info|warning|error|critical).*\b(token|password|secret|passwd)" \
  bridge/ collector/ simulator/ 2>/dev/null || true)
if [ -n "$LOG_SECRETS" ]; then
  high "Possible secret loggé :\n$LOG_SECRETS"
else
  pass "Aucun secret évident dans les appels logging"
fi

# ── M1 : Présence des fichiers .example ───────────────────────────────────
echo -e "${BLUE}[M1]${NC} Vérification des fichiers .example..."
for f in \
  "bridge/config/devices.yaml.example" \
  "firmware/secrets.yaml.example" \
  "simulator/.env.example" \
  "edge/.env.example" \
  "cloud/.env.example"; do
  if [ -f "$f" ]; then
    pass "$f présent"
  else
    medium "$f manquant — créer un template pour les nouveaux contributeurs"
  fi
done

# ── M2 : .gitignore couvre les fichiers sensibles ─────────────────────────
echo -e "${BLUE}[M2]${NC} Vérification du .gitignore..."
REQUIRED_PATTERNS=("*.env" "devices.yaml" "secrets.yaml" "*.key" "*.pem")
for pattern in "${REQUIRED_PATTERNS[@]}"; do
  if grep -q "$pattern" .gitignore 2>/dev/null; then
    pass ".gitignore couvre : $pattern"
  else
    medium ".gitignore ne couvre pas : $pattern"
  fi
done

# ── M3 : Hardcoded IPs ou domaines de production ──────────────────────────
echo -e "${BLUE}[M3]${NC} Recherche d'IPs ou domaines hardcodés..."
HARDCODED=$(grep -rn --include="*.py" --include="*.yaml" --include="*.yml" \
  -E "([0-9]{1,3}\.){3}[0-9]{1,3}" \
  bridge/ collector/ simulator/ firmware/ 2>/dev/null \
  | grep -v "127\.0\.0\.1\|0\.0\.0\.0\|192\.168\." \
  | grep -v "#\|example\|test" || true)
if [ -n "$HARDCODED" ]; then
  medium "IPs potentiellement hardcodées (vérifier manuellement) :\n$HARDCODED"
else
  pass "Aucune IP de production hardcodée détectée"
fi

# ── Résumé ─────────────────────────────────────────────────────────────────
echo ""
echo "════════════════════════════════════════════"
echo " Résumé"
echo "════════════════════════════════════════════"
echo -e "  ${RED}Critique : $CRITICAL${NC}"
echo -e "  ${YELLOW}Élevé    : $HIGH${NC}"
echo -e "  ${BLUE}Moyen    : $MEDIUM${NC}"
echo -e "  ${GREEN}OK       : $OK${NC}"
echo ""

if [ "$CRITICAL" -gt 0 ]; then
  echo -e "${RED}⚠ Points critiques détectés — corriger avant tout commit/déploiement.${NC}"
  exit 1
elif [ "$HIGH" -gt 0 ]; then
  echo -e "${YELLOW}⚠ Points élevés détectés — corriger avant mise en production.${NC}"
  exit 0
else
  echo -e "${GREEN}✓ Aucun point critique ou élevé. Continuer avec les vérifications manuelles.${NC}"
  exit 0
fi

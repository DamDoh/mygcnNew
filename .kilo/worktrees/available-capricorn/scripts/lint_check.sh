#!/usr/bin/env bash
# GCN syntax check — fails fast on:
#   • Python syntax errors (IndentationError, SyntaxError) in /app/backend
#   • JS/JSX parse errors (unclosed JSX, unterminated strings) in /app/frontend/src
#
# Usage:
#   bash /app/scripts/lint_check.sh           # check all relevant files
#   bash /app/scripts/lint_check.sh --staged  # check only files staged for commit
#
# Exit codes:
#   0 = OK
#   1 = syntax errors found

set -u

MODE="all"
if [ "${1:-}" = "--staged" ]; then
    MODE="staged"
fi

cd /app || exit 1

EXIT_CODE=0
RED=$'\e[31m'
GREEN=$'\e[32m'
YELLOW=$'\e[33m'
RESET=$'\e[0m'

# ============== Build file lists ==============
if [ "$MODE" = "staged" ]; then
    PY_FILES=$(git diff --cached --name-only --diff-filter=ACM 2>/dev/null | grep -E '^backend/.+\.py$' || true)
    JS_FILES=$(git diff --cached --name-only --diff-filter=ACM 2>/dev/null | grep -E '^frontend/src/.+\.(js|jsx|ts|tsx)$' || true)
else
    PY_FILES=$(find /app/backend -name '*.py' -not -path '*/__pycache__/*' -not -path '*/node_modules/*' 2>/dev/null)
    JS_FILES=$(find /app/frontend/src -type f \( -name '*.js' -o -name '*.jsx' -o -name '*.ts' -o -name '*.tsx' \) -not -path '*/node_modules/*' 2>/dev/null)
fi

# ============== Python syntax check ==============
PY_COUNT=$(echo "$PY_FILES" | grep -c . || true)
if [ -n "$PY_FILES" ] && [ "$PY_COUNT" -gt 0 ]; then
    echo "→ Checking $PY_COUNT Python file(s)…"
    PY_FAILED=0
    for f in $PY_FILES; do
        # Resolve to absolute path if relative
        case "$f" in
            /*) FILE_ABS="$f" ;;
            *) FILE_ABS="/app/$f" ;;
        esac
        [ -f "$FILE_ABS" ] || continue
        ERR=$(python3 -m py_compile "$FILE_ABS" 2>&1)
        if [ -n "$ERR" ]; then
            echo "${RED}✗ $FILE_ABS${RESET}"
            echo "$ERR" | head -4 | sed 's/^/    /'
            PY_FAILED=$((PY_FAILED + 1))
            EXIT_CODE=1
        fi
    done
    if [ "$PY_FAILED" -eq 0 ]; then
        echo "${GREEN}✓ All Python files OK${RESET}"
    else
        echo "${RED}✗ $PY_FAILED Python file(s) have syntax errors${RESET}"
    fi
else
    echo "→ No Python files to check"
fi

# ============== JS/JSX syntax check via @babel/parser ==============
JS_COUNT=$(echo "$JS_FILES" | grep -c . || true)
if [ -n "$JS_FILES" ] && [ "$JS_COUNT" -gt 0 ]; then
    echo "→ Checking $JS_COUNT JS/JSX file(s) for parse errors…"

    if [ ! -d /app/frontend/node_modules/@babel/parser ]; then
        echo "${YELLOW}⚠ @babel/parser not installed — skipping JS check${RESET}"
    else
        # Build absolute paths
        ABS_FILES=""
        for f in $JS_FILES; do
            case "$f" in
                /*)              ABS="$f" ;;
                frontend/*)      ABS="/app/$f" ;;
                /app/frontend/*) ABS="$f" ;;
                *)               ABS="/app/$f" ;;
            esac
            [ -f "$ABS" ] && ABS_FILES="$ABS_FILES $ABS"
        done

        if [ -n "$ABS_FILES" ]; then
            if ! node /app/scripts/jsx_parse_check.js $ABS_FILES; then
                EXIT_CODE=1
            else
                echo "${GREEN}✓ All JS/JSX files parse cleanly${RESET}"
            fi
        fi
    fi
else
    echo "→ No JS/JSX files to check"
fi

# ============== Result ==============
if [ "$EXIT_CODE" -eq 0 ]; then
    echo ""
    echo "${GREEN}✅ Syntax check passed${RESET}"
else
    echo ""
    echo "${RED}❌ Syntax check FAILED — fix errors above before committing${RESET}"
fi

exit $EXIT_CODE

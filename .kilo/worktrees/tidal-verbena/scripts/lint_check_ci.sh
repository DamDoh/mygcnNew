#!/usr/bin/env bash
# CI variant of lint_check.sh — repo-root agnostic.
# Uses $GCN_REPO_ROOT (set by CI) or falls back to git rev-parse.
#
# Checks:
#   • Python syntax errors in backend/
#   • JS/JSX parse errors in frontend/src/

set -u

REPO_ROOT="${GCN_REPO_ROOT:-$(git rev-parse --show-toplevel 2>/dev/null || pwd)}"
cd "$REPO_ROOT" || exit 1

EXIT_CODE=0
RED=$'\e[31m'
GREEN=$'\e[32m'
YELLOW=$'\e[33m'
RESET=$'\e[0m'

PY_FILES=$(find backend -name '*.py' -not -path '*/__pycache__/*' 2>/dev/null || true)
JS_FILES=$(find frontend/src -type f \( -name '*.js' -o -name '*.jsx' -o -name '*.ts' -o -name '*.tsx' \) 2>/dev/null || true)

# ============== Python ==============
PY_COUNT=$(echo "$PY_FILES" | grep -c . || true)
if [ "$PY_COUNT" -gt 0 ]; then
    echo "→ Checking $PY_COUNT Python file(s)…"
    PY_FAILED=0
    for f in $PY_FILES; do
        ERR=$(python3 -m py_compile "$f" 2>&1 || true)
        if [ -n "$ERR" ]; then
            echo "${RED}✗ $f${RESET}"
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
fi

# ============== JS/JSX ==============
JS_COUNT=$(echo "$JS_FILES" | grep -c . || true)
if [ "$JS_COUNT" -gt 0 ]; then
    echo "→ Checking $JS_COUNT JS/JSX file(s) for parse errors…"

    if [ ! -d frontend/node_modules/@babel/parser ]; then
        echo "${YELLOW}⚠ @babel/parser not installed in frontend/node_modules — skipping JS check${RESET}"
    else
        ABS_FILES=""
        for f in $JS_FILES; do
            ABS_FILES="$ABS_FILES $REPO_ROOT/$f"
        done

        if [ -n "$ABS_FILES" ]; then
            if ! GCN_FRONTEND_DIR="$REPO_ROOT/frontend" node "$REPO_ROOT/scripts/jsx_parse_check_ci.js" $ABS_FILES; then
                EXIT_CODE=1
            else
                echo "${GREEN}✓ All JS/JSX files parse cleanly${RESET}"
            fi
        fi
    fi
fi

if [ "$EXIT_CODE" -eq 0 ]; then
    echo ""
    echo "${GREEN}✅ Syntax check passed${RESET}"
else
    echo ""
    echo "${RED}❌ Syntax check FAILED${RESET}"
fi

exit $EXIT_CODE

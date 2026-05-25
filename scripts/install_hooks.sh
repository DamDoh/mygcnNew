#!/usr/bin/env bash
# Install the GCN pre-commit hook into the local git repository.
#
# Usage: bash /app/scripts/install_hooks.sh
#
# After install, every `git commit` will:
#   • run python syntax check on staged backend/*.py files
#   • run ESLint parse check on staged frontend/src/*.{js,jsx,ts,tsx} files
# and abort the commit if any file has unclosed JSX, IndentationError, or
# unterminated strings.
#
# To bypass once: git commit --no-verify
#
# NOTE: This hook protects manual commits from your machine. Emergent
# platform auto-commits run server-side and may bypass these hooks.

set -e

REPO_ROOT="$(git -C /app rev-parse --show-toplevel 2>/dev/null || echo /app)"
HOOK_DIR="$REPO_ROOT/.git/hooks"

if [ ! -d "$HOOK_DIR" ]; then
    echo "Error: $HOOK_DIR does not exist (is /app a git repo?)" >&2
    exit 1
fi

cp /app/scripts/pre-commit "$HOOK_DIR/pre-commit"
chmod +x "$HOOK_DIR/pre-commit"
chmod +x /app/scripts/lint_check.sh
chmod +x /app/scripts/pre-commit

echo "✅ Pre-commit hook installed at $HOOK_DIR/pre-commit"
echo ""
echo "Test it manually:"
echo "  bash /app/scripts/lint_check.sh           # check entire codebase"
echo "  bash /app/scripts/lint_check.sh --staged  # check only staged files"
echo ""
echo "Bypass (emergency only): git commit --no-verify"

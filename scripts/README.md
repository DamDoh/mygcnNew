# GCN Pre-commit Syntax Check

Lightweight pre-commit hook that prevents commits with:
- **Python** `IndentationError` / `SyntaxError` (any file in `/app/backend`)
- **JS/JSX/TS/TSX** parse errors — unclosed JSX, unterminated strings, duplicate identifiers (any file in `/app/frontend/src`)

## Files

| File | Role |
|------|------|
| `lint_check.sh` | Main script — scans Python with `py_compile`, JS/JSX with `@babel/parser` |
| `jsx_parse_check.js` | Node helper using the same parser webpack uses |
| `pre-commit` | Git hook that calls `lint_check.sh --staged` |
| `install_hooks.sh` | Copies the hook into `.git/hooks/` |
| `lint_check_ci.sh` | Repo-root agnostic variant used by GitHub Actions |
| `jsx_parse_check_ci.js` | CI variant of the JSX parser helper |
| `../.github/workflows/syntax.yml` | GitHub Action that runs the same check on every PR / push |

## Install

```bash
bash /app/scripts/install_hooks.sh
```

## Manual run

```bash
# Check entire codebase
bash /app/scripts/lint_check.sh

# Check only files staged for commit
bash /app/scripts/lint_check.sh --staged
```

## Exit codes

- `0` — all good
- `1` — at least one file has a parse / syntax error (commit will be blocked)

## Bypass (emergency only)

```bash
git commit --no-verify -m "..."
```

## Limitations

- The local hook protects **manual commits from your machine**.
- The GitHub Action (`.github/workflows/syntax.yml`) protects pushes to GitHub, including those triggered by the **Save to Github** feature on Emergent.
- Emergent's in-platform auto-commits remain unguarded — they happen before the GitHub push step. Treat the GitHub Action as the safety net.
- The check is **syntax-only**, not full lint — it won't flag style issues, only blocking parse errors.

## What it caught when first installed

1. `backend/jobs/search_indexer.py` — extra `}` causing a `SyntaxError`
2. `backend/services/search_enhancements.py` — `await` in non-`async def`
3. `frontend/src/components/common/MobileBottomSheet.jsx` — duplicate `haptics` declaration
4. `frontend/src/components/pages/SettingsPage_FIXED.jsx` — orphan broken file from a failed refactor (deleted)

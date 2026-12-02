#!/usr/bin/env bash
set -euo pipefail

project_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
python_bin="$project_root/.venv/bin/python"

if [[ ! -x "$python_bin" ]]; then
  echo "Python environment missing. Run the setup commands in README.md first." >&2
  exit 1
fi

# Codex's bundled Node cannot load Rollup's native add-on on this Mac. Prefer
# the standalone Node runtime used to verify this checkout when it is present.
if [[ -x /tmp/huskynav-node/bin/node ]]; then
  export PATH="/tmp/huskynav-node/bin:$PATH"
fi

if ! command -v node >/dev/null 2>&1; then
  echo "Node.js 22+ is required. See README.md for setup." >&2
  exit 1
fi

pnpm_bin="$(command -v pnpm || true)"
if [[ -z "$pnpm_bin" ]]; then
  bundled_pnpm="$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/bin/fallback/pnpm"
  if [[ -x "$bundled_pnpm" ]]; then
    pnpm_bin="$bundled_pnpm"
  else
    echo "pnpm 11 is required. See README.md for setup." >&2
    exit 1
  fi
fi

if [[ ! -d "$project_root/frontend/node_modules" ]]; then
  echo "Frontend packages missing. Run 'cd frontend && pnpm install --frozen-lockfile'." >&2
  exit 1
fi

(cd "$project_root/backend" && "$python_bin" -m uvicorn app.main:app --host 127.0.0.1 --port 8000) &
backend_pid=$!
trap 'kill "$backend_pid" 2>/dev/null || true' EXIT INT TERM

for _ in {1..40}; do
  if curl -fsS http://127.0.0.1:8000/api/health >/dev/null 2>&1; then
    break
  fi
  if ! kill -0 "$backend_pid" 2>/dev/null; then
    echo "Backend stopped before it became ready; check whether port 8000 is in use." >&2
    exit 1
  fi
  sleep 0.25
done

if ! curl -fsS http://127.0.0.1:8000/api/health >/dev/null 2>&1; then
  echo "Backend did not become ready on port 8000." >&2
  exit 1
fi

echo "Open http://127.0.0.1:5173 (keep this terminal running; Ctrl-C stops both servers)."
cd "$project_root/frontend"
"$pnpm_bin" dev --host 127.0.0.1 --strictPort

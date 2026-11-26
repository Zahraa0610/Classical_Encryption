#!/usr/bin/env bash
# One-command launcher (macOS / Linux): starts Flask on :5000 and Vite on :5173.
# Usage:  bash start.sh      then open http://localhost:5173
set -e
ROOT="$(cd "$(dirname "$0")" && pwd)"

# Backend: reuse .venv if it works here, otherwise rebuild it.
cd "$ROOT/backend"
if ! .venv/bin/python -c "import flask" >/dev/null 2>&1; then
  echo "Setting up the Python environment (.venv)…"
  rm -rf .venv && python3 -m venv .venv
  .venv/bin/python -m pip install -q -r requirements.txt
fi
.venv/bin/python -m flask --app app run --port 5000 &
BACKEND=$!
trap 'kill $BACKEND 2>/dev/null' EXIT INT TERM

# Frontend: install packages if missing or built for another platform.
cd "$ROOT/frontend"
if [ ! -x node_modules/.bin/vite ] || ! node -e "require('esbuild').transformSync('1')" >/dev/null 2>&1; then
  echo "Installing frontend packages…"
  npm install
fi
npm run dev

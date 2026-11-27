#!/usr/bin/env bash
# Scout v2: the API (FastAPI) and the web app (Next.js) together. Ctrl+C stops both.
#   ./start.sh                      the models from .env (SCOUT_MODEL, SCOUT_LIVE_MODEL ...)
#   SCOUT_MODEL=fake ./start.sh     no model at all (a demo with the measured sample numbers)
# Port: $SCOUT_API_PORT (default 8077) for the API; the web app is always on 3000.
# Python: $SCOUT_PYTHON, else the nearest .venv above this folder, else python3.
# First time: (cd web && npm install)
set -euo pipefail
cd "$(dirname "$0")"
API_PORT="${SCOUT_API_PORT:-8077}"
export SCOUT_API_PORT="$API_PORT"          # next.config.ts forwards /api/* to this port (same origin: the login cookie works)
export NEXT_PUBLIC_API_URL="/api"

PY="${SCOUT_PYTHON:-}"
dir="$PWD"
while [ -z "$PY" ] && [ "$dir" != "/" ] && [ -n "$dir" ]; do
  for c in "$dir/.venv/bin/python" "$dir/.venv/Scripts/python.exe"; do
    if [ -x "$c" ]; then PY="$c"; break; fi
  done
  dir="$(dirname "$dir")"
done
PY="${PY:-python3}"

for port in "$API_PORT" 3000; do     # something already answering there: stop it first
  if "$PY" -c "import socket,sys; sys.exit(socket.socket().connect_ex(('127.0.0.1', int(sys.argv[1]))) != 0)" "$port"; then
    echo "Port $port is already in use: stop whatever runs there first (or set SCOUT_API_PORT)."; exit 1
  fi
done
[ -d web/node_modules ] || { echo "web/node_modules is missing: run  (cd web && npm install)  first."; exit 1; }

"$PY" -m uvicorn api.main:app --host 127.0.0.1 --port "$API_PORT" &
API=$!
npm --prefix web run dev &
WEB=$!

stop() {
  trap - INT TERM EXIT
  kill "$API" "$WEB" 2>/dev/null || true      # only the two processes started here
  wait 2>/dev/null || true
  echo "Stopped the API and the web app."
}
trap stop INT TERM EXIT

echo ""
echo "Scout API  http://127.0.0.1:$API_PORT/docs"
echo "Scout web  http://localhost:3000"
echo "Demo logins: ananya / demo-recruiter (recruiter), farhan / demo-manager (hiring manager)"
echo "Ctrl+C stops both."
wait

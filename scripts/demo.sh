#!/bin/sh
# One command for the final demo (plan item G9): start the databases, check (and if needed build) everything the demo needs,
# then start the backend and the dashboard. Ctrl+C stops the two servers this script started; the databases keep running.
set -eu
cd "$(dirname "$0")/.."
if [ -z "${FROSTGUARD_PYTHON:-}" ]; then
    FROSTGUARD_PYTHON=/opt/anaconda3/envs/frostguard/bin/python
    [ -x "$FROSTGUARD_PYTHON" ] || FROSTGUARD_PYTHON=python3
fi
FROSTGUARD_DOCKER="${FROSTGUARD_DOCKER:-docker}"
[ -f .env ] || { echo "No .env found: run  sh scripts/setup.sh  once first."; exit 1; }
set -a; . ./.env; set +a
echo "1/4 Starting MySQL and MongoDB ..."
"$FROSTGUARD_DOCKER" compose -p frostguard up -d --wait
echo "2/4 Checking demo prerequisites ..."
"$FROSTGUARD_PYTHON" scripts/demo_check.py --fix
echo "3/4 Starting backend on http://127.0.0.1:5050 and dashboard on http://127.0.0.1:3000 ..."
# PORT is set explicitly: tools that launch this script may export PORT for the dashboard, which the backend would otherwise take
HOST=127.0.0.1 PORT=5050 CORS_ORIGINS="http://127.0.0.1:3000,http://localhost:3000" SESSION_COOKIE_SAMESITE=lax SESSION_COOKIE_SECURE=false "$FROSTGUARD_PYTHON" -m backend.app &
BACKEND=$!
"$FROSTGUARD_PYTHON" scripts/serve_frontend.py 3000 &
FRONTEND=$!
trap 'kill $BACKEND $FRONTEND 2>/dev/null; echo; echo "Servers stopped. Databases still running: docker compose -p frostguard stop"' INT TERM EXIT
"$FROSTGUARD_PYTHON" - <<'PY'
import time, urllib.request
for _ in range(60):
    try:
        urllib.request.urlopen('http://127.0.0.1:5050/api/health', timeout=2).read(); break
    except Exception:
        time.sleep(1)
else:
    raise SystemExit('Backend did not become ready within 60 s')
PY
echo "4/4 Ready."
echo "   Dashboard:        http://127.0.0.1:3000   (sign in, then open 'Live simulation')"
echo "   Offline backup:   http://127.0.0.1:3000/demo.html   (or open frontend/demo.html directly)"
echo "   API docs:         http://127.0.0.1:5050/docs"
echo "Press Ctrl+C to stop."
wait

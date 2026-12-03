#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
FROSTGUARD_PYTHON="${FROSTGUARD_PYTHON:-/opt/anaconda3/envs/frostguard/bin/python}"
exec "$FROSTGUARD_PYTHON" -m backend.app

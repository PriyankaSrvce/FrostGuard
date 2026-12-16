#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
# Set FROSTGUARD_PYTHON to override. Otherwise use the team's Conda env if present, else python3 on PATH.
if [ -z "${FROSTGUARD_PYTHON:-}" ]; then
    FROSTGUARD_PYTHON=/opt/anaconda3/envs/frostguard/bin/python
    [ -x "$FROSTGUARD_PYTHON" ] || FROSTGUARD_PYTHON=python3
fi
exec "$FROSTGUARD_PYTHON" -m backend.app

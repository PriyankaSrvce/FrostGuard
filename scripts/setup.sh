#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
# Set FROSTGUARD_PYTHON to override. Otherwise use the team's Conda env if present, else python3 on PATH.
if [ -z "${FROSTGUARD_PYTHON:-}" ]; then
    FROSTGUARD_PYTHON=/opt/anaconda3/envs/frostguard/bin/python
    [ -x "$FROSTGUARD_PYTHON" ] || FROSTGUARD_PYTHON=python3
fi
FROSTGUARD_DOCKER="${FROSTGUARD_DOCKER:-docker}"
"$FROSTGUARD_PYTHON" scripts/initialize_environment.py
"$FROSTGUARD_DOCKER" compose -p frostguard up -d --wait
"$FROSTGUARD_PYTHON" scripts/prepare_database.py
"$FROSTGUARD_PYTHON" scripts/load_database.py
"$FROSTGUARD_PYTHON" scripts/install_operations.py
"$FROSTGUARD_PYTHON" scripts/bootstrap_account.py

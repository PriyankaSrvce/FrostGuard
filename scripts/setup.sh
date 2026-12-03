#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
FROSTGUARD_PYTHON="${FROSTGUARD_PYTHON:-/opt/anaconda3/envs/frostguard/bin/python}"
FROSTGUARD_DOCKER="${FROSTGUARD_DOCKER:-docker}"
"$FROSTGUARD_PYTHON" scripts/initialize_environment.py
"$FROSTGUARD_DOCKER" compose -p frostguard up -d --wait
"$FROSTGUARD_PYTHON" scripts/prepare_database.py
"$FROSTGUARD_PYTHON" scripts/load_database.py
"$FROSTGUARD_PYTHON" scripts/install_operations.py
"$FROSTGUARD_PYTHON" scripts/bootstrap_account.py

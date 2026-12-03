# Run FrostGuard locally

## Requirements

Python 3.11 in a dedicated frostguard environment and Docker Desktop are required. The verified host uses /opt/anaconda3/envs/frostguard/bin/python. MySQL 8.4 and MongoDB 8.0 run in isolated Compose services with persistent volumes.

```sh
conda activate frostguard
python -m pip install -r requirements.txt
sh scripts/setup.sh
sh scripts/run.sh
```

On another computer, set FROSTGUARD_PYTHON to the dedicated environment's Python executable. Set FROSTGUARD_DOCKER if docker is outside PATH. The setup script creates local random secrets, starts the databases, builds normalized exports, loads data, installs views and procedures, restricts the runtime SQL account, and creates an administrator.

Open http://127.0.0.1:5050. The username and generated password are stored privately in work/local_access.txt. Its permissions are 0600 and the work directory is ignored by Git. Credentials also reside in ignored .env. Use scripts/create_user.py interactively to create additional accounts.

```sh
python scripts/create_user.py
python -m pytest tests -q
```

The interface provides overview metrics, dropdown batch/product/facility/tier filters, sorting, recorded location history, batch details, stress profiles, temperature history, sensor feed, events, quarantine workflow, and audit history. Overview, feed and events refresh every 30 seconds. Batch inventory and Location history use 25-row pages. History has UTC date/hour dropdowns and shows source observations and shipment intervals. See [the dashboard guide](dashboard_filters.md). Sensor and audit lists show the latest 100 and 200 records respectively. Batch risk detail currently displays up to 100 historical assessments.

## Persistence and recovery

MySQL uses port 3307 and MongoDB port 27018, both bound to 127.0.0.1. The dashboard uses port 5050. Stop services with docker compose -p frostguard stop. Restart with docker compose -p frostguard up -d --wait. Keep the named volumes to retain imported data and application accounts.

The SQL loader obtains a migration lock, loads all source tables in a transaction, verifies counts, and records the source checksum. A failed insert rolls back all inserted rows. Schema creation is idempotent. Mongo uses deterministic observation IDs and upserts. Repeating setup verifies the existing import without duplicating source records.

Ingestion first commits an outbox record and audit entry in SQL. Mongo writes use the same stable identifier. The administrator retry-ingestion endpoint retries undelivered records. Reusing an idempotency key with different content returns HTTP 409. A database outage returns an explicit error or queued status.

The Flask server binds to loopback with debugging disabled. Network deployment requires a production WSGI server, HTTPS, protected Mongo authentication, deployment secrets, backups, login throttling, and deployment-specific access review.

## Optional 10× demonstration copy

The current installation has a verified expanded copy and approved local read-only reader. Choose **10× replicated demo** from the dashboard Dataset dropdown for 5,000 batches and 100,000 readings. Choose Original V3 synthetic to return to the source workspace. Instructions for reproducing the files, loading the isolated databases and configuring the exact-host reader are in [dataset_expansion.md](dataset_expansion.md). The original workbook remains unchanged.

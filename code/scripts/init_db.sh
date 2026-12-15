#!/usr/bin/env bash
set -euo pipefail

cd /code

# Creates every table on a fresh database, and adds new tables, columns
# and indexes to an existing one. Safe to run again.
python - <<'PY'
from src.db.factory import create_database_client
from src.db.migrations import upgrade_schema

db = create_database_client()

try:
    added = upgrade_schema(db.engine)

    if added:
        print("Columns added:", ", ".join(added))

    print("Database tables initialized successfully.")
finally:
    db.close()
PY

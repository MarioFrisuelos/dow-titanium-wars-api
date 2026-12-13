#!/usr/bin/env bash
set -euo pipefail

cd /code

python - <<'PY'
from sqlalchemy import inspect

from src.db.factory import create_database_client

db = create_database_client()

try:
    print("Database:", db.engine.url.render_as_string(hide_password=True))

    tables = inspect(db.engine).get_table_names()

    if not tables:
        print("No tables found.")
    else:
        print("\nDatabase tables:")
        for table in tables:
            print(f"  - {table}")

finally:
    db.close()
PY

#!/usr/bin/env bash
set -euo pipefail

cd /code

python - <<'PY'
from src.db.factory import create_database_client
from src.models import Base

db = create_database_client()

try:
    Base.metadata.create_all(bind=db.engine)
    print("Database tables initialized successfully.")
finally:
    db.close()
PY

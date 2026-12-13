#!/usr/bin/env bash
set -euo pipefail

# Move to the application root.
cd /code

echo "++ Seeding Dawn of War factions ++"

python - <<'PY'
from sqlalchemy import inspect, select, func

from src.db.factory import create_database_client
from src.db.seed.faction_seed import seed_factions
from src.models.faction import Faction


db = create_database_client()

try:
    engine = db.engine

    print(f"Database engine: {engine.dialect.name}")
    print(
        "Database URL:",
        engine.url.render_as_string(hide_password=True),
    )

    # Verify that database initialization has already occurred.
    if not inspect(engine).has_table("faction"):
        raise RuntimeError(
            "Faction table does not exist. "
            "Run init_db.sh before seed_factions.sh."
        )

    # Insert missing factions.
    with db.session() as session:
        inserted = seed_factions(session)

    # Verify the data after the transaction commits.
    with db.session() as session:
        total = session.scalar(
            select(func.count(Faction.id))
        )

    print("\nFaction seed completed successfully.")
    print(f"New factions inserted: {inserted}")
    print(f"Total factions in database: {total}")

finally:
    db.close()
PY

#!/usr/bin/env bash
set -euo pipefail

# Move to the application root.
cd /code

echo "++ Seeding Dawn of War leaderboard ++"

python - <<'PY'
from sqlalchemy import inspect, select, func

from src.db.factory import create_database_client
from src.db.seed.leaderboard_seed import seed_leaderboard
from src.models.leaderboard import Leaderboard


db = create_database_client()

try:
    engine = db.engine

    # Verify that database initialization has already occurred.
    if not inspect(engine).has_table("leaderboard"):
        raise RuntimeError(
            "Leaderboard table does not exist. "
            "Run init_db.sh before seed_leaderboard.sh."
        )

    # Insert a zero row for every faction without one.
    with db.session() as session:
        inserted = seed_leaderboard(session)

    # Verify the data after the transaction commits.
    with db.session() as session:
        total = session.scalar(
            select(func.count(Leaderboard.id))
        )

    print("\nLeaderboard seed completed successfully.")
    print(f"New leaderboard entries inserted: {inserted}")
    print(f"Total leaderboard entries in database: {total}")

finally:
    db.close()
PY

#!/usr/bin/env bash
set -euo pipefail

cd /code

echo "++ Seeding Dawn of War missions ++"

python -m src.db.seed.mission_seed

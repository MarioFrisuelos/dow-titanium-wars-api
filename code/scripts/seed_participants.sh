#!/usr/bin/env bash
set -euo pipefail

cd /code

echo "++ Seeding Dawn of War mission participants ++"

python -m src.db.seed.mission_participant_seed

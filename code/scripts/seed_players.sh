#!/usr/bin/env bash
set -euo pipefail

cd /code

echo "++ Seeding Dawn of War players ++"

python -m src.db.seed.player_seed

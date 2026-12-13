#!/usr/bin/env bash
set -euo pipefail

cd /code

echo "++ Seeding Dawn of War match records ++"

python -m src.db.seed.match_record_seed

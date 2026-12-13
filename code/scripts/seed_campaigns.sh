#!/usr/bin/env bash
set -euo pipefail

cd /code

echo "++ Seeding Dawn of War campaigns ++"

python -m src.db.seed.campaign_seed

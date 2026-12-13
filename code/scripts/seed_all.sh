#!/usr/bin/env bash
set -euo pipefail

# If any seed fails, the orchestrator stops immediately. It won't execute the seeds after it.

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"

echo "======================================"
echo "  Dawn of War - Database Seeding"
echo "======================================"

echo
echo "[1/6] Seeding factions..."
bash scripts/seed_factions.sh

echo
echo "[2/6] Seeding leaderboard..."
bash scripts/seed_leaderboard.sh

echo
echo "[3/6] Seeding campaigns..."
bash scripts/seed_campaigns.sh

echo
echo "[4/6] Seeding missions..."
bash scripts/seed_missions.sh

echo
echo "[5/6] Seeding mission participants..."
bash scripts/seed_participants.sh

echo
echo "[6/6] Seeding match records..."
bash scripts/seed_match_records.sh

echo
echo "======================================"
echo "  All seeds completed successfully!"
echo "======================================"

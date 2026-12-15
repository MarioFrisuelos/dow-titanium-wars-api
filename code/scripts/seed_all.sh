#!/usr/bin/env bash
set -euo pipefail

# If any seed fails, the orchestrator stops immediately. It won't execute the seeds after it.

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"

echo "======================================"
echo "  Dawn of War - Database Seeding"
echo "======================================"

echo
echo "[1/7] Seeding factions..."
bash scripts/seed_factions.sh

echo
echo "[2/7] Seeding leaderboard..."
bash scripts/seed_leaderboard.sh

echo
echo "[3/7] Seeding players..."
bash scripts/seed_players.sh

echo
echo "[4/7] Seeding campaigns..."
bash scripts/seed_campaigns.sh

echo
echo "[5/7] Seeding missions..."
bash scripts/seed_missions.sh

echo
echo "[6/7] Seeding mission participants..."
bash scripts/seed_participants.sh

echo
echo "[7/7] Seeding match records..."
bash scripts/seed_match_records.sh

echo
echo "======================================"
echo "  All seeds completed successfully!"
echo "======================================"

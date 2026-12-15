# SQLite access from inside the container

How to get a shell in the app container and query the SQLite database there. Everything here comes from `docker/docker-compose.yml`, `docker/Dockerfile` and the models in `code/src/models/`.

Last checked 2026-12-12 against a cloud scratch copy of the project, rebuilt and seeded with `scripts/seed_all.sh`. See [Verification](#verification) for exactly what was run and what was not.

## Quick facts

| What | Value | Where it comes from |
|---|---|---|
| Compose file | `docker/docker-compose.yml` (run commands from the project root) | |
| Compose project | `dow-campaign-creator` | `name:` in the compose file |
| Service name | `app` | `services:` in the compose file |
| Container name | `dow-campaign-creator-app-1` (Compose default: project, service, number) | `docker compose ps` |
| Database file in the container | `/data/campaign.db` | `DATABASE_URL: sqlite:////data/campaign.db` |
| Same file on your machine | `data/campaign.db` | volume `../data:/data` |
| Working directory | `/code` (your `code/` folder, mounted) | `working_dir` and volume `../code:/code` |
| Shells in the image | `bash` and `sh` | `python:3.13-slim` base image |
| `sqlite3` command-line tool | Installed by the Dockerfile (`apt-get install ... sqlite3`) | `docker/Dockerfile` |
| Python | 3.13, with the built-in `sqlite3` module | base image |

## 1. Start the container and open a shell

```bash
docker compose -f docker/docker-compose.yml up -d
docker compose -f docker/docker-compose.yml ps
docker compose -f docker/docker-compose.yml exec app bash
```

`ps` should show `dow-campaign-creator-app-1` as `Up`. The service runs the API (`uvicorn src.api.app:app`), so it stays up as long as the API starts. With plain Docker instead of Compose:

```bash
docker exec -it dow-campaign-creator-app-1 bash
```

You are now at a `root@...:/code#` prompt. Check which tools you have:

```bash
command -v sqlite3 || echo "no sqlite3 CLI: use the Python fallback (section 3)"
ls -l /data/campaign.db
```

To run a single query without opening a shell, see [section 4](#4-one-off-queries-without-opening-a-shell).

## 2. With the `sqlite3` command-line tool

```bash
sqlite3 /data/campaign.db
```

Add `-readonly` (`sqlite3 -readonly /data/campaign.db`) when you only want to look, so nothing can be changed by mistake while the API is running.

Useful settings, then the dot-commands for tables and schema:

```text
.headers on
.mode box
.nullvalue NULL
.tables
.schema
.schema faction
```

`.tables` lists `campaign  faction  leaderboard  match_record  mission  mission_participant  player`. `.schema` prints the `CREATE TABLE` statements; `.schema faction` prints one table.

Run any query from [section 5](#5-example-queries), ending it with `;`. Exit with `.quit` (or `.exit`, or Ctrl+D), then leave the container shell with `exit`.

A longer cheat sheet is in `code/src/db/README.sqlite.md`.

## 3. Fallback: Python's built-in `sqlite3` module

Use this if `sqlite3` is not installed in your image. Python 3.12 and later ship a small SQLite shell as `python -m sqlite3`.

### Interactive shell

```bash
python -m sqlite3 /data/campaign.db
```

It prints `sqlite>` and runs each SQL statement you type. Rows come back as Python tuples, without column headers. It only knows `.help`, `.version` and `.quit`; there is no `.tables` or `.schema`, so use these queries instead:

```sql
SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name;
```

```sql
SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'faction';
```

```sql
SELECT name, type, "notnull", pk FROM pragma_table_info('mission');
```

Exit with `.quit` or Ctrl+D, then `exit` to leave the container.

### One query, then exit

```bash
python -m sqlite3 /data/campaign.db "SELECT id, name, alignment FROM faction ORDER BY id;"
```

It takes one SQL argument per call.

### Read-only script with column headers

Paste this in the container shell. It opens the file read-only, prints the tables, then runs one query with headers. Change the `QUERY` line to run another.

```bash
python - <<'PY'
import sqlite3

QUERY = "SELECT id, name, alignment FROM faction ORDER BY id"

con = sqlite3.connect("file:/data/campaign.db?mode=ro", uri=True)
try:
    tables = [row[0] for row in con.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name"
    )]
    print("Tables:", ", ".join(tables))

    cursor = con.execute(QUERY)
    print(" | ".join(column[0] for column in cursor.description))
    for row in cursor:
        print(" | ".join("NULL" if value is None else str(value) for value in row))
finally:
    con.close()
PY
```

## 4. One-off queries without opening a shell

From the project root on your machine:

```bash
docker compose -f docker/docker-compose.yml exec app sqlite3 -readonly -header -box /data/campaign.db "SELECT id, name, alignment FROM faction;"
```

```bash
docker compose -f docker/docker-compose.yml exec app python -m sqlite3 /data/campaign.db "SELECT id, name, alignment FROM faction;"
```

If the container is not running, `docker compose -f docker/docker-compose.yml run --rm app <command>` starts a one-off container with the same mounts.

The project also has a script that prints the database URL and table names through SQLAlchemy:

```bash
docker compose -f docker/docker-compose.yml exec app bash scripts/inspect_db.sh
```

## 5. Example queries

The tables, from `code/src/models/`:

| Table | Columns | Notes |
|---|---|---|
| `faction` | `id`, `uuid`, `name` (unique), `description`, `alignment` | `alignment` is `imperium`, `chaos` or `xenos`. Filled by the seed; read-only in the app. |
| `campaign` | `id`, `uuid`, `name`, `description`, `created_at`, `start_at`, `ends_at` | Check: `ends_at >= start_at` when both are set. |
| `mission` | `id`, `campaign_id`, `name`, `description_objective`, `sequence_number`, `environment_type`, `status`, `outcome_description` | `environment_type`: `urban`, `jungle`, `ice_planet`, `normal`. `status`: `pending`, `completed`, `draw`. Several missions can share a `sequence_number` (branches). |
| `mission_participant` | `id`, `mission_id`, `faction_id`, `team_number`, `player_id` | One row per faction per mission (unique pair). `team_number` is empty or 1 and up. `player_id` is empty or a player, at most once per mission. |
| `match_record` | `id`, `participant_id` (unique), `result`, `recorded_at`, `player_id` | `result`: `victory`, `defeat`, `draw`. At most one per participant. `player_id` is always the participant's player (or empty). |
| `player` | `id`, `uuid`, `nickname`, `email` (unique), `preferred_faction_id`, `is_active`, `created_at`, `updated_at` | Nickname unique ignoring case (`uq_player_nickname_lower`). Email stored lowercased. `is_active` is `1` or `0`; the app retires players instead of deleting them. |
| `leaderboard` | `id`, `faction_id` (unique), `total_wins`, `total_losses`, `win_rate`, `loss_rate`, `last_updated` | One row per faction, created with zeros by the leaderboard seed. Recalculated by the app when a match record is created. Rates are percentages (0 to 100, 2 decimals) of matches played, where draws count as played. The ranking position is not stored. |

How values are stored, which matters when you write `WHERE` clauses:

- **UUIDs** are 32 hex characters with no dashes, for example `296d56430b8d53108aab1968d7233224`. The CLI and API show them with dashes. Strip them in SQL with `replace('296d5643-0b8d-5310-8aab-1968d7233224', '-', '')`.
- **Dates** are text in UTC without an offset, for example `2026-11-02 19:30:00.000000`.
- **Enums** are stored as their lowercase values (`imperium`, `victory`, ...).

### Factions

```sql
SELECT id, name, alignment FROM faction ORDER BY id;
```

```sql
SELECT alignment, COUNT(*) AS factions FROM faction GROUP BY alignment ORDER BY alignment;
```

### Campaigns

```sql
SELECT id, uuid, name, created_at, start_at, ends_at FROM campaign ORDER BY id;
```

Find a campaign by the UUID the CLI or API shows (this one is the seeded "The Fall of Kronus"; seeded campaign UUIDs are fixed):

```sql
SELECT id, name FROM campaign WHERE uuid = replace('296d5643-0b8d-5310-8aab-1968d7233224', '-', '');
```

### Missions

Missions of each campaign in story order:

```sql
SELECT c.name AS campaign, m.sequence_number, m.id, m.name AS mission, m.environment_type, m.status
FROM mission AS m
JOIN campaign AS c ON c.id = m.campaign_id
ORDER BY c.id, m.sequence_number, m.id;
```

Branch points, where more than one mission shares a sequence number:

```sql
SELECT campaign_id, sequence_number, COUNT(*) AS branches, group_concat(name, ' / ') AS missions
FROM mission
GROUP BY campaign_id, sequence_number
HAVING COUNT(*) > 1;
```

```sql
SELECT status, COUNT(*) AS missions FROM mission GROUP BY status;
```

### Mission participants

Who fights in mission 1, and on which team:

```sql
SELECT p.id, f.name AS faction, f.alignment, p.team_number
FROM mission_participant AS p
JOIN faction AS f ON f.id = p.faction_id
WHERE p.mission_id = 1
ORDER BY p.team_number, f.name;
```

Missions with no participants yet (with only the seed data loaded, this returns no rows):

```sql
SELECT m.id, m.name
FROM mission AS m
LEFT JOIN mission_participant AS p ON p.mission_id = m.id
WHERE p.id IS NULL;
```

### Match records

Every result, with its mission and faction:

```sql
SELECT r.id, m.name AS mission, f.name AS faction, p.team_number, r.result, r.recorded_at
FROM match_record AS r
JOIN mission_participant AS p ON p.id = r.participant_id
JOIN mission AS m ON m.id = p.mission_id
JOIN faction AS f ON f.id = p.faction_id
ORDER BY m.id, p.team_number;
```

Win, loss and draw totals per faction:

```sql
SELECT f.name AS faction,
       SUM(r.result = 'victory') AS victories,
       SUM(r.result = 'defeat') AS defeats,
       SUM(r.result = 'draw') AS draws
FROM match_record AS r
JOIN mission_participant AS p ON p.id = r.participant_id
JOIN faction AS f ON f.id = p.faction_id
GROUP BY f.id
ORDER BY victories DESC, f.name;
```

Participants that have no result recorded yet:

```sql
SELECT p.id AS participant_id, p.mission_id, f.name AS faction
FROM mission_participant AS p
JOIN faction AS f ON f.id = p.faction_id
LEFT JOIN match_record AS r ON r.participant_id = p.id
WHERE r.id IS NULL
ORDER BY p.mission_id, p.id;
```

### Players

Every player, with the faction they prefer:

```sql
SELECT pl.id, pl.nickname, pl.email, f.name AS preferred_faction, pl.is_active
FROM player AS pl
LEFT JOIN faction AS f ON f.id = pl.preferred_faction_id
ORDER BY pl.id;
```

Results per player (only participants with a player count):

```sql
SELECT pl.nickname,
       SUM(r.result = 'victory') AS victories,
       SUM(r.result = 'defeat') AS defeats,
       SUM(r.result = 'draw') AS draws
FROM match_record AS r
JOIN player AS pl ON pl.id = r.player_id
GROUP BY pl.id
ORDER BY victories DESC, pl.nickname;
```

Match records whose player differs from their participant's (the app never writes these, so this returns no rows):

```sql
SELECT r.id, r.player_id, p.player_id AS participant_player_id
FROM match_record AS r
JOIN mission_participant AS p ON p.id = r.participant_id
WHERE r.player_id IS NOT p.player_id;
```

### Leaderboard

The ranking in the same order as the app (win rate, then wins, then faction name A to Z), with the position the API and CLI show:

```sql
SELECT ROW_NUMBER() OVER (
           ORDER BY l.win_rate DESC, l.total_wins DESC, lower(f.name)
       ) AS position,
       l.faction_id, f.name AS faction,
       l.total_wins, l.total_losses, l.win_rate, l.loss_rate, l.last_updated
FROM leaderboard AS l
JOIN faction AS f ON f.id = l.faction_id
ORDER BY position;
```

Rows that no longer match the match records, for example after a match record was updated or deleted (the app only recalculates on create). With only the seed data loaded, this returns no rows:

```sql
SELECT l.faction_id, f.name AS faction,
       l.total_wins, SUM(r.result = 'victory') AS counted_wins,
       l.total_losses, SUM(r.result = 'defeat') AS counted_losses
FROM leaderboard AS l
JOIN faction AS f ON f.id = l.faction_id
LEFT JOIN mission_participant AS p ON p.faction_id = l.faction_id
LEFT JOIN match_record AS r ON r.participant_id = p.id
GROUP BY l.id
HAVING l.total_wins != IFNULL(counted_wins, 0)
    OR l.total_losses != IFNULL(counted_losses, 0);
```

Factions without a leaderboard row, for example a faction added after the seed ran (run `scripts/seed_leaderboard.sh` to add them). With only the seed data loaded, this returns no rows:

```sql
SELECT f.id AS faction_id, f.name AS faction
FROM faction AS f
LEFT JOIN leaderboard AS l ON l.faction_id = f.id
WHERE l.id IS NULL;
```

If your database was created with an earlier version of the leaderboard, it has a table called `leaderboard_entry` (first with a `faction` text column, later with `faction_id`). `init_db.sh` creates the new `leaderboard` table but leaves the old one in place, unused. The rows only hold derived totals, so drop the old table and fill the new one:

```bash
docker compose -f docker/docker-compose.yml exec app python -m sqlite3 /data/campaign.db "DROP TABLE IF EXISTS leaderboard_entry;"
docker compose -f docker/docker-compose.yml exec app bash scripts/init_db.sh
docker compose -f docker/docker-compose.yml exec app bash scripts/seed_leaderboard.sh
```

The new rows start at zero, so match records that already exist are not counted until each faction's next match record is created (see item 21 in [IMPROVEMENTS.md](IMPROVEMENTS.md)).

## 6. Before you change data by hand

- **Foreign keys are off by default in a raw SQLite connection.** The app turns them on for each of its own connections (`PRAGMA foreign_keys=ON` in `code/src/db/sqlite_client.py`), but `sqlite3` and `python -m sqlite3` do not. Without it, deleting a campaign leaves its missions behind instead of cascading, and a participant can point at a faction that does not exist. Run `PRAGMA foreign_keys = ON;` first in every session where you write.
- Prefer the CLI or API for changes: they also apply the validation in the DTOs and services (for example, a faction can take part in a mission only once, a participant has at most one match record, and a match record's player matches its participant's).
- Make a copy first: `cp data/campaign.db data/campaign.backup.db` on your machine. `.gitignore` already ignores `*.db` files under `data/`.

## Verification

Checked on 2026-12-12 in a cloud scratch copy, never against your real database:

- **Verified in the container** (`dow-campaign-creator-app-1`, built from the project's Dockerfile with only the `apt-get` line removed, because the cloud network blocks `deb.debian.org`): the service and container names, `/code` as working directory, `DATABASE_URL`, `/data/campaign.db`, `bash` being present, `docker compose ... exec app bash`, `python -m sqlite3` interactive and one-shot, the read-only Python script, `scripts/inspect_db.sh`, and every SQL query in sections 3 and 5 (run with `python -m sqlite3` inside the container).
- **Verified outside the container:** every SQL query in sections 3 and 5 and the dot-commands in section 2 (`.headers`, `.mode box`, `.nullvalue`, `.tables`, `.schema`, `.schema faction`, `-readonly`, `-header -box`), run with `sqlite3` 3.45.1 on the cloud host against the same seeded database file.
- **Leaderboard queries** (added 2026-12-12): the three queries under "Leaderboard" (updated for `faction_id` and the `leaderboard` table name) were run with Python's `sqlite3` module (read-only), both inside the container (`dow-campaign-creator-app-1`, replayed and seeded database) and on the cloud host against a seeded copy. The drop-and-recreate steps were run as written (`docker compose ... exec`, with `-T` because the replay is non-interactive) in the replayed container, and on the cloud host against a copy of a database that still had the old `leaderboard_entry` table. The queries were **not verified** with the `sqlite3` command-line tool, which was not installed on the cloud host this time.
- **Not verified:** the `sqlite3` tool *inside* the container (sections 2 and 4), because the scratch image could not install it. The Dockerfile does install it when `apt-get` can reach Debian's servers, as it presumably does on your machine. Also not verified on macOS, and `docker exec -it` (an interactive terminal) was not run because the replay was non-interactive.

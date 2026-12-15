# DoW Titanium Wars Campaign Creator - API & CLI

Campaign generator for Dawn of War - Titanium Wars. The same code base serves a REST API (FastAPI) and an interactive command-line app (Click + Rich), both backed by SQLAlchemy and SQLite.

# How to run

Everything runs inside the Docker Compose service `app`. Run the commands from the project root (the folder that holds `code/`, `data/` and `docker/`).

The container mounts `./code` at `/code` and `./data` at `/data`, and uses `DATABASE_URL=sqlite:////data/campaign.db`, so the database file lives in `data/campaign.db` on your machine.

### Build and start (not verified)

```bash
# Build the image and start the API in the background
docker compose -f docker/docker-compose.yml up -d --build

# Full rebuild without cache, then recreate the container
docker compose -f docker/docker-compose.yml build --no-cache
docker compose -f docker/docker-compose.yml up -d --force-recreate

# Stop
docker compose -f docker/docker-compose.yml down
```

The service starts `uvicorn src.api.app:app --host 0.0.0.0 --port 8000`, published on `127.0.0.1:8000`.

> The Docker build copies `README.md` next to `pyproject.toml` (Poetry needs it), so keep this file in the project root.

### Initialise the database

The scripts in `code/scripts/` start with `cd /code`, so they only work inside the container.

```bash
# Create all tables (campaign, faction, mission, mission_participant, match_record, leaderboard, player)
docker compose -f docker/docker-compose.yml exec app bash scripts/init_db.sh

# List the tables in the database
docker compose -f docker/docker-compose.yml exec app bash scripts/inspect_db.sh
```

`init_db.sh` also upgrades an existing database: it adds new tables, and adds the columns and indexes that newer models have to tables that already exist (`code/src/db/migrations.py`). It is safe to run again. Make a copy of `data/campaign.db` first.

The script bodies were verified on Python 3.13 against a scratch SQLite database; the `docker compose exec` wrappers are not verified.

### Run the CLI (not verified)

```bash
docker compose -f docker/docker-compose.yml exec app python main.py
```

The seed scripts are `code/scripts/seed_*.sh` (`seed_all.sh` runs them in order: factions, leaderboard, players, campaigns, missions, participants, match records). For opening the database directly, see [docs/SQLITE-ACCESS.md](docs/SQLITE-ACCESS.md).

### API documentation

FastAPI generates the endpoint docs from the routers. With the API running, open:

- http://127.0.0.1:8000/docs — Swagger UI (interactive: try requests from the browser)
- http://127.0.0.1:8000/redoc — ReDoc (read-only reference)
- http://127.0.0.1:8000/openapi.json — the raw OpenAPI schema (JSON)

Swagger UI and ReDoc load their JavaScript and CSS from a CDN (cdn.jsdelivr.net), so the browser needs internet access for those two pages. `/openapi.json` works offline.

Other endpoints: `GET /` (welcome message), `GET /health`, CRUD under `/api/v1/campaigns`, `/api/v1/factions`, `/api/v1/missions`, `/api/v1/mission-participants`, `/api/v1/match-records` and `/api/v1/players`, and `GET /api/v1/leaderboard` (the faction ranking, read only).

`GET /api/v1/players` accepts `is_active=true|false`, and `limit` and `offset` (without `limit`, every player is returned). `DELETE /api/v1/players/{player_id}` retires the player (`is_active` false) and keeps the row. In the CLI the group is `players` (`cre-player`, `list-players [--active | --inactive]`, `get-player`, `up-player`, `de-player`).

# Domain map

Taken from the SQLAlchemy models in `code/src/models/`.

```mermaid
erDiagram
    campaign ||--o{ mission : "contains"
    mission ||--o{ mission_participant : "has"
    faction ||--o{ mission_participant : "takes part as"
    mission_participant ||--o| match_record : "has result"
    faction ||--|| leaderboard : "ranked as"
    match_record }o..|| leaderboard : "updates on create"
    faction |o--o{ player : "preferred by"
    player |o--o{ mission_participant : "plays as"
    player |o--o{ match_record : "recorded for"

    campaign {
        int id PK
        uuid uuid UK
        string name
        text description
        datetime created_at
        datetime start_at
        datetime ends_at
    }

    mission {
        int id PK
        int campaign_id FK
        string name
        text description_objective
        int sequence_number
        enum environment_type
        enum status
        text outcome_description
    }

    faction {
        int id PK
        uuid uuid UK
        string name UK
        text description
        enum alignment
    }

    mission_participant {
        int id PK
        int mission_id FK
        int faction_id FK
        int player_id FK
        int team_number
    }

    match_record {
        int id PK
        int participant_id FK,UK
        int player_id FK
        enum result
        datetime recorded_at
    }

    player {
        int id PK
        int preferred_faction_id FK
        uuid uuid UK
        string nickname UK
        string email UK
        bool is_active
        datetime created_at
        datetime updated_at
    }

    leaderboard {
        int id PK
        int faction_id FK,UK
        int total_wins
        int total_losses
        float win_rate
        float loss_rate
        datetime last_updated
    }
```

- One campaign has many missions. Deleting a campaign deletes its missions (`ON DELETE CASCADE`).
- Missions and factions are linked many-to-many through `mission_participant`; a faction can appear only once per mission (`uq_mission_participant_faction`). A faction that still has participants cannot be deleted (`ON DELETE RESTRICT`).
- Each participant has at most one match record (`participant_id` is unique); it is deleted with the participant.
- Each faction has exactly one leaderboard row: `leaderboard.faction_id` is a foreign key to `faction.id` (unique, `ON DELETE RESTRICT`), and the API and CLI show the faction's name through it. The rows are created with zeros by the leaderboard fixture (`scripts/seed_leaderboard.sh`, step 2 of `seed_all.sh`), not by the API or CLI.
- The dotted line is not a foreign key: creating a match record recalculates the leaderboard row of the participant's faction, in `MatchRecordService.create`. Win and loss rates are percentages of matches played (wins + losses + draws), rounded to 2 decimals. The ranking (win rate, then wins, then faction name) and its position are calculated when listed, not stored. Updating or deleting a match record does not change the leaderboard yet.
- A player can prefer one faction (`preferred_faction_id`, optional, `ON DELETE SET NULL`). Nicknames are unique ignoring case; emails are optional, stored lowercased and unique when set.
- A mission participant can name the player who played it (`player_id`, optional). A player takes part in a mission only once (`uq_mission_participant_player`). A match record's `player_id` is always its participant's player: the service copies it, and rejects a different one. Changing a participant's player also changes its match record's.
- Players are not deleted by the app: delete sets `is_active` to false. A retired player cannot be given to a new participant, but existing links stay. Player rows that are linked cannot be removed with SQL either (`ON DELETE RESTRICT`). Existing rows from before the player domain have `player_id` empty.
- The leaderboard does not use players: it is one row per faction. Player statistics can be calculated from `match_record.player_id`.
- Enums: `environment_type` = urban, jungle, ice_planet, normal; `status` = pending, completed, draw; `alignment` = imperium, chaos, xenos; `result` = victory, defeat, draw.

## Core dependencies

- **Python 3.13** — runtime (`requires-python = ">=3.13,<4.0"`, `python:3.13-slim` image, `.python-version` is 3.13).
- **SQLite** — default database, at `/data/campaign.db` inside the container.
- **Python standard library** — `dataclasses` for DTOs, `uuid`, `datetime`, `enum`, `shlex` for the interactive CLI prompt, `logging`.

### Additional packages used

- **SQLAlchemy** — ORM models, engine and sessions, table creation.
- **FastAPI** — REST API, routers and OpenAPI schema.
- **Uvicorn** — ASGI server that runs the API in the container.
- **Click** — CLI commands and the interactive prompt.
- **Rich** — tables and formatted console output in the CLI.
- **psycopg (binary)** — PostgreSQL driver, used only when `DATABASE_URL` is a `postgresql` URL.
- **requests** — declared in `pyproject.toml` but not imported anywhere in the code.

### Development tools

- **Docker and Docker Compose** — build the image and run the `app` service.
- **Poetry 2.3.1** — installs dependencies from `pyproject.toml` / `poetry.lock` in the image.
- **pytest** and **unittest** — test suite in `code/tests/` (unit, integration, feature); see `code/tests/README.md`.
- **black** and **flake8** — formatter and linter, configured in `pyproject.toml` and `code/.flake8`.

## Disclaimer

This is an unofficial, non-commercial fan project with no revenue purpose. It is not affiliated with, endorsed or sponsored by Games Workshop or Relic Entertainment. Warhammer 40,000 is a trademark of Games Workshop Limited, and Dawn of War is a trademark of Games Workshop Limited and/or Relic Entertainment. All other trademarks belong to their respective owners.

<br>

---

- **Version:** 1.0.0
- **Released:** 2026-12-12
- **Author:** Mario Frisuelos
- **License:** Free for non-commercial use, including running your own Dawn of War: Titanium Wars tournaments. No selling or commercial use. See [LICENSE](LICENSE).

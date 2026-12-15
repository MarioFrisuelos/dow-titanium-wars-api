# SQLite3 CLI Cheat Sheet

A practical reference for managing the SQLite database used by the **Dawn of War: Titanium Wars Campaign Generator** inside Docker.

**Database location:** `/data/campaign.db`

## 1. Connect to SQLite

From inside the Docker container:

```bash
sqlite3 /data/campaign.db
```

You will enter the interactive SQLite shell:

```text
sqlite>
```

Exit SQLite:

```sql
.quit
```

Alternatively:

```sql
.exit
```

Or press `Ctrl + D`.

## 2. SQLite CLI Commands

Commands beginning with `.` are SQLite shell commands and do not require a semicolon.

| Command | Description |
|---|---|
| `.help` | Display help |
| `.databases` | Show connected databases |
| `.tables` | List all tables |
| `.schema` | Display the complete database schema |
| `.schema campaign` | Display the Campaign table schema |
| `.headers on` | Enable column headers |
| `.headers off` | Disable column headers |
| `.mode column` | Display results in aligned columns |
| `.mode box` | Display results using table borders |
| `.mode csv` | Display results as CSV |
| `.mode json` | Display results as JSON |
| `.width 5 36 30` | Set preferred column widths |
| `.nullvalue NULL` | Display NULL values explicitly |
| `.quit` | Exit SQLite |

### Recommended display settings

```sql
.headers on
.mode box
.nullvalue NULL
```

## 3. SELECT Queries

### List all campaigns

```sql
SELECT * FROM campaign;
```

### Select specific columns

```sql
SELECT id, uuid, name, description
FROM campaign;
```

### Find campaign by ID

```sql
SELECT *
FROM campaign
WHERE id = 1;
```

### Search campaigns by name

```sql
SELECT *
FROM campaign
WHERE name LIKE '%Crusade%';
```

### Order by creation date

```sql
SELECT id, name, created_at
FROM campaign
ORDER BY created_at DESC;
```

### Limit results

```sql
SELECT id, name
FROM campaign
LIMIT 10;
```

### Count campaigns

```sql
SELECT COUNT(*) AS total_campaigns
FROM campaign;
```

### List campaigns with descriptions truncated

```sql
SELECT
    id,
    name,
    SUBSTR(description, 1, 40) AS description
FROM campaign;
```

## 4. INSERT, UPDATE and DELETE

**Warning:** These operations modify the database.

### Insert a new campaign

```sql
INSERT INTO campaign (
    uuid,
    name,
    description,
    created_at
)
VALUES (
    lower(hex(randomblob(16))),
    'Imperial Crusade',
    'Conquest of the Kronus sector',
    datetime('now')
);
```

**Note:** SQLAlchemy's Python-side defaults are not executed when using SQLite CLI directly. Therefore, provide required values such as `uuid` and `created_at` manually.

The example generates a random 32-character hexadecimal identifier, not a standards-compliant version-4 UUID.

### Update a campaign

```sql
UPDATE campaign
SET name = 'The Final Crusade'
WHERE id = 1;
```

### Update multiple columns

```sql
UPDATE campaign
SET
    name = 'Imperial Retribution',
    description = 'The final battle for the sector'
WHERE id = 1;
```

### Delete a campaign

```sql
DELETE FROM campaign
WHERE id = 1;
```

### Delete all records from a table

```sql
DELETE FROM campaign;
```

**Warning:** A DELETE statement without a WHERE clause removes all matching rows, which means every record in the table in this example.

## 5. Inspect Database Structure

### Display the Campaign table schema

```sql
.schema campaign
```

### List columns and data types

```sql
PRAGMA table_info(campaign);
```

### List indexes

```sql
PRAGMA index_list(campaign);
```

### Display foreign keys

```sql
PRAGMA foreign_key_list(mission);
```

### Check foreign key enforcement

```sql
PRAGMA foreign_keys;
```

Expected result when enabled:

```text
1
```

Enable foreign key enforcement for the current SQLite connection:

```sql
PRAGMA foreign_keys = ON;
```

**Important:** SQLite foreign key enforcement is configured per connection. Enabling it inside the CLI does not automatically enable it for SQLAlchemy connections.

### Verify database integrity

```sql
PRAGMA integrity_check;
```

Expected output:

```text
ok
```

### Check foreign key violations

```sql
PRAGMA foreign_key_check;
```

No returned rows means SQLite found no foreign key violations.

## 6. JOIN Queries

### List missions belonging to campaigns

```sql
SELECT
    c.name AS campaign,
    m.sequence_number,
    m.name AS mission,
    m.environment_type,
    m.status
FROM campaign AS c
JOIN mission AS m
    ON m.campaign_id = c.id
ORDER BY c.id, m.sequence_number;
```

### List factions participating in missions

```sql
SELECT
    m.name AS mission,
    f.name AS faction,
    mp.team_number
FROM mission_participant AS mp
JOIN mission AS m
    ON mp.mission_id = m.id
JOIN faction AS f
    ON mp.faction_id = f.id
ORDER BY m.id, mp.team_number;
```

### List battle results

```sql
SELECT
    m.name AS mission,
    f.name AS faction,
    mr.result,
    mr.recorded_at
FROM match_record AS mr
JOIN mission_participant AS mp
    ON mr.participant_id = mp.id
JOIN mission AS m
    ON mp.mission_id = m.id
JOIN faction AS f
    ON mp.faction_id = f.id
ORDER BY mr.recorded_at DESC;
```

### List all missions and their campaign names

```sql
SELECT
    c.name AS campaign,
    m.name AS mission
FROM mission AS m
JOIN campaign AS c
    ON m.campaign_id = c.id;
```

## 7. Transactions

Transactions allow multiple database modifications to be committed or rolled back together.

### Begin a transaction

```sql
BEGIN TRANSACTION;
```

### Execute an operation

```sql
UPDATE campaign
SET name = 'Updated Campaign'
WHERE id = 1;
```

### Commit changes

```sql
COMMIT;
```

### Roll back changes

```sql
ROLLBACK;
```

### Full example

```sql
BEGIN TRANSACTION;

UPDATE campaign
SET name = 'Updated Campaign'
WHERE id = 1;

SELECT id, name
FROM campaign
WHERE id = 1;

COMMIT;
```

Use `ROLLBACK;` instead of `COMMIT;` if you want to discard the pending changes.

## 8. Execute SQLite Commands Without Entering the Shell

### Execute a SELECT from Bash

```bash
sqlite3 /data/campaign.db "SELECT * FROM campaign;"
```

### Display formatted results

```bash
sqlite3 -header -box /data/campaign.db \
    "SELECT id, name, created_at FROM campaign;"
```

### List all tables

```bash
sqlite3 /data/campaign.db ".tables"
```

### Display the Campaign schema

```bash
sqlite3 /data/campaign.db ".schema campaign"
```

### Count records

```bash
sqlite3 /data/campaign.db \
    "SELECT COUNT(*) FROM campaign;"
```

## 9. Useful SQLite Functions

| Function | Example | Purpose |
|---|---|---|
| `COUNT()` | `COUNT(*)` | Count records |
| `SUM()` | `SUM(column)` | Sum numeric values |
| `AVG()` | `AVG(column)` | Calculate an average |
| `MAX()` | `MAX(column)` | Find maximum |
| `MIN()` | `MIN(column)` | Find minimum |
| `SUBSTR()` | `SUBSTR(name, 1, 10)` | Extract part of a string |
| `LENGTH()` | `LENGTH(name)` | Get string length |
| `UPPER()` | `UPPER(name)` | Convert to uppercase |
| `LOWER()` | `LOWER(name)` | Convert to lowercase |
| `DATE()` | `DATE('now')` | Get current UTC date |
| `DATETIME()` | `DATETIME('now')` | Get current UTC date and time |

### Example: Group missions by campaign

```sql
SELECT
    c.name,
    COUNT(m.id) AS total_missions
FROM campaign AS c
LEFT JOIN mission AS m
    ON m.campaign_id = c.id
GROUP BY c.id, c.name;
```

## 10. SQLite and Docker

Your Docker Compose bind mount:

```yaml
volumes:
  - ../code:/code
  - ../data:/data
```

Maps the database file as follows:

| Host | Container |
|---|---|
| `data/campaign.db` | `/data/campaign.db` |

### Open SQLite directly from your host terminal

Run from the project root:

```bash
docker compose -f docker/docker-compose.yml exec app \
    sqlite3 /data/campaign.db
```

### Execute SQL directly through Docker

```bash
docker compose -f docker/docker-compose.yml exec app \
    sqlite3 -header -box /data/campaign.db \
    "SELECT * FROM campaign;"
```

### Check SQLite version

```bash
sqlite3 --version
```

### Check database file

```bash
ls -lh /data/campaign.db
```

## 11. Command Quick Reference

```bash
# Open SQLite
sqlite3 /data/campaign.db
```

```sql
-- Display configuration
.headers on
.mode box
.nullvalue NULL

-- List tables
.tables

-- Inspect Campaign schema
.schema campaign

-- Show Campaign columns
PRAGMA table_info(campaign);

-- List campaigns
SELECT * FROM campaign;

-- Get a campaign
SELECT * FROM campaign WHERE id = 1;

-- Search by name
SELECT * FROM campaign WHERE name LIKE '%Crusade%';

-- Count campaigns
SELECT COUNT(*) FROM campaign;

-- List latest campaigns
SELECT id, name, created_at
FROM campaign
ORDER BY created_at DESC
LIMIT 10;

-- Enable foreign keys
PRAGMA foreign_keys = ON;

-- Check database integrity
PRAGMA integrity_check;

-- Exit
.quit
```

---

## Notes

- SQLite is a file-based relational database; it doesn't require a separate database server.
- Commands starting with `.` belong to the SQLite CLI.
- SQL statements normally end with `;`.
- SQLite CLI and SQLAlchemy can access the same database file.
- SQLAlchemy ORM models do not automatically create tables; use migrations or an explicit schema initialization process.
- `Base.metadata.create_all()` creates missing tables but does not migrate existing tables. `scripts/init_db.sh` runs `upgrade_schema()` (`src/db/migrations.py`), which also adds the newer columns and indexes (for example `player_id` on `mission_participant` and `match_record`) to an existing database.
- Alembic is recommended for managing schema changes as the project evolves.
- For PostgreSQL migration, keep SQLAlchemy models portable and avoid SQLite-specific SQL in application business logic.


<br><br>


# Inside Docker, with your application stopped

#### Back up
> sqlite3 /data/campaign.db ".backup '/data/campaign.backup.db'"

#### Reset the database
> rm /data/campaign.db

#### Recreate tables using updated SQLAlchemy models
> bash /code/scripts/init_db.sh

#### Inspect the result
> bash /code/scripts/inspect_db.sh

#### Exec all seeds

> bash /code/scripts/seed_all.sh


#### Verify 

```
sqlite3 -header -box /data/campaign.db \
  "SELECT 'faction' AS entity, COUNT(*) AS total FROM faction
   UNION ALL
   SELECT 'campaign', COUNT(*) FROM campaign
   UNION ALL
   SELECT 'mission', COUNT(*) FROM mission
   UNION ALL
   SELECT 'player', COUNT(*) FROM player;"

sqlite3 -header -box /data/campaign.db \
  "SELECT
       c.name AS campaign,
       m.id AS mission_id,
       m.sequence_number,
       m.name AS mission
   FROM mission AS m
   JOIN campaign AS c ON c.id = m.campaign_id
   ORDER BY c.name, m.sequence_number, m.id;"
```

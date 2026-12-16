# DBD Project 2 – Database Integration & NoSQL

EyeTrackDB records flow from local PostgreSQL 16 into MongoDB Atlas. FastAPI reads both collections and supports CRUD on API-owned samples. See [Luca’s guide](docs/README_LUCA.md) for the HTTP contract, test evidence and live check.

```mermaid
flowchart LR
    SQL[Project 1 SQL] --> E[Read-only extraction] --> T[Transformation] --> L[Loader] --> A[(MongoDB Atlas)]
    A <--> API[FastAPI CRUD]
```

## Team and repository

| Owner | Scope | Branch |
|---|---|---|
| [Georgiana](docs/README_GEORGIANA.md) | SQL connectivity, mappings and extraction — completed and validated | `feature/georgiana-sql` |
| [Ioana](docs/README_IOANA.md) | Atlas, documents, migration and verification — completed and validated | `feature/ioana-mongodb-migration` |
| [Luca](docs/README_LUCA.md) | REST CRUD, API tests and Swagger documentation — completed and validated | `feature/luca-crud` |

```text
app/
  main.py       FastAPI entry point
  config/       shared settings
  sql/          source access and extraction
  mongodb/      Atlas connection and document definitions
  migration/    transformation, loading and orchestration
  api/          routes, validation and services
scripts/        SQL extraction, migration and verification commands
sql/            Project 1 reproduction instructions and schema and ETL scripts
tests/          offline API, extraction and migration tests
docs/           architecture, work guides and delivery plans
```

## Local setup

Use Python 3.11+ from the repository root. The stack includes FastAPI, Uvicorn, SQLAlchemy 2.x, Psycopg, PyMongo, Pydantic, pydantic-settings, python-dotenv, pytest and HTTPX for TestClient.

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pytest -q
uvicorn app.main:app --reload
```

On Windows PowerShell use `py -3.11 -m venv .venv` and `.venv\Scripts\Activate.ps1`. Open [home](http://127.0.0.1:8000/), [health](http://127.0.0.1:8000/health) or [Swagger UI](http://127.0.0.1:8000/docs). Health checks only the running process.

FastAPI and offline tests require no credentials. Optionally run `cp -n .env.example .env`. Environment variables override the file. Keep credentials and raw data out of Git.

| Setting | Purpose |
|---|---|
| `SQL_DATABASE_URL` | Read-only SQLAlchemy URL. For EyeTrackDB use the `postgresql+psycopg` dialect. |
| `MONGODB_URI` | Private Atlas `mongodb+srv` connection string |
| `MONGODB_DATABASE` | Target Atlas database |
| `APP_HOST`, `APP_PORT` | Defaults to 127.0.0.1 and 8000 when running `python -m app.main`. Use Uvicorn flags with the CLI. |
| `APP_ENV` | Environment label, defaults to development |

## GitHub workflow

For new work, start from the latest main. Substitute your branch from the table.

```sh
git switch main
git pull --ff-only origin main
git switch -c <your-branch>
# Work in your module and update your individual guide.
pytest -q
git add <your-files>
git diff --cached
git commit -m "Describe your change"
git push -u origin <your-branch>
```

Open a pull request into `main` with test evidence and contract changes. Ask the affected teammate to review before integration. Coordinate edits to settings, dependencies, main.py and shared docs in advance. Keep each change focused and never force-push.

## Implementation phases and delivery checklist

- [x] Shared skeleton, settings, root, liveness, Swagger and smoke tests
- [x] [Architecture](docs/ARCHITECTURE.md), team guides and delivery plans
- [x] 1. Implement EyeTrackDB extraction for three related tables
- [x] Verify source counts and document standalone setup below
- [x] 2. Implement document transformation, repeatable loading and read-only reconciliation
- [x] Provision Atlas and verify two live runs
- [x] 3. Implement and validate MongoDB-only CRUD against Atlas and document it in Swagger
- [ ] 4. Reproduce the workflow from a clean checkout and submit the code, required SQL scripts, [2–5 page PDF](docs/DOCUMENTATION_OUTLINE.md) and [3–5 minute video](docs/DEMO_PLAN.md)

## Extract from EyeTrackDB

### Standalone PostgreSQL 16 setup

The verified source is a separate local database named `eyetrack_project2`. No Docker or Project 1 changes are needed. Skip initialization on a populated database. Start PostgreSQL 16 and use a local setup role with database creation privileges. Set libpq variables `PGHOST`, `PGPORT` and `PGUSER` as needed, with private authentication. Obtain the two original Tobii CSVs through an authorized source. Place only these files directly in `data/`. Git intentionally ignores `data/*.csv`. Keep their original names and ordered 21-column headers.

Run from the root with the virtual environment active. Stop on any failure. The importer takes a Psycopg DSN from `DATABASE_URL` if set, so clear that override to use the same libpq settings as psql.

```sh
unset DATABASE_URL
createdb eyetrack_project2
export PGDATABASE=eyetrack_project2
psql -X -v ON_ERROR_STOP=1 -f sql/source/create_tables.sql
python -m scripts.import_csv --data-dir data
psql -X -v ON_ERROR_STOP=1 -f sql/source/03_etl_transform.sql
psql -X -v ON_ERROR_STOP=1 -c 'CALL etl.run_pipeline();'
```

Set `SQL_DATABASE_URL` privately for a reader of this database. See [Georgiana’s guide](docs/README_GEORGIANA.md) for grants. The HTTP service needs only the two MongoDB settings. Use [MongoDB health](http://127.0.0.1:8000/health/mongodb) to test them.

```sh
python -m scripts.extract_sql
# Optional private sample, up to five rows per table
python -m scripts.extract_sql --batch-size 500 --preview sql-preview.json
```

The CLI verifies read-only mode and counts processed.sessions → processed.gaze_samples (session_id) → processed.eye_measurements (sample_id). Measurements use the composite key (sample_id, eye).

## Migrate and verify

Follow [Ioana’s Atlas Free setup and document contract](docs/README_IOANA.md) for private settings, synthetic examples, sizing and retry instructions. Run with a stable SQL source.

```sh
python -m scripts.migrate_data --dry-run --batch-size 1000
python -m scripts.migrate_data
python -m scripts.verify_migration
```

Dry-run requires SQL only. Temporary SQLite storage joins batches on disk. Each gaze_samples document references sessions by session_id and embeds up to two eyes. SQL-keyed upserts preserve unrelated API documents. Repeat the last two commands to check idempotency.


## Verified dataset

Live PostgreSQL and Atlas verification completed successfully. PostgreSQL contained 2 sessions, 103870 gaze samples and 207740 eye measurements. MongoDB contained 2 sessions and 103870 gaze sample documents, with eye measurements embedded. Migration reconciliation passed with zero missing records, invalid records or count differences. A repeated migration inserted 0, updated 0 and skipped 103872 documents. The live API CRUD test passed, including HTTP 201 create, HTTP 200 reads and update, HTTP 204 delete, and HTTP 404 after deletion. The temporary API document was deleted and all migrated documents were preserved. All 62 automated tests passed.

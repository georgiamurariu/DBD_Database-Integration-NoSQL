# DBD Project 2 – Database Integration & NoSQL

**SQL extraction and Atlas migration implemented. Live verification pending.** This university assignment will move related Project 1 records into MongoDB Atlas and expose one major collection through a REST API. The goal is to preserve relationships, justify the document model and demonstrate repeatable migration and MongoDB-only CRUD.

```mermaid
flowchart LR
    SQL[Project 1 SQL] --> E[Read-only extraction] --> T[Transformation] --> L[Loader] --> A[(MongoDB Atlas)]
    A <--> API[FastAPI CRUD]
```

## Team and repository

| Owner | Scope | Branch |
|---|---|---|
| [Georgiana](docs/README_GEORGIANA.md) | SQL connectivity, mappings and extraction | `feature/georgiana-sql` |
| [Ioana](docs/README_IOANA.md) | Atlas, documents, migration and verification | `feature/ioana-mongodb-migration` |
| [Luca](docs/README_LUCA.md) | REST CRUD, API tests and Swagger documentation | `feature/luca-crud` |

```text
app/
  main.py       FastAPI entry point
  config/       shared settings
  sql/          source access and extraction
  mongodb/      Atlas connection and document definitions
  migration/    transformation, loading and orchestration
  api/          routes, validation and services
scripts/        SQL extraction, migration and verification commands
sql/            Project 1 reproduction instructions and future scripts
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

FastAPI and offline tests require no credentials. Optionally run `cp .env.example .env`. Environment variables override the file. Keep credentials and raw data out of Git.

| Setting | Purpose |
|---|---|
| `SQL_DATABASE_URL` | Read-only SQLAlchemy URL. For EyeTrackDB use the `postgresql+psycopg` dialect. |
| `MONGODB_URI` | Private Atlas `mongodb+srv` connection string |
| `MONGODB_DATABASE` | Target Atlas database |
| `APP_HOST`, `APP_PORT` | Defaults to 127.0.0.1 and 8000 when running `python -m app.main`. Use Uvicorn flags with the CLI. |
| `APP_ENV` | Environment label, defaults to development |

## GitHub workflow

Once the skeleton is on GitHub, each student starts from the latest main. Substitute your branch from the table.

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
- [ ] Verify live counts and finalize [SQL reproduction instructions](sql/README.md)
- [x] 2. Implement document transformation, repeatable loading and read-only reconciliation
- [ ] Provision Atlas and verify two live runs
- [ ] 3. Implement and test MongoDB-only CRUD and document it in Swagger
- [ ] 4. Reproduce the workflow from a clean checkout and submit the code, required SQL scripts, [2–5 page PDF](docs/DOCUMENTATION_OUTLINE.md) and [3–5 minute video](docs/DEMO_PLAN.md)

## Extract from EyeTrackDB

Use the existing PostgreSQL 17 source. Set `SQL_DATABASE_URL` privately in Project 2's .env using a reader account for `127.0.0.1:5434/eyetrackdb` (the default Project 1 endpoint). See [Georgiana's guide](docs/README_GEORGIANA.md) for permissions, URL format and the batch contract.

```sh
python -m scripts.extract_sql
# Optional private sample, up to five rows per table
python -m scripts.extract_sql --batch-size 500 --preview sql-preview.json
```

The CLI verifies read-only mode and counts processed.sessions → processed.gaze_samples (session_id) → processed.eye_measurements (sample_id). Measurements use the composite key (sample_id, eye). CRUD remains pending.

## Migrate and verify

Follow [Ioana’s Atlas Free setup and document contract](docs/README_IOANA.md) for private settings, synthetic examples, sizing and retry instructions. Run with a stable SQL source.

```sh
python -m scripts.migrate_data --dry-run --batch-size 1000
python -m scripts.migrate_data
python -m scripts.verify_migration
```

Dry-run requires SQL only. Temporary SQLite storage joins batches on disk. Each gaze_samples document references sessions by session_id and embeds up to two eyes. SQL-keyed upserts preserve unrelated API documents. Repeat the last two commands to check idempotency. Live counts remain unknown.

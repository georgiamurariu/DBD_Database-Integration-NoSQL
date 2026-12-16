# Georgiana — PostgreSQL extraction

The read-only extractor and CLI are implemented. The live read-only run counted 2 sessions, 103870 gaze samples and 207740 eye measurements. No MongoDB configuration is needed.

## Source and setup

The verified setup uses standalone PostgreSQL 16 with a separate local `eyetrack_project2` database. Follow the [schema, authorized CSV import and ETL steps](../README.md#standalone-postgresql-16-setup) once on a fresh instance. Extraction only reads processed tables.

1. From the Project 2 root, activate the environment and install dependencies as described in the [main README](../README.md).
2. If there is no local configuration, run `cp -n .env.example .env`. Set the following variable privately, replacing placeholders with a reader account. URL-encode special characters in credentials. Use the actual host and port if different.


   ```dotenv
   SQL_DATABASE_URL=postgresql+psycopg://READER:ENCODED_PASSWORD@127.0.0.1:5432/eyetrack_project2
   ```

3. The reader needs CONNECT on the database, USAGE on processed and SELECT on the three tables below. Restart the process after changing the URL because it caches the engine. Shell variables take precedence over .env.
4. Run from the repository root.

```sh
pytest -q tests/test_sql.py
python -m scripts.extract_sql
python -m scripts.extract_sql --batch-size 500 --preview sql-preview.json
```

Each run verifies read-only mode, streams all rows and prints counts including zeros. The optional JSON file contains up to five records per table keyed by qualified table name. It never overwrites an existing file. Timestamps use ISO 8601, nulls remain null and non-finite floats become strings (`nan`, `inf`, `-inf`). Treat previews as private. Only names matching `sql-preview*.json` are ignored automatically. The samples are independent and may omit related rows.

## Source mappings

Based on EyeTrackDB's `sql/create_tables.sql` and integrity migration.

| Source | Primary key | Foreign keys |
|---|---|---|
| processed.sessions | session_id | import_file_id → staging.import_files, optional device_id, participant_id and task_id → processed.devices, participants and tasks |
| processed.gaze_samples | sample_id | session_id → processed.sessions, raw_id → staging.raw_gaze_data |
| processed.eye_measurements | sample_id + eye | sample_id → processed.gaze_samples |

Each session can have many samples. Each sample has at most one L and one R measurement. Neither child rows nor optional metadata are required to emit a parent. External foreign key values are retained without reading the five external tables.

## Implementation and handoff to Ioana

- `app/config/settings.py` already supplies the optional secret. `app/sql/connection.py` provides lazy `get_engine()`, `verify_connection()` and `read_snapshot()` using Psycopg 3.
- `app/sql/models.py` describes existing columns and constraints with SQLAlchemy Core. No production DDL runs.
- `app/sql/extractor.py` runs one ordered SELECT per table in a single repeatable-read, read-only transaction. Server-side cursors limit memory. There are no joins or per-row queries.
- `scripts/extract_sql.py` handles verification, counting, preview and exit codes. A nonzero exit indicates failure. For connection failures check the server, URL and permissions. For query failures check the deployed schema.
- `tests/test_sql.py` uses mocks and disposable SQLite fixtures for offline tests. A separate temporary PostgreSQL 16 smoke run used Project 1 DDL and synthetic rows. Neither establishes real dataset counts.

Use the generator directly, independently of the CLI.

```python
from contextlib import closing
from app.sql.extractor import extract_records

with closing(extract_records(batch_size=1000)) as batches:
    for batch in batches:
        for record in batch["records"]:
            identity = tuple(record[column] for column in batch["primary_key"])
            # Use batch["table"] and identity together as the source identity.
```

Each batch is a dictionary with these fields.

| Field | Value |
|---|---|
| table | Schema-qualified source name |
| primary_key | Ordered list of key columns, e.g. `["sample_id", "eye"]` |
| foreign_keys | Local column → qualified target column, e.g. `{"sample_id": "processed.gaze_samples.sample_id"}` |
| records | Nonempty list of dictionaries using exact SQL column names and native Python int, float, bool, str, timezone-aware datetime or None |

Batches arrive in the table order above, sorted by primary key within each table. Empty tables emit no batches. Related records can span batches. Preserve both measurement key fields. Consume promptly to release the snapshot. If a SourceError interrupts iteration, discard partial counts and retry from a new snapshot.

## Live verification and demo

- [x] Implement the three mappings, read-only stream, preview and tests.
- [x] Stream all three tables from the populated standalone database.
- [x] Verified extraction against the populated standalone database. Counts were 2 sessions, 103870 gaze samples and 207740 eye measurements. Keep credentials and sensitive recordings off screen during demonstration.

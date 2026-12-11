# System architecture

One Python repository contains a batch workflow and a separately started HTTP application. The HTTP foundation and read-only SQL extractor run independently. Atlas migration and CRUD are pending.

```mermaid
flowchart LR
  S[(Project 1)] --> E[app.sql]
  E --> T[transformer] --> L[loader] --> M[(MongoDB Atlas)]
  M <--> D[API services] <--> R[Routes and Pydantic schemas] <--> C[Swagger or client]
  M --> V[Read-only verification]
  E --> V
```

## Boundaries

- `app.config` reads optional environment settings. Validate required secrets when invoking the relevant operation. Never connect during import.
- Georgiana's `app.sql` owns SQLAlchemy engine and connection lifetime, relational mappings and SELECT queries. The source remains read-only during migration.
- Ioana's `app.migration.migrate` will coordinate extraction, pure transformation and loading. Thin `scripts/` wrappers will support separate extraction, migration and verification runs.
- Ioana's `app.mongodb` owns PyMongo client lifetime, collection access, document validation and indexes. Use Atlas cloud for the target.
- Luca's `app.api` routes handle HTTP, schemas handle JSON validation and services use the agreed MongoDB collection. `app.main` registers the router under `/api`. HTTP requests never trigger migration or access SQL.

## Integration contracts

**Georgiana → Ioana.** `python -m scripts.extract_sql` verifies PostgreSQL access and counts rows. For migration call `app.sql.extractor.extract_records(batch_size=1000)` directly. One read-only repeatable-read snapshot streams processed.sessions, processed.gaze_samples and processed.eye_measurements in that order. Samples link by session_id and measurements by sample_id. Use both sample_id and eye for measurement identity.

Each batch provides `table`, `primary_key`, `foreign_keys` and `records`. Rows preserve native timestamps, nullable values and external key values. See the [SQL guide](README_GEORGIANA.md) for exact types, permissions, CLI and tests. Empty tables emit no batches. The JSON preview is for inspection only.

**Ioana → Luca.** Publish a collection accessor, sample sanitized document, BSON types, public ID conversion, required and mutable fields, references, unique constraints and deletion rules. Agree on which fields a migration rerun may overwrite after API edits.

**Verification.** Compare source keys against stored identities. Count embedded children separately from parent documents. Check references, duplicate keys and rerun behavior. Keep verification independent of HTTP.

## Open decisions

EyeTrackDB is the PostgreSQL 17 source. The live endpoint and reader credentials are still needed to verify real counts and cardinalities. Choose document boundaries based on measured child counts and query patterns. Avoid unbounded arrays. The final collection and resource path remain open.

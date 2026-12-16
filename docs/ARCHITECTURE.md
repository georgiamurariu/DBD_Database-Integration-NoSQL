# System architecture

One Python repository contains a batch workflow and a separately started HTTP application. The HTTP foundation and read-only SQL extractor run independently. Atlas migration runs explicitly. The verified source uses local PostgreSQL 16 and the target is DBDproj2.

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
- Ioana's `app.migration.migrate` coordinates extraction, disk-backed transformation and loading. Thin `scripts/` wrappers support separate extraction, migration and verification runs.
- Ioana's `app.mongodb` owns PyMongo client lifetime, collection access, document validation and indexes. Use Atlas cloud for the target.
- Luca's `app.api` routes handle HTTP, schemas handle JSON validation and services use the agreed MongoDB collection. `app.main` registers the router under `/api`. HTTP requests never trigger migration or access SQL.

## Integration contracts

**Georgiana → Ioana.** `python -m scripts.extract_sql` verifies PostgreSQL access and counts rows. For migration call `app.sql.extractor.extract_records(batch_size=1000)` directly. One read-only repeatable-read snapshot streams processed.sessions, processed.gaze_samples and processed.eye_measurements in that order. Samples link by session_id and measurements by sample_id. Use both sample_id and eye for measurement identity.

Each batch provides `table`, `primary_key`, `foreign_keys` and `records`. Rows preserve native timestamps, nullable values and external key values. See the [SQL guide](README_GEORGIANA.md) for exact types, permissions, CLI and tests. Empty tables emit no batches. The JSON preview is for inspection only.

**Ioana → Luca.** `app.mongodb.collections.get_collections()` returns sessions and gaze_samples in that order. SQL integer keys become _id and remain named, sparse unique fields. The indexed gaze_samples.session_id reference prevents unbounded session growth. Each sample embeds the bounded L/R array shared with its readers. See [exact BSON fields, Atlas setup, commands and ownership rules](README_IOANA.md).

**Migration.** The explicit CLI checks access and creates indexes. Dry-run bypasses MongoDB entirely. Temporary SQLite tables enforce parent references across the full extraction. Indexed joins assemble complete samples after the SQL snapshot closes. Memory follows batch size and disk use follows source size. Ordered bulk upserts match _id and source=EyeTrackDB, replace SQL-owned fields and retain API additions. A retry can complete partial writes without resets.

**Verification.** A separate read-only CLI reconstructs expected documents and compares all fields by SQL key, including references and embedded children. Live reconciliation passed with PostgreSQL counts of 2 sessions, 103870 samples and 207740 measurements and MongoDB counts of 2 sessions and 103870 samples. Missing=0, invalid=0 and count differences=0. The repeat load inserted 0, updated 0 and skipped 103872 documents.

## HTTP boundary

FastAPI serves synchronous handlers in its worker pool. Pydantic rejects extra keys before a service constructs a MongoDB query. Session reads use integer _id. Sample reads support both SQL integers and ObjectIds. The API checks session existence before insertion or reassignment. Sessions are read-only here, so no HTTP operation can remove a parent. External writers must maintain that relationship.

Lists use a filtered count plus an ascending _id cursor with skip and limit. Concurrent writes can change totals between queries. The existing _id and session_id indexes support lookups. A source-only count may scan the collection. No startup DDL runs.

POST /api/gaze-samples generates an ObjectId. PATCH and DELETE match both _id and source=API in the write itself. A subsequent lookup distinguishes missing from protected records when the write misses. Migration upserts use integer keys and source=EyeTrackDB. Live API integration passed against Atlas. Create returned 201, reads and update returned 200, delete returned 204 and the deleted sample returned 404. The temporary API document was deleted and migrated data was preserved. The lazy client closes on shutdown. Only /health/mongodb pings Atlas for health monitoring.

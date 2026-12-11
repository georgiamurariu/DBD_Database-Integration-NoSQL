# System architecture

One Python repository contains a batch workflow and a separately started HTTP application. Only the HTTP foundation runs today.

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
- Georgiana's `app.sql` owns SQLAlchemy engine and session lifetime, relational mappings and SELECT queries. The source remains read-only during migration.
- Ioana's `app.migration.migrate` will coordinate extraction, pure transformation and loading. Thin `scripts/` wrappers will support separate extraction, migration and verification runs.
- Ioana's `app.mongodb` owns PyMongo client lifetime, collection access, document validation and indexes. Use Atlas cloud for the target.
- Luca's `app.api` routes handle HTTP, schemas handle JSON validation and services use the agreed MongoDB collection. `app.main` registers the router under `/api`. HTTP requests never trigger migration or access SQL.

## Proposed handoffs

**Georgiana → Ioana.** Agree on batches carrying a schema-qualified source identifier, records, primary key values and foreign key relationships including target tables and keys. Decide how to represent nulls, composite keys, timestamps and decimals using approved sample rows. No fixed payload format yet.

**Ioana → Luca.** Publish a collection accessor, sample sanitized document, BSON types, public ID conversion, required and mutable fields, references, unique constraints and deletion rules. Agree on which fields a migration rerun may overwrite after API edits.

**Verification.** Compare source keys against stored identities. Count embedded children separately from parent documents. Check references, duplicate keys and rerun behavior. Keep verification independent of HTTP.

## Open decisions

The neighboring EyeTrackDB files indicate PostgreSQL 17 and Psycopg. Confirm the submitted Project 1 revision, current DDL, populated source, access details, table scope, cardinalities and safe sample data. Keep SQL configurable until confirmed. Choose document boundaries based on query patterns and measured child counts. Avoid unbounded arrays. The final collection and resource path remain open.

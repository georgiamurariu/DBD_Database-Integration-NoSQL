# Ioana — MongoDB Atlas and migration

**All implementation tasks are NOT STARTED.** Own the cloud target, document design and repeatable SQL-to-Atlas migration.

## Files and implementation checklist

- [ ] Obtain Georgiana's DDL, cardinalities and sanitized extraction sample with source identifiers, rows, primary keys and foreign key targets. Agree on nulls, timestamps, precision and missing parents.
- [ ] Create an Atlas project and cloud cluster manually. Restrict network access to approved addresses and create least-privilege database users. Store the TLS-enabled Atlas URI and database name privately in `.env`.
- [ ] Implement `get_database()` in `app/mongodb/connection.py`. Check settings on demand, test connectivity explicitly and close the PyMongo client when finished.
- [ ] Review Luca's expected reads and updates. Embed bounded children read and updated with their parent. Reference shared, independently updated or high-volume children. Document any duplicated fields and how they stay consistent.
- [ ] Define BSON types and document validation in `app/mongodb/schemas.py`. In `app/mongodb/collections.py` initialize the Atlas database, collections and unique indexes during explicit setup.
- [ ] Implement `transform_records()` in `app/migration/transformer.py`. Preserve stable identities, convert unsupported SQL types explicitly and report unresolved relationships.
- [ ] Implement `load_documents()` in `app/migration/loader.py`. Upsert on a unique stable source identity. Rebuild or deduplicate embedded children by key. Agree with Luca on ownership of edited fields before reruns.
- [ ] Implement `run_migration()` in `app/migration/migrate.py` and invoke it from `scripts/migrate_data.py`. Surface partial failures and document how to retry.
- [ ] In `scripts/verify_migration.py` reconcile source keys, parent and child totals, sampled values, duplicates and dangling references. Fail on mismatches.
- [ ] In `tests/test_migration.py` test conversions, empty batches, missing parents, duplicate inputs and interrupted retries. Run twice against an isolated Atlas test database and compare identities and values.

## Definition of done and handoff

- [ ] Luca receives a collection accessor, sanitized document, ID conversion rules, field types, indexes, validation constraints and update/delete semantics.
- [ ] Verification passes after two identical runs without extra documents or children. Record actual commands and evidence in this guide.

## Demonstration

Explain one embedding or reference choice. Trace one source key into Atlas, show verification and compare the second run with the first. Keep access settings off screen.

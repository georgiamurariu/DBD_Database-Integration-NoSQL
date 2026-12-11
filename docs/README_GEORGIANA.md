# Georgiana — SQL connection and extraction

**All implementation tasks are NOT STARTED.** Own the read-only path from Project 1 to Ioana's transformer.

## Files and implementation checklist

- [ ] In `sql/` record the submitted Project 1 revision and reproduce it using the [setup checklist](../sql/README.md). Compare CREATE TABLE statements and migrations with the live database catalog.
- [ ] Trace primary and foreign keys in the ER diagram and DDL. If EyeTrackDB is confirmed, evaluate `processed.sessions` → `processed.gaze_samples` → `processed.eye_measurements` via `session_id` and `sample_id`. Check actual row counts before choosing three tables.
- [ ] In `app/sql/connection.py` implement `get_engine()` using Settings and the confirmed SQLAlchemy driver. Require a SELECT-only account. Implement `get_session()` with bounded lifetime and cleanup on failure.
- [ ] In `app/sql/models.py` map the selected tables including schema names, nullable columns, key types and constraints. Avoid creating or altering source tables.
- [ ] Agree with Ioana on a small sanitized fixture before coding `extract_records()` in `app/sql/extractor.py`. Return source table identity, records, primary key values and foreign key targets. Preserve nulls and original precision. Avoid flattening joins that duplicate parent records.
- [ ] In `scripts/extract_sql.py` implement `main()` to report counts and sanitized errors. Return nonzero on failure. Keep credentials and raw rows out of logs.
- [ ] In `tests/test_sql.py` cover missing configuration, connection failure, empty results, key preservation, nullable relationships and session cleanup. Compare extraction counts to independent SELECT counts on an approved test source.

## Definition of done

- [ ] A teammate can reproduce the source and run `python -m scripts.extract_sql` using read-only access.
- [ ] `pytest tests/test_sql.py` passes with meaningful extraction tests. Ioana confirms the fixture and batch format.
- [ ] Update this guide with actual commands, selected relationships and known limitations.

## Demonstration

Show the source schema, explain the two key relationships and show how extracted counts and one sanitized key chain match SQL. Hide the connection string.

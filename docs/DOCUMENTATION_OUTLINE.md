# Final PDF outline — four pages

Target 2–5 pages. Use the verified evidence below and remove secrets and identifying data from screenshots.

## Page 1 — Architecture and source

- State the assignment goal and team roles. Adapt the architecture diagram to the delivered workflow.
- Explain the Python backend, SQLAlchemy driver, FastAPI, Pydantic and PyMongo.
- Show a compact Project 1 diagram with three selected tables, primary keys and foreign keys. Describe the standalone PostgreSQL 16 schema, authorized CSV import, ETL call and read-only extraction.

## Page 2 — Atlas and document model

- Describe the cloud setup without credentials. Map source keys to document IDs.
- Insert one or two real anonymized BSON/JSON examples. Explain embedding versus references using measured cardinality and API access patterns.
- Explain indexes, validation and the trade-offs of denormalization.

## Page 3 — Migration and evidence

- Trace a record through extraction, type conversion and loading.
- Document retry behavior and how reruns avoid duplicates.
- Report 2 sessions + 103870 samples = 103872 documents. All 207740 measurements are embedded. Reconciliation found zero missing or invalid records and zero count differences. The repeat load skipped 103872 with no inserts or updates.

## Page 4 — REST API and evaluation

- Include compact verified CRUD request and response examples with methods, paths, bodies and HTTP codes. Include one error case.
- Use [Luca’s verification log](README_LUCA.md#verification). Report 62 passing automated tests and successful live Atlas CRUD. Include HTTP statuses, final 404 and unchanged before/after migrated counts.
- Discuss observed challenges, limitations and possible improvements. Link to the repository and video.

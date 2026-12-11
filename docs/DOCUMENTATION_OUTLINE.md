# Final PDF outline — four pages

Target 2–5 pages. Replace prompts with verified evidence after implementation. Remove secrets and identifying data from screenshots.

## Page 1 — Architecture and source

- State the assignment goal and team roles. Adapt the architecture diagram to the delivered workflow.
- Explain the Python backend, SQLAlchemy driver, FastAPI, Pydantic and PyMongo.
- Show a compact Project 1 diagram with three selected tables, primary keys and foreign keys. Describe read-only extraction and reproduction steps.

## Page 2 — Atlas and document model

- Describe the cloud setup without credentials. Map source keys to document IDs.
- Insert one or two real anonymized BSON/JSON examples. Explain embedding versus references using measured cardinality and API access patterns.
- Explain indexes, validation and the trade-offs of denormalization.

## Page 3 — Migration and evidence

- Trace a record through extraction, type conversion and loading.
- Document retry behavior and how reruns avoid duplicates.
- Insert measured source, target and embedded counts, relationship checks and second-run results. Explain differences.

## Page 4 — REST API and evaluation

- Include compact verified CRUD request and response examples with methods, paths, bodies and HTTP codes. Include one error case.
- Summarize actual automated tests and show evidence that CRUD affects Atlas only.
- Discuss observed challenges, limitations and possible improvements. Link to the repository and video.

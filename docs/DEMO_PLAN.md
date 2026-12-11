# Four-minute demonstration plan

Record after implementation. The migration and extraction commands below are placeholders. Rehearse on approved sample data, pre-open Atlas and Swagger, hide credentials and use a disposable CRUD record.

| Time | Presenter | Action |
|---|---|---|
| 0:00–0:20 | Georgiana | Introduce the workflow and show the three related SQL tables. |
| 0:20–1:10 | Georgiana | Show read-only connectivity and run `python -m scripts.extract_sql`. Compare counts and trace a primary key to its children. |
| 1:10–1:40 | Ioana | Show the Atlas collection design. Explain one embedding or reference decision. |
| 1:40–2:30 | Ioana | Run `python -m scripts.migrate_data` and `python -m scripts.verify_migration`. Locate the same source identity in Atlas and show measured rerun evidence. |
| 2:30–3:35 | Luca | Use `/docs` to POST, list, GET by ID, update and retrieve again. Show the persisted change in Atlas. |
| 3:35–4:00 | Luca | DELETE the disposable record, confirm 404 on GET and summarize test results. |

Start `uvicorn app.main:app --reload` before recording. Run `pytest -q` beforehand. If the full migration is slow, label any prerecorded segment and show its real output. Keep the final video between three and five minutes.

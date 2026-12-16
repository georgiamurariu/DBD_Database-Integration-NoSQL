# Four-minute demonstration

Before recording, run `pytest -q` and [the live check](README_LUCA.md#verification). Confirm Atlas access first. Prepare the [example bodies](README_LUCA.md#swagger-walkthrough) and an authorized, anonymized view of the data. Hide credentials, hostnames, participant information and CSV filenames. If verification takes longer than the slot, label a prerecorded run and show its real output.

| Time | Presenter | On screen and narration |
|---|---|---|
| 0:00–0:25 | Georgiana | Show standalone PostgreSQL 16, database eyetrack_project2 and the three processed tables. Explain the SQLAlchemy reader and read-only snapshot. |
| 0:25–1:00 | Georgiana | Run `python -m scripts.extract_sql`. Follow session_id to gaze_samples and sample_id to eye_measurements. Point out counts of 2, 103870 and 207740. |
| 1:00–1:35 | Ioana | Open DBDproj2 in Atlas. Show sessions and gaze_samples. Expand eye_measurements. Explain why two eyes fit inside a sample while a session references many samples through session_id. |
| 1:35–2:05 | Ioana | Run `python -m scripts.verify_migration`. Show PASS and zero differences. Explain upserts by integer ID and source. Show recorded repeat results of 0 inserted, 0 updated and 103872 skipped. |
| 2:05–2:35 | Luca | Start `uvicorn app.main:app --reload`. Visit http://127.0.0.1:8000/docs. Execute GET /health/mongodb, then GET /api/sessions. Copy a session_id. |
| 2:35–2:55 | Luca | List /api/gaze-samples with limit 5, offset 0 and source EyeTrackDB. GET one integer ID. Explain total, the 100-item cap and read-only ownership. |
| 2:55–3:20 | Luca | POST a synthetic sample for the copied session. Show 201 and source API. Copy its 24-character _id and GET it. |
| 3:20–3:45 | Luca | PATCH device_timestamp and GET again. Explain that only supplied fields change. Demonstrate 422 with duplicate L entries. |
| 3:45–4:00 | Luca | DELETE only the copied ObjectId. Show 204 and repeat GET for 404. Explain how the write filter protects migrated data. |

If interrupted after creation, retain the returned ObjectId, confirm source API and delete only that demo sample. Never reset a collection for filming.

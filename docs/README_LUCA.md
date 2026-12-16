# Luca — MongoDB REST API

Luca owns the HTTP contract, CRUD, validation, error mapping, tests and Swagger demonstration. The API reads Atlas directly. It never queries PostgreSQL or launches migration.

## Setup

From the repository root with Python 3.11+ and the [project environment](../README.md#local-setup) installed, keep `MONGODB_URI` and `MONGODB_DATABASE=eyetrack_project2` in the private .env or shell. Use the Atlas driver URI, TLS, a database user with read/write access and the current allowed IP. See [Ioana’s setup](README_IOANA.md). Never display .env during a demo.

```sh
source .venv/bin/activate
pytest -q
uvicorn app.main:app --reload
```

Open [Swagger UI](http://127.0.0.1:8000/docs). The root, process health and documentation work without credentials. A missing MongoDB configuration or failed connection gives 503 on database routes.

## Request path

- `app/main.py` registers the /api router and separate MongoDB health route. Lifespan closes Ioana’s cached client on shutdown.
- `app/api/routes.py` validates paths and query parameters, selects response models and maps errors to safe HTTP responses.
- `app/api/schemas.py` defines EyeMeasurementInput, GazeSampleCreate and GazeSampleUpdate. GazeSampleResponse converts ObjectIds. SessionResponse preserves nullable references and timestamps. Both list models wrap typed items with total, limit and offset.
- `app/api/services.py` calls get_collections() for sessions and gaze_samples. Synchronous PyMongo runs in FastAPI’s synchronous handlers. Health delegates to verify_connection().
- `tests/test_api.py` uses TestClient with isolated collection mocks. `scripts/check_api_live.py` is a separate, explicitly invoked Atlas check.

## Endpoints

| Method | Path | Success | Purpose |
|---|---|---|---|
| GET | / | 200 | Project and docs link |
| GET | /health | 200 | Process liveness |
| GET | /health/mongodb | 200 | Atlas ping |
| GET | /api/sessions | 200 | Page of sessions |
| GET | /api/sessions/{id} | 200 | Session by integer ID |
| POST | /api/gaze-samples | 201 | Insert and return one API document |
| GET | /api/gaze-samples | 200 | Filtered page |
| GET | /api/gaze-samples/{id} | 200 | Read either ID type |
| PATCH | /api/gaze-samples/{id} | 200 | Return the updated API document |
| DELETE | /api/gaze-samples/{id} | 204 | Delete one API document, empty response |

404 means a missing sample or session, including an unknown session reference. 409 means a duplicate key or protected document. 422 covers malformed identifiers, invalid bodies and query bounds. 503 hides database exceptions. For example, a deleted sample returns `{"detail":"Gaze sample not found"}`.

Both lists accept limit (1–100, default 20) and offset (nonnegative, default 0). Samples also accept session_id and source (API or EyeTrackDB). Example: `/api/gaze-samples?source=EyeTrackDB&limit=5&offset=0`. MongoDB sorts by ascending _id and applies skip and limit before Python builds the list. Total counts all matching documents. An empty page can have a nonzero total. The count and page are separate reads.

## Why two identifier types?

Migrated samples retain a positive SQL BIGINT as numeric _id, sample_id and the embedded sample_id. API samples use a generated BSON ObjectId exposed as 24 hexadecimal characters. A 24-digit value is also an ObjectId because it exceeds the length of a signed BIGINT. Copy the complete string without quotes into Swagger’s path field.

POST checks the session, sets source=API and omits SQL-only sample_id and raw_id. A null sample_id would still enter the sparse unique index. Clients cannot supply _id, source, SQL keys, unknown fields or MongoDB operators. Migration refreshes SQL measurements, so every EyeTrackDB document is read-only over HTTP. PATCH uses find_one_and_update with $set and returns the post-update document. DELETE uses delete_one. Both writes match _id and source=API together. A failed match triggers a lookup to distinguish 404 from 409.

System and device timestamps retain signed 64-bit integer units as JSON numbers. Use a client such as Python for exact integers above JavaScript’s safe range. Callback timestamps accept zoned ISO date-times with T and normalize to UTC with six fractional digits. Timestamps may be null. Measurements accept finite numbers and nullable booleans. Each array holds zero to two distinct eyes, L then R after sorting. No coordinate range is imposed.

## Swagger walkthrough

Select **Try it out**, fill in the fields and choose **Execute** for each step. These examples are synthetic.

1. Ping MongoDB and list sessions. Replace 7 below with a returned session_id. List five migrated samples and GET one integer _id.
2. POST the following body. Only session_id is required.

```json
{
  "session_id": 7,
  "system_timestamp": 123456,
  "device_timestamp": 42,
  "callback_timestamp": "2026-01-01T00:00:00Z",
  "eye_measurements": [{"eye": "L", "gaze_x": 0.125, "gaze_valid": true}]
}
```

Example 201 response

```json
{
  "_id": "674abc1234567890abcdef12",
  "source": "API",
  "session_id": 7,
  "system_timestamp": 123456,
  "device_timestamp": 42,
  "callback_timestamp": "2026-01-01T00:00:00.000000+00:00",
  "eye_measurements": [{
    "eye": "L", "gaze_x": 0.125, "gaze_y": null, "gaze_valid": true,
    "pupil_diameter": null, "pupil_valid": null, "gaze_origin_valid": null,
    "gaze_origin_x": null, "gaze_origin_y": null, "gaze_origin_z": null
  }]
}
```

3. Copy the actual returned _id. GET it and check source=API.
4. PATCH the same ID with the body below. GET again to confirm persistence.

```json
{"device_timestamp": 43, "callback_timestamp": null}
```

Omitted fields stay unchanged. A supplied session_id must exist and cannot be null. Supplying eye_measurements replaces the array. Use [] to clear it. An empty PATCH or `{"eye_measurements":[{"eye":"L"},{"eye":"L"}]}` returns 422.

5. DELETE only your new ObjectId. Expect 204, then GET for 404. See the [timed team demo](DEMO_PLAN.md).

## Verification

- [x] Implement all routes, ownership filters, validation and client shutdown.
- [x] Run `pytest -q` with 62 passing tests across API, extraction and migration. Starlette issued one TestClient/httpx deprecation warning. The API suite checks write filters, partial updates, serialization, validation, missing records and simulated outages.
- [x] Start Uvicorn and confirm HTTP 200 on /health, /docs and /openapi.json.
- [x] Recheck SQL extraction with 2 sessions, 103870 samples and 207740 measurements.
- [x] Live Atlas CRUD and migration reconciliation passed. Atlas ping returned `{'ok': 1}` and MongoDB health returned HTTP 200. Listing and retrieving sessions and gaze samples returned HTTP 200. Create returned HTTP 201, retrieve and update returned HTTP 200, delete returned HTTP 204, and retrieving the deleted sample returned HTTP 404. The live API integration test passed.
- [x] Final counts matched PostgreSQL and MongoDB. PostgreSQL sessions=2, gaze_samples=103870 and eye_measurements=207740. MongoDB sessions=2 and gaze_samples=103870. Reconciliation found 0 missing records, 0 invalid records and 0 count differences. The temporary API document was deleted. Original migrated documents were preserved.
- [x] All 62 automated tests passed. Uvicorn startup and Swagger/OpenAPI checks passed. The TestClient run emitted one Starlette/HTTPX deprecation warning.

To repeat the live check from the project root, ensure the current public IP is in the Atlas IP Access List and avoid concurrent writes during reconciliation.

```sh
python -m scripts.check_api_live
python -m scripts.verify_migration
```

The first command runs FastAPI in process against real MongoDB. It checks health, the database name, counts, session and sample reads before inserting one API sample marked by a unique nanosecond timestamp and synthetic device timestamp. It reads, updates, re-reads, deletes and checks 404. A finally block checks for a leftover by marker and deletes only a matching API ObjectId. It compares overall totals and requires 2 migrated sessions and 103870 migrated samples before and after. If connectivity fails during cleanup, verify the temporary record manually before retrying. The second command compares SQL and MongoDB read-only. Neither command starts migration.

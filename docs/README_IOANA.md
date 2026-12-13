# Ioana — EyeTrackDB to MongoDB Atlas

The migration, read-only audit and offline tests are implemented. Live EyeTrackDB access, Atlas connectivity, dataset size and a verified second cloud run remain pending. No migration runs at HTTP startup.

## Configure a private target

1. Follow [MongoDB's free cluster guide](https://www.mongodb.com/docs/atlas/tutorial/deploy-free-tier-cluster/). Create an Atlas project, choose **Free (M0)** and a supported region. Check that the selected tier is free before creating it. Confirm capacity and permission to upload the recordings before loading.
2. Under Database Access create a database user with readWrite on the chosen database only. Under Network Access allow your current public IP. Use Connect → Drivers → Python and copy the Atlas SRV URI. Keep TLS enabled. Use a separate read-only account for standalone audits if desired.
3. Activate the environment from the [root guide](../README.md). Run `cp -n .env.example .env` and replace the placeholders privately. Percent-encode special characters in credentials. Use the existing [PostgreSQL reader](README_GEORGIANA.md). Never commit the file or print the URI.

```dotenv
SQL_DATABASE_URL=postgresql+psycopg://READER:ENCODED_PASSWORD@127.0.0.1:5434/eyetrackdb
MONGODB_URI=mongodb+srv://USER:ENCODED_PASSWORD@CLUSTER.mongodb.net/?retryWrites=true&w=majority
MONGODB_DATABASE=eyetrack_project2
```

## Run from the repository root

```sh
pytest -q
python -m scripts.migrate_data --dry-run --batch-size 1000
python -m scripts.migrate_data
python -m scripts.verify_migration
python -m scripts.migrate_data
python -m scripts.verify_migration --batch-size 1000
```

Dry-run needs only SQL and performs the complete transformation without opening MongoDB. Use a stable source and pause concurrent target edits during reconciliation. Record the three SQL counts, transformed and loaded counts, collection totals and both PASS results. An unchanged second run should report zero inserts and updates. Skipped means matched and unchanged. Failures exit nonzero. The first invalid source record aborts staging. On write failure even the failing batch may be partially applied. Counts cover completed batches only. Correct conflicts or connectivity and retry the whole command.

## Stored documents

Synthetic examples only. Each object below belongs to the collection named above it.

**sessions**

```json
{
  "_id": 7, "source": "EyeTrackDB", "session_id": 7, "import_file_id": 2,
  "device_id": null, "participant_id": null, "task_id": null,
  "started_at": "2026-01-01T00:00:00.123456+00:00", "ended_at": null
}
```

**gaze_samples**

```json
{
  "_id": 9, "source": "EyeTrackDB", "sample_id": 9, "session_id": 7,
  "raw_id": 3, "system_timestamp": 123456, "device_timestamp": null,
  "callback_timestamp": null,
  "eye_measurements": [
    {
      "sample_id": 9, "eye": "L", "gaze_x": 0.125, "gaze_y": null,
      "gaze_valid": false, "pupil_diameter": null, "pupil_valid": null,
      "gaze_origin_valid": null, "gaze_origin_x": null,
      "gaze_origin_y": null, "gaze_origin_z": null
    }
  ]
}
```

All mapped columns are present. SQL NULL becomes BSON null. BIGINT uses BSON integers without floating-point conversion. Doubles and booleans retain their native types. Zoned timestamps use fixed-width UTC ISO strings to retain microseconds beyond BSON Date's millisecond precision. System and device timestamps retain their original integer units. See [typed shapes](../app/mongodb/schemas.py).

Sessions can grow beyond MongoDB's document limit if all samples are embedded. Each sample instead references a session by session_id. Its bounded eye_measurements array contains zero to two entries in L then R order, unique by (sample_id, eye). A missing side has no entry. No third collection is needed.

## Processing and recovery

Georgiana's parent-first batches populate a private temporary SQLite file. Plan local space for the full BSON snapshot and indexes on trusted storage. SQL primary and foreign keys for these three tables reject duplicates and orphans across batches. External IDs remain values. The extractor finishes before publication. Indexed joins assemble both eyes for each sample and fetch at most one output batch at a time. Temporary storage is removed on normal exit and handled exceptions.

Ordered bulk upserts match integer _id plus source. MongoDB enforces unique _id, sparse unique sessions.session_id and gaze_samples.sample_id, and indexes gaze_samples.session_id for lookups. A conflicting API identity fails the write. Reruns refresh SQL fields and replace the complete eye array, retaining unrelated top-level fields. The loader never deletes documents. Removed SQL parents or samples require manual review.

Verification reads a fresh snapshot and queries by SQL identifiers in batches. It checks every expected field, including eye order, keys and values. Matching each validated sample reference and every session identity establishes that the referenced sessions exist. Source-tagged totals detect stale documents. Unrelated API records only affect overall totals.

## Luca's handoff

```python
from app.mongodb.collections import get_collections
from app.mongodb.connection import close_client

sessions, gaze_samples = get_collections()
# Call close_client() at process shutdown after all requests finish.
```

Keep migrated IDs, source, references and SQL fields read-only for durable edits. Store API annotations in separate top-level fields. Use generated ObjectIds for new API documents, omit the reserved source tag and unused SQL identity fields (even null participates in a sparse unique index). Preserve valid session references and prevent deletion of referenced sessions. Parse migrated IDs as integers, distinguish ObjectIds explicitly and serialize large integers as decimal strings for clients with limited numeric precision. HTTP validation, routes and CRUD behavior remain Luca's work.

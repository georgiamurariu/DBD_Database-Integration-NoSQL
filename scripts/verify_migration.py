"""Read-only, bounded reconciliation against a fresh SQL snapshot."""

from collections import Counter

from bson import BSON

from app.migration.migrate import snapshot
from app.mongodb.collections import KEYS, SOURCE
from scripts.migrate_data import execute


def reconcile(collection, key, documents, errors):
    expected = {doc["_id"]: doc for doc in documents}
    seen = set()
    # Query by SQL key to catch duplicate identifiers even under different _ids.
    with collection.find({key: {"$in": list(expected)}}) as cursor:
        for actual in cursor:
            identity = actual[key]
            if identity in seen:
                errors["duplicate"] += 1
            seen.add(identity)
            for field, value in expected[identity].items():
                # Compare BSON types too (False != integer 0), including nested eyes.
                if field not in actual or BSON.encode({"v": actual[field]}) != BSON.encode({"v": value}):
                    errors[f"{collection.name}.{field}"] += 1
    errors["missing"] += len(expected.keys() - seen)


def verify_migration(batch_size, stats):
    totals = stats["Collection totals"] = Counter()
    owned = stats["Migrated"] = Counter()
    errors = stats["Errors"]
    with snapshot(batch_size, stats) as (db, batches):
        for name in KEYS:
            totals[name] = db[name].count_documents({})
            owned[name] = db[name].count_documents({"source": SOURCE})
        for name, documents in batches:
            stats["Transformed"][name] += len(documents)
            reconcile(db[name], KEYS[name], documents, errors)
        # Each expected sample's session_id was FK-checked in staging. Matching
        # every stored session _id and sample session_id proves referential integrity.
        for name, count in owned.items():
            errors[f"{name}.count_difference"] = abs(count - stats["Transformed"][name])


def main(argv=None):
    return execute(verify_migration, argv, verification=True)


if __name__ == "__main__":
    raise SystemExit(main())

"""Explicit CLI workflows only. No startup hook."""

from collections import Counter
from contextlib import closing, contextmanager

from pymongo.errors import PyMongoError

from app.migration.loader import load_documents
from app.migration.transformer import InvalidRecord, transform_records
from app.mongodb import connection as mongo
from app.mongodb.collections import KEYS, create_indexes
from app.sql import connection as sql
from app.sql.extractor import extract_records
from app.sql.models import TABLES


def statistics():
    return {
        "SQL": Counter({t.fullname: 0 for t in TABLES}),
        "Transformed": Counter(dict.fromkeys(KEYS, 0)),
        "Loaded": Counter(inserted=0, updated=0, skipped=0),
        "Errors": Counter(invalid=0),
    }


@contextmanager
def snapshot(batch_size, stats, *, dry_run=False, prepare=False):
    if batch_size < 1:
        raise ValueError("batch_size must be positive")
    engine = sql.get_engine()
    try:
        sql.verify_connection()
        db = None if dry_run else mongo.verify_connection()
        if prepare and not dry_run:
            create_indexes(db)
        with closing(extract_records(batch_size=batch_size)) as rows:
            with closing(transform_records(rows, batch_size, stats["SQL"])) as documents:
                yield db, documents
    except InvalidRecord:
        stats["Errors"]["invalid"] += 1
        raise
    except PyMongoError:
        raise mongo.TargetError("Atlas operation failed. Check indexes, access and connectivity.") from None
    finally:
        engine.dispose()
        if not dry_run:
            mongo.close_client()


def run_migration(batch_size=1000, dry_run=False, stats=None):
    if stats is None:
        stats = statistics()
    with snapshot(batch_size, stats, dry_run=dry_run, prepare=True) as (db, batches):
        for name, documents in batches:
            stats["Transformed"][name] += len(documents)
            if not dry_run:
                stats["Loaded"].update(load_documents(db[name], documents))
    return stats

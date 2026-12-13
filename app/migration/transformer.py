"""Stage one read-only snapshot on temporary local disk before publishing."""

import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from tempfile import TemporaryDirectory

from bson import BSON

from app.mongodb.collections import SAMPLES, SESSIONS, SOURCE
from app.sql.models import TABLES, sessions, gaze_samples, eye_measurements


class InvalidRecord(ValueError):
    pass


# SQL identifiers are bound parameters. Parent-first order comes from extract_records.
INSERT = {
    sessions.fullname: "INSERT INTO sessions VALUES (:session_id, :payload)",
    gaze_samples.fullname: "INSERT INTO samples VALUES (:sample_id, :session_id, :payload)",
    eye_measurements.fullname: "INSERT INTO eyes VALUES (:sample_id, :eye, :payload)",
}
TABLE = {table.fullname: table for table in TABLES}


def _encode(table, row):
    doc = {}
    for column in table.columns:
        value = row[column.name]
        if value is None and column.nullable:
            doc[column.name] = None
            continue
        if type(value) is not column.type.python_type:
            raise InvalidRecord(f"Invalid {table.fullname}.{column.name}")
        if isinstance(value, datetime):
            if value.utcoffset() is None:
                raise InvalidRecord("Expected timezone-aware timestamp")
            value = value.astimezone(timezone.utc).isoformat(timespec="microseconds")
        doc[column.name] = value
    if table is eye_measurements:
        if doc["eye"] not in ("L", "R"):
            raise InvalidRecord("Invalid eye identifier")
    else:
        doc.update(_id=doc[table.primary_key.columns.keys()[0]], source=SOURCE)
    return BSON.encode(doc)


def transform_records(batches, batch_size=1000, counts=None):
    """Yield (collection, complete documents). Reject broken snapshots before loading."""
    if batch_size < 1:
        raise ValueError("batch_size must be positive")
    with TemporaryDirectory() as folder, closing(sqlite3.connect(f"{folder}/stage.db")) as db:
        db.executescript("""
            PRAGMA foreign_keys=ON;
            CREATE TABLE sessions(id INTEGER PRIMARY KEY, payload BLOB);
            CREATE TABLE samples(id INTEGER PRIMARY KEY, parent INTEGER REFERENCES sessions, payload BLOB);
            CREATE TABLE eyes(parent INTEGER REFERENCES samples, side TEXT, payload BLOB,
                              PRIMARY KEY(parent, side)) WITHOUT ROWID;
        """)
        for batch in batches:
            name = batch["table"]
            if name not in TABLE:
                raise InvalidRecord("Unknown source table")
            for row in batch["records"]:
                if counts is not None:
                    counts[name] += 1
                try:
                    db.execute(INSERT[name], {**row, "payload": _encode(TABLE[name], row)})
                except sqlite3.IntegrityError:
                    raise InvalidRecord(f"Duplicate key or missing parent in {name}") from None
                except (KeyError, OverflowError, TypeError):
                    raise InvalidRecord(f"Invalid or missing column in {name}") from None
        db.commit()
        queries = {
            SESSIONS: "SELECT payload FROM sessions ORDER BY id",
            SAMPLES: """
                SELECT s.payload, l.payload, r.payload FROM samples s
                LEFT JOIN eyes l ON l.parent=s.id AND l.side='L'
                LEFT JOIN eyes r ON r.parent=s.id AND r.side='R'
                ORDER BY s.id
            """,
        }
        for collection, query in queries.items():
            cursor = db.execute(query)
            while rows := cursor.fetchmany(batch_size):
                documents = []
                for payload, *eyes in rows:
                    doc = BSON(payload).decode()
                    if collection == SAMPLES:
                        doc["eye_measurements"] = [BSON(e).decode() for e in eyes if e]
                    documents.append(doc)
                yield collection, documents

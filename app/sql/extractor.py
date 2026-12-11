"""Stream native Python rows in parent-first, primary-key order."""

from collections.abc import Iterator

from sqlalchemy import select

from app.sql.connection import read_snapshot
from app.sql.models import TABLES


def extract_records(batch_size: int = 1000) -> Iterator[dict]:
    """Yield table, primary_key, foreign_keys and records for each nonempty batch.

    Key metadata names columns. Values remain in each record. Consume or close
    the generator promptly to release its read-only transaction.
    """
    if batch_size < 1:
        raise ValueError("batch_size must be positive")
    with read_snapshot() as conn:
        for table in TABLES:
            query = select(table).order_by(*table.primary_key.columns)
            with conn.execute(query.execution_options(yield_per=batch_size)) as result:
                for rows in result.mappings().partitions(batch_size):
                    yield {
                        "table": table.fullname,
                        "primary_key": table.primary_key.columns.keys(),
                        "foreign_keys": {
                            fk.parent.name: fk.target_fullname for fk in table.foreign_keys
                        },
                        "records": [dict(row) for row in rows],
                    }

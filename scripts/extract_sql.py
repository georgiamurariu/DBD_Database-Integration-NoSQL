"""Run with python -m scripts.extract_sql. Preview files may contain private data."""

import argparse
import json
import math
import sys
from datetime import datetime
from pathlib import Path

from app.sql.connection import SourceError, verify_connection
from app.sql.extractor import extract_records
from app.sql.models import TABLES


def preview_value(value):
    """Keep JSON strict even for non-finite PostgreSQL doubles."""
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, float) and not math.isfinite(value):
        return str(value)
    return value


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--batch-size", type=int, default=1000)
    parser.add_argument("--preview", type=Path, help="New JSON file, first five rows per table")
    args = parser.parse_args()
    if args.batch_size < 1:
        parser.error("--batch-size must be positive")

    counts = {table.fullname: 0 for table in TABLES}
    preview = {name: [] for name in counts}
    try:
        verify_connection()
        print("PostgreSQL read-only connection verified.")
        for batch in extract_records(args.batch_size):
            name = batch["table"]
            rows = batch["records"]
            counts[name] += len(rows)
            if args.preview:
                sample = preview[name]
                for row in rows[:5 - len(sample)]:
                    sample.append({key: preview_value(val) for key, val in row.items()})
        for name, count in counts.items():
            print(f"{name}: {count}")
        if args.preview:
            with args.preview.open("x", encoding="utf-8") as output:
                json.dump(preview, output, indent=2, allow_nan=False)
    except SourceError as exc:
        print(exc, file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"Cannot write preview: {exc.strerror}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Run from the repository root with python -m scripts.migrate_data."""

import argparse
import sys

from app.migration.migrate import run_migration, statistics
from app.migration.transformer import InvalidRecord
from app.mongodb.connection import TargetError
from app.sql.connection import SourceError


def execute(operation, argv=None, *, verification=False):
    parser = argparse.ArgumentParser()
    parser.add_argument("--batch-size", type=int, default=1000)
    if not verification:
        parser.add_argument("--dry-run", action="store_true", help="Validate SQL without MongoDB")
    args = parser.parse_args(argv)
    if args.batch_size < 1:
        parser.error("--batch-size must be positive")
    stats = statistics()
    if verification:
        del stats["Loaded"]
    try:
        operation(stats=stats, **vars(args))
    except (SourceError, TargetError, InvalidRecord) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
    except Exception as exc:
        print(f"FAIL: {type(exc).__name__}. Check settings and temporary storage.", file=sys.stderr)
    else:
        if not any(stats["Errors"].values()):
            print("PASS", "(dry run)" if getattr(args, "dry_run", False) else "")
            return 0
        print("FAIL: reconciliation discrepancies", file=sys.stderr)
    finally:
        for label, counts in stats.items():
            print(label, " ".join(f"{key}={value}" for key, value in counts.items()))
    print("Failure counts may be partial. Only completed write batches are counted.", file=sys.stderr)
    return 1


def main(argv=None):
    return execute(run_migration, argv)


if __name__ == "__main__":
    raise SystemExit(main())

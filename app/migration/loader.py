"""One acknowledged bulk write per transformed batch."""

from pymongo import UpdateOne
from pymongo.errors import BulkWriteError, PyMongoError

from app.mongodb.collections import SOURCE
from app.mongodb.connection import TargetError


def load_documents(collection, documents):
    requests = [
        UpdateOne(
            {"_id": doc["_id"], "source": SOURCE},
            {"$set": {k: v for k, v in doc.items() if k != "_id"}},
            upsert=True,
        )
        for doc in documents
    ]
    if not requests:
        return dict(inserted=0, updated=0, skipped=0)
    try:
        result = collection.bulk_write(requests, ordered=True)
    except BulkWriteError as exc:
        errors = exc.details.get("writeErrors", [])
        code = errors[0]["code"] if errors else "write concern"
        raise TargetError(f"Bulk write failed ({code}). Check ID conflicts and retry.") from None
    except PyMongoError:
        raise TargetError("Bulk write interrupted. Check Atlas and retry.") from None
    return dict(inserted=result.upserted_count, updated=result.modified_count,
                skipped=result.matched_count - result.modified_count)

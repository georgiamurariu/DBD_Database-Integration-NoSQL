"""Synchronous MongoDB operations. Only API-owned samples are writable."""

from bson import ObjectId
from pymongo import ReturnDocument

from app.api.schemas import GazeSampleCreate, GazeSampleUpdate
from app.mongodb.collections import get_collections
from app.mongodb.connection import verify_connection


class Missing(Exception):
    pass


class Protected(Exception):
    pass


def check_mongodb():
    verify_connection()
    return {"status": "ok"}


def get_session(session_id: int):
    sessions, _ = get_collections()
    session = sessions.find_one({"_id": session_id})
    if session is None:
        raise Missing("Session not found")
    return session


def _page(collection, query, limit, offset):
    cursor = collection.find(query).sort("_id", 1).skip(offset).limit(limit)
    return dict(items=list(cursor), total=collection.count_documents(query),
                limit=limit, offset=offset)


def list_sessions(limit, offset):
    sessions, _ = get_collections()
    return _page(sessions, {}, limit, offset)


def list_samples(limit, offset, session_id=None, source=None):
    _, samples = get_collections()
    query = {}
    if session_id is not None:
        query["session_id"] = session_id
    if source is not None:
        query["source"] = source
    return _page(samples, query, limit, offset)


def get_sample(key: int | ObjectId):
    _, samples = get_collections()
    sample = samples.find_one({"_id": key})
    if sample is None:
        raise Missing("Gaze sample not found")
    return sample


def create_sample(body: GazeSampleCreate):
    get_session(body.session_id)
    _, samples = get_collections()
    document = dict(_id=ObjectId(), source="API", **body.model_dump())
    samples.insert_one(document)
    return document


def _write_failed(key):
    get_sample(key)  # Raises Missing if the document no longer exists.
    raise Protected("Only API-owned gaze samples can be changed")


def update_sample(key, body: GazeSampleUpdate):
    _, samples = get_collections()
    if body.session_id is not None:
        get_session(body.session_id)
    # Select top-level fields only. A supplied eye array replaces the whole array.
    changes = body.model_dump(include=body.model_fields_set)
    updated = samples.find_one_and_update(
        {"_id": key, "source": "API"}, {"$set": changes},
        return_document=ReturnDocument.AFTER,
    )
    if updated is None:
        _write_failed(key)
    return updated


def delete_sample(key):
    _, samples = get_collections()
    if not samples.delete_one({"_id": key, "source": "API"}).deleted_count:
        _write_failed(key)

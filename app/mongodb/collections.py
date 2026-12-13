"""Shared handles and explicit migration setup."""

from app.mongodb.connection import get_database

SESSIONS = "sessions"
SAMPLES = "gaze_samples"
KEYS = {SESSIONS: "session_id", SAMPLES: "sample_id"}
SOURCE = "EyeTrackDB"


def get_collections(database=None):
    db = get_database() if database is None else database
    return db[SESSIONS], db[SAMPLES]


def create_indexes(database):
    for name, key in KEYS.items():
        database[name].create_index(key, unique=True, sparse=True)
    database[SAMPLES].create_index("session_id")

"""Explicit Atlas smoke test for the verified Project 2 dataset. Never run by pytest."""

from time import time_ns

from bson import ObjectId
from fastapi.testclient import TestClient

from app.main import app
from app.mongodb.collections import SOURCE, get_collections

BASE = "/api/gaze-samples"


def require(condition):
    if not condition:
        raise RuntimeError("Unexpected API result")


def counts(sessions, samples):
    totals = []
    for collection, expected in ((sessions, 2), (samples, 103870)):
        total = collection.count_documents({})
        migrated = collection.count_documents({"source": SOURCE})
        print(f"{collection.name} total={total} migrated={migrated}")
        require(migrated == expected)
        totals.append(total)
    return totals


def run(client):
    def request(method, path, status=200, body=None):
        response = client.request(method, path, json=body)
        print(method, BASE if path.startswith(BASE) else path, response.status_code)
        require(response.status_code == status)
        if status != 204:
            return response.json()

    request("GET", "/health/mongodb")
    sessions, samples = get_collections()
    require(samples.database.name == "eyetrack_project2")
    before = counts(sessions, samples)
    sid = request("GET", "/api/sessions")["items"][0]["session_id"]
    request("GET", f"/api/sessions/{sid}")
    rows = request("GET", BASE + "?limit=5")["items"]
    require(len(rows) == 5 and rows[0]["source"] == SOURCE)
    require(request("GET", BASE + "/" + str(rows[0]["_id"])) == rows[0])

    # Reserve a unique timestamp so cleanup also works if the POST response is lost.
    marker = {"source": "API", "system_timestamp": time_ns(), "session_id": sid}
    require(samples.find_one(marker, {"_id": 1}) is None)
    body = dict(session_id=sid, system_timestamp=marker["system_timestamp"],
                device_timestamp=-101, eye_measurements=[{"eye": "L", "gaze_valid": False}])
    try:
        doc = request("POST", BASE, 201, body)
        require(doc["source"] == "API" and ObjectId.is_valid(doc["_id"]))
        require(doc["system_timestamp"] == marker["system_timestamp"])
        marker["_id"] = ObjectId(doc["_id"])
        path = BASE + "/" + doc["_id"]
        require(request("GET", path) == doc)
        request("PATCH", path, 200, {"device_timestamp": -102})
        require(request("GET", path) == dict(doc, device_timestamp=-102))
        request("DELETE", path, 204)
        request("GET", path, 404)
    finally:
        left = samples.find_one(marker, {"_id": 1})
        if left and isinstance(left["_id"], ObjectId):
            samples.delete_one(dict(marker, _id=left["_id"]))
        require(samples.find_one(marker, {"_id": 1}) is None)
        require(counts(sessions, samples) == before)


if __name__ == "__main__":
    try:
        with TestClient(app) as client:
            run(client)
    except Exception as exc:
        raise SystemExit(f"Live check failed ({type(exc).__name__}). Verify connectivity and counts.") from None
    print("PASS")

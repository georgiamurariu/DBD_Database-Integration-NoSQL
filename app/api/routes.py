"""HTTP endpoints and public error mappings."""

from typing import Annotated

from bson import ObjectId
from fastapi import APIRouter, HTTPException, Path, Query
from fastapi.responses import JSONResponse
from pymongo.errors import DuplicateKeyError, PyMongoError

from app.api import schemas, services
from app.mongodb.connection import TargetError

unavailable = {503: {"description": "MongoDB unavailable or unconfigured"}}
missing = {404: {"description": "Sample or session not found"}}
conflict = {409: {"description": "Protected sample or duplicate key"}}
router = APIRouter(responses=unavailable)
health_router = APIRouter(tags=["Health"], responses=unavailable)
samples = APIRouter(prefix="/gaze-samples", tags=["Gaze Samples"])
sessions = APIRouter(prefix="/sessions", tags=["Sessions"])
Limit = Annotated[int, Query(ge=1, le=100)]
Offset = Annotated[int, Query(ge=0, le=schemas.MAX_INT)]
SampleKey = Annotated[str, Path(description="Positive SQL integer or 24 hexadecimal ObjectId characters")]


def api_error(request, exc):
    if isinstance(exc, services.Missing):
        status, detail = 404, str(exc)
    elif isinstance(exc, services.Protected):
        status, detail = 409, str(exc)
    elif isinstance(exc, DuplicateKeyError):
        status, detail = 409, "Duplicate identifier"
    else:
        status, detail = 503, "MongoDB unavailable. Check configuration and connectivity."
    return JSONResponse({"detail": detail}, status_code=status)


error_handlers = dict.fromkeys(
    (services.Missing, services.Protected, PyMongoError, TargetError), api_error
)


def parse_id(value: str):
    if ObjectId.is_valid(value):
        return ObjectId(value)
    if len(value) <= 19 and value.isascii() and value.isdecimal():
        number = int(value)
        if 0 < number <= schemas.MAX_INT:
            return number
    raise HTTPException(422, "Expected a positive SQL ID or 24 hexadecimal characters")


@health_router.get("/health/mongodb", summary="Ping MongoDB")
def mongodb_health() -> dict[str, str]:
    return services.check_mongodb()


@sessions.get("", response_model=schemas.SessionPage, summary="List sessions by ID")
def list_sessions(limit: Limit = 20, offset: Offset = 0):
    return services.list_sessions(limit, offset)


@sessions.get("/{id}", response_model=schemas.SessionResponse, responses=missing,
              summary="Read a session by SQL ID")
def get_session(id: Annotated[int, Path(gt=0, le=schemas.MAX_INT)]):
    return services.get_session(id)


@samples.post("", status_code=201, response_model=schemas.GazeSampleResponse,
              response_model_exclude_unset=True, responses=missing | conflict,
              summary="Create an API sample for an existing session")
def create_sample(body: schemas.GazeSampleCreate):
    return services.create_sample(body)


@samples.get("", response_model=schemas.PaginatedGazeSampleResponse,
             response_model_exclude_unset=True, summary="Filter and page gaze samples by ID")
def list_samples(limit: Limit = 20, offset: Offset = 0,
                 session_id: Annotated[int | None, Query(gt=0, le=schemas.MAX_INT)] = None,
                 source: schemas.Source | None = None):
    return services.list_samples(limit, offset, session_id, source)


@samples.get("/{id}", response_model=schemas.GazeSampleResponse,
             response_model_exclude_unset=True, responses=missing,
             summary="Read a migrated or API sample")
def get_sample(id: SampleKey):
    return services.get_sample(parse_id(id))


@samples.patch("/{id}", response_model=schemas.GazeSampleResponse,
               response_model_exclude_unset=True, responses=missing | conflict,
               summary="Update selected API sample fields")
def update_sample(id: SampleKey, body: schemas.GazeSampleUpdate):
    """Omitted fields remain unchanged. Supply the entire eye array to change measurements."""
    return services.update_sample(parse_id(id), body)


@samples.delete("/{id}", status_code=204, responses=missing | conflict,
                summary="Delete one API-owned sample")
def delete_sample(id: SampleKey):
    services.delete_sample(parse_id(id))


router.include_router(sessions)
router.include_router(samples)

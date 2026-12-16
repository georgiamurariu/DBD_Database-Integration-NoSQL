"""HTTP models for SQL-derived and API-owned BSON documents."""

from datetime import timezone
from typing import Annotated, Literal

from bson import ObjectId
from pydantic import (
    AwareDatetime, BaseModel, ConfigDict, Field, StrictBool, StrictFloat,
    TypeAdapter, field_validator, model_validator,
)

MAX_INT = 2**63 - 1
Timestamp = Annotated[int, Field(strict=True, ge=-(2**63), le=MAX_INT)]
SessionId = Annotated[int, Field(strict=True, gt=0, le=MAX_INT)]
Source = Literal["EyeTrackDB", "API"]
instant = TypeAdapter(AwareDatetime)


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class EyeMeasurementInput(Input):
    eye: Literal["L", "R"]
    gaze_x: StrictFloat | None = None
    gaze_y: StrictFloat | None = None
    gaze_valid: StrictBool | None = None
    pupil_diameter: StrictFloat | None = None
    pupil_valid: StrictBool | None = None
    gaze_origin_valid: StrictBool | None = None
    gaze_origin_x: StrictFloat | None = None
    gaze_origin_y: StrictFloat | None = None
    gaze_origin_z: StrictFloat | None = None


class SampleFields(Input):
    system_timestamp: Timestamp | None = None
    device_timestamp: Timestamp | None = None
    callback_timestamp: str | None = Field(default=None, json_schema_extra={"format": "date-time"})
    eye_measurements: list[EyeMeasurementInput] = Field(default_factory=list, max_length=2)

    @field_validator("callback_timestamp")
    @classmethod
    def utc_time(cls, value):
        if value is None:
            return None
        if "T" not in value:
            raise ValueError("Expected an ISO timestamp with time zone")
        try:
            return instant.validate_python(value).astimezone(timezone.utc).isoformat(timespec="microseconds")
        except OverflowError:
            raise ValueError("Timestamp outside UTC range") from None

    @field_validator("eye_measurements")
    @classmethod
    def unique_eyes(cls, eyes):
        if len({item.eye for item in eyes}) != len(eyes):
            raise ValueError("Each eye can occur only once")
        return sorted(eyes, key=lambda item: item.eye)


class GazeSampleCreate(SampleFields):
    session_id: SessionId


class GazeSampleUpdate(SampleFields):
    model_config = ConfigDict(json_schema_extra={"minProperties": 1})
    session_id: SessionId | None = None

    @model_validator(mode="after")
    def check_patch(self):
        if not self.model_fields_set:
            raise ValueError("Provide at least one change")
        if "session_id" in self.model_fields_set and self.session_id is None:
            raise ValueError("Session cannot be null")
        return self


class EyeResponse(EyeMeasurementInput):
    sample_id: int | None = None


class GazeSampleResponse(BaseModel):
    id: int | str = Field(alias="_id")
    source: Source
    session_id: int
    sample_id: int | None = None
    raw_id: int | None = None
    system_timestamp: int | None
    device_timestamp: int | None
    callback_timestamp: str | None
    eye_measurements: list[EyeResponse] = Field(max_length=2)

    @field_validator("id", mode="before")
    @classmethod
    def json_id(cls, value):
        return str(value) if isinstance(value, ObjectId) else value


class SessionResponse(BaseModel):
    id: int = Field(alias="_id")
    source: str
    session_id: int
    import_file_id: int
    device_id: int | None
    participant_id: int | None
    task_id: int | None
    started_at: str | None
    ended_at: str | None


class Page(BaseModel):
    total: int
    limit: int
    offset: int


class PaginatedGazeSampleResponse(Page):
    items: list[GazeSampleResponse]


class SessionPage(Page):
    items: list[SessionResponse]

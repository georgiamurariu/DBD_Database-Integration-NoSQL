"""Stored BSON contract. SQL timestamptz values are UTC ISO strings."""

from typing import Literal, TypedDict


class Session(TypedDict):
    _id: int
    source: str
    session_id: int
    import_file_id: int
    device_id: int | None
    participant_id: int | None
    task_id: int | None
    started_at: str | None
    ended_at: str | None


class EyeMeasurement(TypedDict):
    sample_id: int
    eye: Literal["L", "R"]
    gaze_x: float | None
    gaze_y: float | None
    gaze_valid: bool | None
    pupil_diameter: float | None
    pupil_valid: bool | None
    gaze_origin_valid: bool | None
    gaze_origin_x: float | None
    gaze_origin_y: float | None
    gaze_origin_z: float | None


class GazeSample(TypedDict):
    _id: int
    source: str
    sample_id: int
    session_id: int
    raw_id: int
    system_timestamp: int | None
    device_timestamp: int | None
    callback_timestamp: str | None
    eye_measurements: list[EyeMeasurement]

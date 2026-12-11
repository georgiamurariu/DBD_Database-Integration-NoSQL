"""SQLAlchemy Core descriptions of EyeTrackDB tables. Never issue DDL here."""

from sqlalchemy import (
    CHAR, DOUBLE_PRECISION, BigInteger, Boolean, CheckConstraint, Column,
    DateTime, ForeignKey, Identity, MetaData, Table,
)

metadata = MetaData()

# Only the referenced keys are needed for tables outside the extraction scope.
for schema, name, key in (
    ("staging", "import_files", "import_file_id"),
    ("staging", "raw_gaze_data", "raw_id"),
    ("processed", "devices", "device_id"),
    ("processed", "participants", "participant_id"),
    ("processed", "tasks", "task_id"),
):
    Table(name, metadata, Column(key, BigInteger, primary_key=True), schema=schema)

sessions = Table(
    "sessions", metadata,
    Column("session_id", BigInteger, Identity(always=True), primary_key=True),
    Column("import_file_id", BigInteger, ForeignKey("staging.import_files.import_file_id"),
           nullable=False, unique=True),
    Column("device_id", BigInteger, ForeignKey("processed.devices.device_id")),
    Column("participant_id", BigInteger, ForeignKey("processed.participants.participant_id")),
    Column("task_id", BigInteger, ForeignKey("processed.tasks.task_id")),
    Column("started_at", DateTime(timezone=True)),
    Column("ended_at", DateTime(timezone=True)),
    CheckConstraint("ended_at >= started_at", name="sessions_time_order"),
    schema="processed",
)

gaze_samples = Table(
    "gaze_samples", metadata,
    Column("sample_id", BigInteger, Identity(always=True), primary_key=True),
    Column("session_id", BigInteger, ForeignKey("processed.sessions.session_id"), nullable=False),
    Column("raw_id", BigInteger, ForeignKey("staging.raw_gaze_data.raw_id"),
           nullable=False, unique=True),
    Column("system_timestamp", BigInteger),
    Column("device_timestamp", BigInteger),
    Column("callback_timestamp", DateTime(timezone=True)),
    schema="processed",
)

eye_measurements = Table(
    "eye_measurements", metadata,
    Column("sample_id", BigInteger, ForeignKey("processed.gaze_samples.sample_id"),
           primary_key=True),
    Column("eye", CHAR(1), CheckConstraint("eye IN ('L', 'R')"), primary_key=True),
    Column("gaze_x", DOUBLE_PRECISION),
    Column("gaze_y", DOUBLE_PRECISION),
    Column("gaze_valid", Boolean),
    Column("pupil_diameter", DOUBLE_PRECISION),
    Column("pupil_valid", Boolean),
    Column("gaze_origin_valid", Boolean),
    Column("gaze_origin_x", DOUBLE_PRECISION),
    Column("gaze_origin_y", DOUBLE_PRECISION),
    Column("gaze_origin_z", DOUBLE_PRECISION),
    schema="processed",
)

TABLES = (sessions, gaze_samples, eye_measurements)

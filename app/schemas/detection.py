"""Pydantic v2 schemas."""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class BoundingBox(BaseModel):
    """Pixel bounding box."""

    x1: float
    y1: float
    x2: float
    y2: float


class DetectionResult(BaseModel):
    """A single in-memory detection from the current frame."""

    class_id: int
    class_name: str
    confidence: float = Field(ge=0.0, le=1.0)
    box: BoundingBox


class EventRead(BaseModel):
    """Persisted detection event response schema."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    camera_id: str
    class_id: int
    class_name: str
    confidence: float
    image_path: str
    created_at: datetime


class ClassStatistic(BaseModel):
    """Aggregated count for a single class."""

    class_name: str
    count: int


class StatisticsResponse(BaseModel):
    """Aggregated statistics response."""

    total: int
    by_class: list[ClassStatistic]


class HealthResponse(BaseModel):
    """System health response."""

    status: str
    database: str
    video_running: bool
    model_loaded: bool

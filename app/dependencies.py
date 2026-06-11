"""FastAPI dependency providers (composition root)."""
from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.database.db import get_db
from app.repositories.detection_repository import DetectionRepository
from app.services.video_service import VideoService
from app.services.yolo_service import YoloService

SettingsDep = Annotated[Settings, Depends(get_settings)]
DbDep = Annotated[Session, Depends(get_db)]


def get_repository(db: DbDep) -> DetectionRepository:
    """Provide a DetectionRepository bound to the request session."""
    return DetectionRepository(db)


def get_video_service(request: Request) -> VideoService:
    """Provide the singleton VideoService from application state."""
    return request.app.state.video_service


def get_yolo_service(request: Request) -> YoloService:
    """Provide the singleton YoloService from application state."""
    return request.app.state.yolo_service


RepositoryDep = Annotated[DetectionRepository, Depends(get_repository)]
VideoServiceDep = Annotated[VideoService, Depends(get_video_service)]
YoloServiceDep = Annotated[YoloService, Depends(get_yolo_service)]

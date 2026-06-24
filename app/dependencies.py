"""FastAPI dependency providers (composition root)."""
from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.database.db import get_db
from app.repositories.detection_repository import DetectionRepository
from app.services.wagon_manager import WagonManager
from app.services.yolo_service import YoloService

SettingsDep = Annotated[Settings, Depends(get_settings)]
DbDep = Annotated[Session, Depends(get_db)]


def get_repository(db: DbDep) -> DetectionRepository:
    """Provide a DetectionRepository bound to the request session."""
    return DetectionRepository(db)


def get_wagon_manager(request: Request) -> WagonManager:
    """Provide the singleton WagonManager from application state."""
    return request.app.state.wagon_manager


def get_yolo_service(request: Request) -> YoloService:
    """Provide the singleton YoloService from application state."""
    return request.app.state.yolo_service


RepositoryDep = Annotated[DetectionRepository, Depends(get_repository)]
WagonManagerDep = Annotated[WagonManager, Depends(get_wagon_manager)]
YoloServiceDep = Annotated[YoloService, Depends(get_yolo_service)]

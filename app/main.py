"""Application entry point and lifespan wiring."""
from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import detections, events, monitoring
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.services.wagon_manager import WagonManager
from app.services.yolo_service import YoloService

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Initialize singletons on startup and clean up on shutdown."""
    settings = get_settings()
    configure_logging(settings.log_level)

    yolo = YoloService(
        model_path=settings.model_path,
        confidence=settings.confidence_threshold,
        device=settings.device,
    )
    manager = WagonManager(settings=settings, yolo=yolo)
    manager.start()

    app.state.yolo_service = yolo
    app.state.wagon_manager = manager
    logger.info(
        "Application started with wagons: %s", ", ".join(settings.wagon_list)
    )
    try:
        yield
    finally:
        manager.stop()
        logger.info("Application stopped")


def create_app() -> FastAPI:
    """Application factory."""
    settings = get_settings()
    app = FastAPI(title=settings.app_name, lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(monitoring.router)
    app.include_router(events.router)
    app.include_router(detections.router)
    return app


app = create_app()

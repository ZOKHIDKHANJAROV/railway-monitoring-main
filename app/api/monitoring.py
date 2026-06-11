"""Video feed and health endpoints."""
from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from sqlalchemy import text

from app.database.db import engine
from app.dependencies import VideoServiceDep, YoloServiceDep
from app.schemas.detection import HealthResponse

router = APIRouter(tags=["monitoring"])


@router.get("/video_feed")
def video_feed(video: VideoServiceDep) -> StreamingResponse:
    """Stream the annotated video as multipart MJPEG."""
    return StreamingResponse(
        video.mjpeg_generator(),
        media_type="multipart/x-mixed-replace; boundary=frame",
    )


@router.get("/health", response_model=HealthResponse)
def health(video: VideoServiceDep, yolo: YoloServiceDep) -> HealthResponse:
    """Report system, database, video and model health."""
    db_status = "ok"
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception:  # noqa: BLE001
        db_status = "error"

    return HealthResponse(
        status="ok",
        database=db_status,
        video_running=video.running,
        model_loaded=yolo.loaded,
    )

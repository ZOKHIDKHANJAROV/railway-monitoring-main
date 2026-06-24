"""Video feed and health endpoints."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy import text

from app.database.db import engine
from app.dependencies import WagonManagerDep, YoloServiceDep
from app.schemas.detection import HealthResponse

router = APIRouter(tags=["monitoring"])


@router.get("/video_feed/{wagon_id}")
def video_feed(wagon_id: str, manager: WagonManagerDep) -> StreamingResponse:
    """Stream the annotated MJPEG video for a specific wagon."""
    if wagon_id not in manager.wagon_ids():
        raise HTTPException(status_code=404, detail=f"Wagon '{wagon_id}' not found")
    return StreamingResponse(
        manager.mjpeg_generator(wagon_id),
        media_type="multipart/x-mixed-replace; boundary=frame",
    )


@router.get("/health", response_model=HealthResponse)
def health(manager: WagonManagerDep, yolo: YoloServiceDep) -> HealthResponse:
    """Report system, database, wagons and model health."""
    db_status = "ok"
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception:  # noqa: BLE001
        db_status = "error"

    return HealthResponse(
        status="ok",
        database=db_status,
        wagons_running=manager.running_status(),
        model_loaded=yolo.loaded,
    )

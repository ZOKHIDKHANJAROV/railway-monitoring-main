"""Current (in-memory) detections endpoint."""
from __future__ import annotations

from fastapi import APIRouter

from app.dependencies import VideoServiceDep
from app.schemas.detection import DetectionResult

router = APIRouter(prefix="/api", tags=["detections"])


@router.get("/detections", response_model=list[DetectionResult])
def get_current_detections(video: VideoServiceDep) -> list[DetectionResult]:
    """Return detections from the most recently processed frame."""
    return video.get_latest_detections()

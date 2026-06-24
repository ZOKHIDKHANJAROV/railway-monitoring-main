"""Per-wagon detections endpoint."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.dependencies import WagonManagerDep
from app.schemas.detection import DetectionResult

router = APIRouter(prefix="/api", tags=["detections"])


@router.get("/detections/{wagon_id}", response_model=list[DetectionResult])
def get_wagon_detections(
    wagon_id: str, manager: WagonManagerDep
) -> list[DetectionResult]:
    """Return detections from the most recently processed frame for a wagon."""
    if wagon_id not in manager.wagon_ids():
        raise HTTPException(status_code=404, detail=f"Wagon '{wagon_id}' not found")
    return manager.get_detections(wagon_id)


@router.get("/detections", response_model=dict[str, list[DetectionResult]])
def get_all_detections(manager: WagonManagerDep) -> dict[str, list[DetectionResult]]:
    """Return current detections for all wagons."""
    return {wid: manager.get_detections(wid) for wid in manager.wagon_ids()}

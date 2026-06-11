"""Events and statistics endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Query

from app.dependencies import RepositoryDep
from app.schemas.detection import (
    ClassStatistic,
    EventRead,
    StatisticsResponse,
)

router = APIRouter(prefix="/api", tags=["events"])


@router.get("/events", response_model=list[EventRead])
def get_events(
    repo: RepositoryDep, limit: int = Query(default=50, ge=1, le=500)
) -> list[EventRead]:
    """Return the most recent alarm events."""
    return [EventRead.model_validate(d) for d in repo.list_recent(limit)]


@router.get("/statistics", response_model=StatisticsResponse)
def get_statistics(repo: RepositoryDep) -> StatisticsResponse:
    """Return aggregated statistics grouped by class."""
    by_class = [
        ClassStatistic(class_name=name, count=count)
        for name, count in repo.statistics()
    ]
    return StatisticsResponse(total=repo.total(), by_class=by_class)

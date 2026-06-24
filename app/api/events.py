"""Events and statistics endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Query

from app.dependencies import RepositoryDep
from app.schemas.detection import (
    ClassStatistic,
    EventRead,
    StatisticsResponse,
    WagonStatistic,
)

router = APIRouter(prefix="/api", tags=["events"])


@router.get("/events", response_model=list[EventRead])
def get_events(
    repo: RepositoryDep,
    limit: int = Query(default=50, ge=1, le=500),
    wagon_id: str | None = Query(default=None),
    class_name: str | None = Query(default=None),
) -> list[EventRead]:
    """Return the most recent detection events with optional filters."""
    return [
        EventRead.model_validate(d)
        for d in repo.list_recent(limit, wagon_id=wagon_id, class_name=class_name)
    ]


@router.get("/statistics", response_model=StatisticsResponse)
def get_statistics(repo: RepositoryDep) -> StatisticsResponse:
    """Return aggregated statistics grouped by class and by wagon."""
    by_class = [
        ClassStatistic(class_name=name, count=count)
        for name, count in repo.statistics()
    ]

    # Group wagon+class rows into WagonStatistic objects
    wagon_map: dict[str, WagonStatistic] = {}
    for wagon_id, class_name, count in repo.statistics_by_wagon():
        if wagon_id not in wagon_map:
            wagon_map[wagon_id] = WagonStatistic(
                wagon_id=wagon_id, total=0, by_class=[]
            )
        wagon_map[wagon_id].by_class.append(
            ClassStatistic(class_name=class_name, count=count)
        )
        wagon_map[wagon_id].total += count

    return StatisticsResponse(
        total=repo.total(),
        by_class=by_class,
        by_wagon=list(wagon_map.values()),
    )

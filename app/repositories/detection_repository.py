"""Repository Pattern implementation for Detection persistence."""
from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.detection import Detection


class DetectionRepository:
    """Encapsulates all database access for detections."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def create(
        self,
        *,
        camera_id: str,
        class_id: int,
        class_name: str,
        confidence: float,
        image_path: str,
    ) -> Detection:
        """Insert a new detection event."""
        detection = Detection(
            camera_id=camera_id,
            class_id=class_id,
            class_name=class_name,
            confidence=confidence,
            image_path=image_path,
        )
        self._db.add(detection)
        self._db.commit()
        self._db.refresh(detection)
        return detection

    def list_recent(self, limit: int = 50) -> list[Detection]:
        """Return the most recent detections."""
        stmt = select(Detection).order_by(Detection.created_at.desc()).limit(limit)
        return list(self._db.scalars(stmt).all())

    def statistics(self) -> list[tuple[str, int]]:
        """Return per-class aggregated counts."""
        stmt = (
            select(Detection.class_name, func.count(Detection.id))
            .group_by(Detection.class_name)
            .order_by(func.count(Detection.id).desc())
        )
        return [(name, count) for name, count in self._db.execute(stmt).all()]

    def total(self) -> int:
        """Return total number of detection events."""
        return self._db.scalar(select(func.count(Detection.id))) or 0

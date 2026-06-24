"""Service handling detection events: persistence and alarm snapshots."""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from pathlib import Path

import cv2
import numpy as np

from app.repositories.detection_repository import DetectionRepository
from app.schemas.detection import DetectionResult

logger = logging.getLogger(__name__)


class EventService:
    """Persists all detections and writes snapshots for alarm classes.

    Deduplication: the same class on the same wagon is written to DB
    at most once per ``dedup_seconds`` window to avoid flooding the table.
    Alarm snapshots (Human, Barrier) are saved on every occurrence.
    """

    def __init__(
        self,
        repository: DetectionRepository,
        events_dir: str,
        alarm_classes: set[str],
        wagon_id: str,
        dedup_seconds: float = 2.0,
    ) -> None:
        self._repo = repository
        self._events_dir = Path(events_dir) / wagon_id
        self._alarm_classes = alarm_classes
        self._wagon_id = wagon_id
        self._dedup_seconds = dedup_seconds
        # {class_name: last_written_timestamp}
        self._last_written: dict[str, datetime] = {}
        self._events_dir.mkdir(parents=True, exist_ok=True)

    def handle_frame(
        self, frame: np.ndarray, detections: list[DetectionResult]
    ) -> None:
        """Persist detections with deduplication; save snapshots for alarms."""
        now = datetime.now(timezone.utc)
        for detection in detections:
            is_alarm = detection.class_name in self._alarm_classes
            image_path: str | None = None

            if is_alarm:
                saved = self._save_snapshot(frame, detection, now)
                image_path = str(saved)

            if self._should_write(detection.class_name, now):
                self._repo.create(
                    camera_id=self._wagon_id,
                    wagon_id=self._wagon_id,
                    class_id=detection.class_id,
                    class_name=detection.class_name,
                    confidence=detection.confidence,
                    image_path=image_path,
                )
                self._last_written[detection.class_name] = now
                logger.debug(
                    "[%s] Saved detection: %s (conf=%.2f)",
                    self._wagon_id,
                    detection.class_name,
                    detection.confidence,
                )
                if is_alarm:
                    logger.info(
                        "[%s] ALARM: %s (conf=%.2f) -> %s",
                        self._wagon_id,
                        detection.class_name,
                        detection.confidence,
                        image_path,
                    )

    def _should_write(self, class_name: str, now: datetime) -> bool:
        """Return True if dedup window has passed for this class."""
        last = self._last_written.get(class_name)
        if last is None:
            return True
        return (now - last).total_seconds() >= self._dedup_seconds

    def _save_snapshot(
        self, frame: np.ndarray, detection: DetectionResult, now: datetime
    ) -> Path:
        """Write the alarm frame to the wagon events directory."""
        ts = now.strftime("%Y%m%d_%H%M%S_%f")
        filename = f"{self._wagon_id}_{detection.class_name}_{ts}.jpg"
        path = self._events_dir / filename
        cv2.imwrite(str(path), frame)
        return path

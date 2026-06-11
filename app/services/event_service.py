"""Service handling alarm events: snapshot saving and persistence."""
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
    """Persists alarm detections and writes alarm snapshots to disk."""

    def __init__(
        self,
        repository: DetectionRepository,
        events_dir: str,
        alarm_classes: set[str],
        camera_id: str,
    ) -> None:
        self._repo = repository
        self._events_dir = Path(events_dir)
        self._alarm_classes = alarm_classes
        self._camera_id = camera_id
        self._events_dir.mkdir(parents=True, exist_ok=True)

    def handle_frame(
        self, frame: np.ndarray, detections: list[DetectionResult]
    ) -> None:
        """Persist any alarm-class detections found in the frame."""
        for detection in detections:
            if detection.class_name not in self._alarm_classes:
                continue
            image_path = self._save_snapshot(frame, detection)
            self._repo.create(
                camera_id=self._camera_id,
                class_id=detection.class_id,
                class_name=detection.class_name,
                confidence=detection.confidence,
                image_path=str(image_path),
            )
            logger.info(
                "Alarm event saved: %s (conf=%.2f) -> %s",
                detection.class_name,
                detection.confidence,
                image_path,
            )

    def _save_snapshot(self, frame: np.ndarray, detection: DetectionResult) -> Path:
        """Write the alarm frame to the events directory."""
        ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
        filename = f"{self._camera_id}_{detection.class_name}_{ts}.jpg"
        path = self._events_dir / filename
        cv2.imwrite(str(path), frame)
        return path

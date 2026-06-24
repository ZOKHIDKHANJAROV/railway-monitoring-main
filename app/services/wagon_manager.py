"""Manager that owns all WagonWorker instances."""
from __future__ import annotations

import logging
import time
from collections.abc import Iterator

from app.core.config import Settings
from app.schemas.detection import DetectionResult
from app.services.wagon_worker import WagonWorker
from app.services.yolo_service import YoloService

logger = logging.getLogger(__name__)


class WagonManager:
    """Creates, starts and stops one WagonWorker per configured wagon."""

    def __init__(self, settings: Settings, yolo: YoloService) -> None:
        self._settings = settings
        self._workers: dict[str, WagonWorker] = {
            wagon_id: WagonWorker(wagon_id, settings, yolo)
            for wagon_id in settings.wagon_list
        }

    def start(self) -> None:
        """Start all wagon workers."""
        for worker in self._workers.values():
            worker.start()
        logger.info("WagonManager started %d wagons", len(self._workers))

    def stop(self) -> None:
        """Stop all wagon workers."""
        for worker in self._workers.values():
            worker.stop()
        logger.info("WagonManager stopped")

    def wagon_ids(self) -> list[str]:
        """Return list of all wagon IDs."""
        return list(self._workers.keys())

    def get_worker(self, wagon_id: str) -> WagonWorker | None:
        """Return a specific worker or None if not found."""
        return self._workers.get(wagon_id)

    def running_status(self) -> dict[str, bool]:
        """Return running status for each wagon."""
        return {wid: w.running for wid, w in self._workers.items()}

    def get_detections(self, wagon_id: str) -> list[DetectionResult]:
        """Return latest detections for a specific wagon."""
        worker = self._workers.get(wagon_id)
        return worker.get_latest_detections() if worker else []

    def mjpeg_generator(self, wagon_id: str) -> Iterator[bytes]:
        """Yield MJPEG chunks for a specific wagon."""
        worker = self._workers.get(wagon_id)
        if worker is None:
            return
        boundary = b"--frame\r\n"
        while True:
            frame = worker.get_latest_jpeg()
            if frame is not None:
                yield (
                    boundary
                    + b"Content-Type: image/jpeg\r\n\r\n"
                    + frame
                    + b"\r\n"
                )
            time.sleep(0.03)

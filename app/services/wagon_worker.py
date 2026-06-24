"""Single-wagon video processing worker."""
from __future__ import annotations

import logging
import threading
import time
from pathlib import Path

import cv2
import numpy as np

from app.core.config import Settings
from app.core.constants import CLASS_NAMES
from app.database.db import SessionLocal
from app.repositories.detection_repository import DetectionRepository
from app.schemas.detection import BoundingBox, DetectionResult
from app.services.event_service import EventService
from app.services.yolo_service import YoloService

logger = logging.getLogger(__name__)

_ALARM_COLOR = (0, 0, 255)   # red
_NORMAL_COLOR = (0, 200, 0)  # green


class WagonWorker:
    """Background thread that processes video for a single wagon."""

    def __init__(self, wagon_id: str, settings: Settings, yolo: YoloService) -> None:
        self._wagon_id = wagon_id
        self._settings = settings
        self._yolo = yolo
        self._lock = threading.Lock()
        self._latest_jpeg: bytes | None = None
        self._latest_detections: list[DetectionResult] = []
        self._running = False
        self._thread: threading.Thread | None = None
        self._video_files: list[Path] = []
        self._video_index = 0

    @property
    def wagon_id(self) -> str:
        """Wagon identifier."""
        return self._wagon_id

    @property
    def running(self) -> bool:
        """Whether the worker loop is active."""
        return self._running

    def start(self) -> None:
        """Start the background processing thread."""
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(
            target=self._run, name=f"wagon-{self._wagon_id}", daemon=True
        )
        self._thread.start()
        logger.info("WagonWorker started: %s", self._wagon_id)

    def stop(self) -> None:
        """Stop the background processing thread."""
        self._running = False
        if self._thread is not None:
            self._thread.join(timeout=5)
        logger.info("WagonWorker stopped: %s", self._wagon_id)

    def get_latest_detections(self) -> list[DetectionResult]:
        """Return a copy of the most recent frame detections."""
        with self._lock:
            return list(self._latest_detections)

    def get_latest_jpeg(self) -> bytes | None:
        """Return the latest annotated JPEG frame."""
        with self._lock:
            return self._latest_jpeg

    # --- internal ----------------------------------------------------------

    def _video_folder(self) -> Path:
        return Path(self._settings.video_folder) / self._wagon_id

    def _open_next_video(self) -> cv2.VideoCapture | None:
        """Open the next mp4 in the wagon folder, looping."""
        if not self._video_files:
            folder = self._video_folder()
            self._video_files = sorted(folder.glob("*.mp4"))
            if not self._video_files:
                logger.warning("No mp4 files in %s — waiting...", folder)
                return None
        path = self._video_files[self._video_index % len(self._video_files)]
        self._video_index += 1
        logger.info("[%s] Opening: %s", self._wagon_id, path)
        return cv2.VideoCapture(str(path))

    def _build_event_service(self) -> EventService:
        db = SessionLocal()
        repo = DetectionRepository(db)
        return EventService(
            repository=repo,
            events_dir=self._settings.events_dir,
            alarm_classes=self._settings.alarm_class_set,
            wagon_id=self._wagon_id,
            dedup_seconds=self._settings.dedup_seconds,
        )

    def _run(self) -> None:
        """Main loop: read frames, run inference, persist, encode JPEG."""
        event_service = self._build_event_service()
        capture = self._open_next_video()

        while self._running:
            if capture is None or not capture.isOpened():
                time.sleep(2)
                capture = self._open_next_video()
                continue

            ok, frame = capture.read()
            if not ok:
                capture.release()
                capture = self._open_next_video()
                continue

            frame = cv2.resize(
                frame,
                (self._settings.frame_width, self._settings.frame_height),
            )
            detections = self._yolo.predict(frame)
            annotated = self._annotate(frame, detections)

            try:
                event_service.handle_frame(frame, detections)
            except Exception:  # noqa: BLE001
                logger.exception("[%s] Failed to persist detection", self._wagon_id)

            ok, buffer = cv2.imencode(".jpg", annotated)
            if ok:
                with self._lock:
                    self._latest_jpeg = buffer.tobytes()
                    self._latest_detections = detections

    def _annotate(
        self, frame: np.ndarray, detections: list[DetectionResult]
    ) -> np.ndarray:
        """Draw bounding boxes and labels; red for alarms, green for others."""
        annotated = frame.copy()
        alarm_classes = self._settings.alarm_class_set
        for det in detections:
            color = _ALARM_COLOR if det.class_name in alarm_classes else _NORMAL_COLOR
            p1 = (int(det.box.x1), int(det.box.y1))
            p2 = (int(det.box.x2), int(det.box.y2))
            label = f"{det.class_name} {det.confidence:.2f}"
            cv2.rectangle(annotated, p1, p2, color, 2)
            cv2.putText(
                annotated,
                label,
                (p1[0], max(p1[1] - 8, 12)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                color,
                2,
            )
        # Wagon label overlay
        cv2.putText(
            annotated,
            self._wagon_id.upper(),
            (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            1.0,
            (255, 255, 255),
            2,
        )
        _ = CLASS_NAMES
        return annotated

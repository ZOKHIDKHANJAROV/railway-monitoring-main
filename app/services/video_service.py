"""Video capture, inference loop and MJPEG streaming."""
from __future__ import annotations

import logging
import threading
import time
from collections.abc import Iterator
from pathlib import Path

import cv2
import numpy as np

from app.core.config import Settings, VideoSourceMode
from app.core.constants import CLASS_NAMES
from app.database.db import SessionLocal
from app.repositories.detection_repository import DetectionRepository
from app.schemas.detection import DetectionResult
from app.services.event_service import EventService
from app.services.yolo_service import YoloService

logger = logging.getLogger(__name__)

_COLOR = (0, 0, 255)


class VideoService:
    """Background video processing pipeline producing annotated MJPEG frames."""

    def __init__(self, settings: Settings, yolo: YoloService) -> None:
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
    def running(self) -> bool:
        """Whether the processing loop is active."""
        return self._running

    def start(self) -> None:
        """Start the background processing thread."""
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        logger.info("VideoService started (mode=%s)", self._settings.video_source_mode)

    def stop(self) -> None:
        """Stop the background processing thread."""
        self._running = False
        if self._thread is not None:
            self._thread.join(timeout=5)
        logger.info("VideoService stopped")

    def get_latest_detections(self) -> list[DetectionResult]:
        """Return a copy of the most recent frame detections."""
        with self._lock:
            return list(self._latest_detections)

    def mjpeg_generator(self) -> Iterator[bytes]:
        """Yield multipart MJPEG chunks of the latest annotated frame."""
        boundary = b"--frame\r\n"
        while True:
            with self._lock:
                frame = self._latest_jpeg
            if frame is not None:
                yield (
                    boundary
                    + b"Content-Type: image/jpeg\r\n\r\n"
                    + frame
                    + b"\r\n"
                )
            time.sleep(0.03)

    def _open_capture(self) -> cv2.VideoCapture | None:
        """Open a capture handle according to the configured source mode."""
        mode = self._settings.video_source_mode
        if mode == VideoSourceMode.WEBCAM:
            return cv2.VideoCapture(self._settings.webcam_index)
        if mode == VideoSourceMode.RTSP:
            return cv2.VideoCapture(self._settings.rtsp_url)
        return self._open_next_folder_video()

    def _open_next_folder_video(self) -> cv2.VideoCapture | None:
        """Open the next mp4 in the folder, looping back to the first."""
        if not self._video_files:
            folder = Path(self._settings.video_folder)
            self._video_files = sorted(folder.glob("*.mp4"))
            if not self._video_files:
                logger.error("No mp4 files found in %s", folder)
                return None
        path = self._video_files[self._video_index % len(self._video_files)]
        self._video_index += 1
        logger.info("Opening video file: %s", path)
        return cv2.VideoCapture(str(path))

    def _run(self) -> None:
        """Main processing loop running in a background thread."""
        event_service = self._build_event_service()
        capture = self._open_capture()

        while self._running:
            if capture is None or not capture.isOpened():
                time.sleep(1)
                capture = self._open_capture()
                continue

            ok, frame = capture.read()
            if not ok:
                capture.release()
                if self._settings.video_source_mode == VideoSourceMode.FOLDER:
                    capture = self._open_next_folder_video()
                else:
                    capture = self._open_capture()
                continue

            frame = cv2.resize(
                frame, (self._settings.frame_width, self._settings.frame_height)
            )
            detections = self._yolo.predict(frame)
            annotated = self._annotate(frame, detections)

            try:
                event_service.handle_frame(frame, detections)
            except Exception:  # noqa: BLE001
                logger.exception("Failed to persist alarm event")

            ok, buffer = cv2.imencode(".jpg", annotated)
            if ok:
                with self._lock:
                    self._latest_jpeg = buffer.tobytes()
                    self._latest_detections = detections

    def _build_event_service(self) -> EventService:
        """Construct an EventService with its own DB session for the thread."""
        db = SessionLocal()
        repo = DetectionRepository(db)
        return EventService(
            repository=repo,
            events_dir=self._settings.events_dir,
            alarm_classes=self._settings.alarm_class_set,
            camera_id=self._settings.camera_id,
        )

    @staticmethod
    def _annotate(
        frame: np.ndarray, detections: list[DetectionResult]
    ) -> np.ndarray:
        """Draw bounding boxes and labels on a copy of the frame."""
        annotated = frame.copy()
        for det in detections:
            p1 = (int(det.box.x1), int(det.box.y1))
            p2 = (int(det.box.x2), int(det.box.y2))
            label = f"{det.class_name} {det.confidence:.2f}"
            cv2.rectangle(annotated, p1, p2, _COLOR, 2)
            cv2.putText(
                annotated,
                label,
                (p1[0], max(p1[1] - 8, 12)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                _COLOR,
                2,
            )
        _ = CLASS_NAMES
        return annotated

"""YOLO inference service."""
from __future__ import annotations

import logging

import numpy as np
from ultralytics import YOLO

from app.core.constants import CLASS_NAMES
from app.schemas.detection import BoundingBox, DetectionResult

logger = logging.getLogger(__name__)


class YoloService:
    """Wraps an Ultralytics YOLO model and produces typed detections."""

    def __init__(self, model_path: str, confidence: float, device: str) -> None:
        self._confidence = confidence
        self._device = device
        logger.info("Loading YOLO model from %s on %s", model_path, device)
        self._model = YOLO(model_path)
        self._loaded = True

    @property
    def loaded(self) -> bool:
        """Whether the model is initialized."""
        return self._loaded

    def predict(self, frame: np.ndarray) -> list[DetectionResult]:
        """Run inference on a BGR frame and return typed detections."""
        results = self._model.predict(
            frame, conf=self._confidence, device=self._device, verbose=False
        )
        detections: list[DetectionResult] = []
        for result in results:
            boxes = result.boxes
            if boxes is None:
                continue
            for box in boxes:
                class_id = int(box.cls[0])
                confidence = float(box.conf[0])
                x1, y1, x2, y2 = (float(v) for v in box.xyxy[0])
                detections.append(
                    DetectionResult(
                        class_id=class_id,
                        class_name=CLASS_NAMES.get(class_id, f"class_{class_id}"),
                        confidence=confidence,
                        box=BoundingBox(x1=x1, y1=y1, x2=x2, y2=y2),
                    )
                )
        return detections

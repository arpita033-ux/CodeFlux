"""
Vision service for face detection and lightweight deepfake analysis.
"""

import logging
from pathlib import Path
from typing import Any, Dict, List, Tuple, Union

import cv2
import numpy as np

from app.services.face_service import FaceDetector

logger = logging.getLogger(__name__)


class BoundingBox:
    """Bounding box for detected faces."""

    def __init__(self, x1: float, y1: float, x2: float, y2: float, confidence: float):
        self.x1 = x1
        self.y1 = y1
        self.x2 = x2
        self.y2 = y2
        self.confidence = confidence

    def to_dict(self) -> Dict[str, float]:
        return {
            "x1": self.x1,
            "y1": self.y1,
            "x2": self.x2,
            "y2": self.y2,
            "confidence": self.confidence,
        }


class VisionService:
    """Service for computer vision operations including face detection."""

    def __init__(self, models_dir: str = "models/vision"):
        self.models_dir = Path(models_dir)
        self.face_detector = FaceDetector()
        self.deepfake_model = None
        self.confidence_threshold = 0.5

        # Backward-compatible attributes used by the existing test scripts.
        self.yolo_model = None
        self.yolo_session = None

        self._initialize_models()

    def _initialize_models(self) -> None:
        """Initialize model metadata used by the service."""
        try:
            deepfake_path = self.models_dir / "efficientnet-deepfake.onnx"
            if deepfake_path.exists():
                self.deepfake_model = "onnx"
                logger.info("Deepfake detection model found at %s", deepfake_path)
            else:
                self.deepfake_model = "placeholder"
                logger.warning(
                    "Deepfake model not found at %s. Using lightweight artifact scoring.",
                    deepfake_path,
                )
        except Exception as exc:
            logger.error("Failed to initialize vision models: %s", exc)
            self.deepfake_model = "placeholder"

    def detect_faces(self, image: np.ndarray) -> List[np.ndarray]:
        """Detect faces in an image and return face crops."""
        return self.face_detector.detect_faces(image)

    def detect_face_boxes(self, image: np.ndarray) -> List[Tuple[int, int, int, int]]:
        """Detect faces and return bounding boxes."""
        return self.face_detector.detect_face_boxes(image)

    def _load_image(self, image: Union[np.ndarray, str, bytes]) -> np.ndarray:
        """Normalize supported image inputs into a numpy array."""
        if isinstance(image, str):
            image_array = cv2.imread(image)
            if image_array is None:
                raise ValueError(f"Could not load image from path: {image}")
            return image_array

        if isinstance(image, bytes):
            nparr = np.frombuffer(image, np.uint8)
            image_array = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            if image_array is None:
                raise ValueError("Could not decode image bytes")
            return image_array

        if isinstance(image, np.ndarray):
            return image

        raise TypeError("image must be a numpy array, file path, or bytes")

    def _score_face(self, face_crop: np.ndarray) -> float:
        """
        Compute a stable placeholder deepfake score.

        The service currently falls back to simple artifact heuristics instead of
        a bundled production model so it can run reliably offline.
        """
        if face_crop.size == 0:
            return 0.0

        try:
            gray = cv2.cvtColor(face_crop, cv2.COLOR_BGR2GRAY)
        except cv2.error:
            gray = face_crop

        blur_variance = float(cv2.Laplacian(gray, cv2.CV_64F).var())
        blur_score = 1.0 - min(blur_variance / 500.0, 1.0)

        smoothed = cv2.GaussianBlur(gray, (3, 3), 0)
        noise_level = float(np.std(gray.astype(np.float32) - smoothed.astype(np.float32)))
        noise_score = min(noise_level / 30.0, 1.0)

        combined = (blur_score * 0.6) + (noise_score * 0.4)
        return float(np.clip(combined, 0.0, 1.0))

    def _build_face_result(
        self,
        face_id: int,
        face_box: Tuple[int, int, int, int],
        face_crop: np.ndarray,
    ) -> Dict[str, Any]:
        x1, y1, x2, y2 = face_box
        score = self._score_face(face_crop)

        return {
            "face_id": face_id,
            "bounding_box": BoundingBox(
                x1=float(x1),
                y1=float(y1),
                x2=float(x2),
                y2=float(y2),
                confidence=1.0,
            ).to_dict(),
            "deepfake_score": score,
        }

    def _analysis_method(self) -> str:
        return "mediapipe" if self.face_detector.is_available() else "opencv_fallback"

    def analyze_image(self, image: Union[np.ndarray, str, bytes]) -> Dict[str, Any]:
        """Analyze a single image for face presence and a lightweight deepfake score."""
        try:
            image_array = self._load_image(image)
            face_boxes = self.detect_face_boxes(image_array)

            if not face_boxes:
                return {
                    "face_detected": False,
                    "num_faces": 0,
                    "deepfake_score": 0.0,
                    "faces": [],
                    "analysis_method": self._analysis_method(),
                    "message": "No faces detected",
                }

            faces: List[Dict[str, Any]] = []
            for face_id, (x1, y1, x2, y2) in enumerate(face_boxes):
                face_crop = image_array[y1:y2, x1:x2]
                faces.append(self._build_face_result(face_id, (x1, y1, x2, y2), face_crop))

            deepfake_scores = [face["deepfake_score"] for face in faces]
            overall_deepfake_score = float(np.mean(deepfake_scores)) if deepfake_scores else 0.0

            return {
                "face_detected": True,
                "num_faces": len(faces),
                "deepfake_score": overall_deepfake_score,
                "faces": faces,
                "analysis_method": self._analysis_method(),
            }

        except Exception as exc:
            logger.error("Image analysis failed: %s", exc)
            return {
                "face_detected": False,
                "num_faces": 0,
                "deepfake_score": 0.0,
                "faces": [],
                "error": str(exc),
            }

    def extract_frames_from_video(self, video_path: str, max_frames: int = 10) -> List[np.ndarray]:
        """Extract evenly spaced frames from a video file."""
        try:
            cap = cv2.VideoCapture(video_path)
            if not cap.isOpened():
                logger.error("Could not open video file: %s", video_path)
                return []

            total_frames = max(int(cap.get(cv2.CAP_PROP_FRAME_COUNT)), 0)
            frame_interval = 1 if total_frames <= max_frames else max(total_frames // max_frames, 1)

            frames: List[np.ndarray] = []
            frame_index = 0

            while True:
                ret, frame = cap.read()
                if not ret:
                    break

                if frame_index % frame_interval == 0:
                    frames.append(frame)
                    if len(frames) >= max_frames:
                        break

                frame_index += 1

            cap.release()
            logger.info("Extracted %s frames from video", len(frames))
            return frames

        except Exception as exc:
            logger.error("Failed to extract frames from video: %s", exc)
            return []

    def analyze_video(self, video_path: str, max_frames: int = 10) -> Dict[str, Any]:
        """Analyze a video by sampling frames and aggregating image analysis results."""
        try:
            frames = self.extract_frames_from_video(video_path, max_frames)
            if not frames:
                return {
                    "face_detected": False,
                    "num_faces": 0,
                    "deepfake_score": 0.0,
                    "frames_analyzed": 0,
                    "frame_results": [],
                    "error": "Could not extract frames from video",
                }

            frame_results: List[Dict[str, Any]] = []
            all_deepfake_scores: List[float] = []
            total_faces = 0

            for frame_id, frame in enumerate(frames):
                frame_analysis = self.analyze_image(frame)
                frame_results.append(
                    {
                        "frame_id": frame_id,
                        "face_detected": frame_analysis.get("face_detected", False),
                        "num_faces": frame_analysis.get("num_faces", 0),
                        "deepfake_score": frame_analysis.get("deepfake_score", 0.0),
                        "analysis_method": frame_analysis.get("analysis_method", self._analysis_method()),
                    }
                )

                if frame_analysis.get("face_detected"):
                    total_faces += int(frame_analysis.get("num_faces", 0))
                    all_deepfake_scores.extend(
                        [
                            float(face.get("deepfake_score", 0.0))
                            for face in frame_analysis.get("faces", [])
                        ]
                    )

            overall_deepfake_score = float(np.mean(all_deepfake_scores)) if all_deepfake_scores else 0.0

            return {
                "face_detected": total_faces > 0,
                "num_faces": total_faces,
                "deepfake_score": overall_deepfake_score,
                "frames_analyzed": len(frames),
                "frame_results": frame_results,
                "analysis_method": self._analysis_method(),
            }

        except Exception as exc:
            logger.error("Video analysis failed: %s", exc)
            return {
                "face_detected": False,
                "num_faces": 0,
                "deepfake_score": 0.0,
                "frames_analyzed": 0,
                "frame_results": [],
                "error": str(exc),
            }

    def get_model_info(self) -> Dict[str, Any]:
        """Get information about the service and loaded models."""
        return {
            "yolo_model_loaded": self.yolo_model is not None,
            "deepfake_model_loaded": self.deepfake_model == "onnx",
            "deepfake_model_type": self.deepfake_model,
            "models_directory": str(self.models_dir),
            "confidence_threshold": self.confidence_threshold,
            "analysis_method": self._analysis_method(),
        }

"""
Face detection service using MediaPipe
High accuracy, fast inference for offline deployment
"""

import cv2
import numpy as np
from typing import List, Tuple, Optional
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

try:
    import mediapipe as mp
    MEDIAPIPE_AVAILABLE = True
except ImportError:
    MEDIAPIPE_AVAILABLE = False
    logger.warning("MediaPipe not installed, face detection will use fallback")


class FaceDetector:
    """Face detection using MediaPipe Face Detection"""
    
    def __init__(self, model_selection: int = 0, min_detection_confidence: float = 0.5):
        """
        Initialize MediaPipe Face Detection
        
        Args:
            model_selection: 0 for short-range (up to 2m), 1 for long-range (up to 5m)
            min_detection_confidence: Minimum confidence for detection
        """
        self.model_selection = model_selection
        self.min_detection_confidence = min_detection_confidence
        self._face_detection = None
        self._initialized = False
        logger.info("Face detector initialized (lazy loading enabled)")
    
    def _initialize(self):
        """Initialize MediaPipe Face Detection"""
        if self._initialized or not MEDIAPIPE_AVAILABLE:
            return
        
        try:
            logger.info("Initializing MediaPipe Face Detection...")
            
            # Initialize MediaPipe Face Detection
            self._face_detection = mp.solutions.face_detection.FaceDetection(
                model_selection=self.model_selection,
                min_detection_confidence=self.min_detection_confidence
            )
            
            self._initialized = True
            logger.info("✓ MediaPipe Face Detection initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize MediaPipe Face Detection: {e}")
            self._face_detection = None
    
    def detect_faces(self, frame: np.ndarray) -> List[np.ndarray]:
        """
        Detect faces in frame and return face crops
        
        Args:
            frame: Input frame (BGR format from cv2)
        
        Returns:
            List of face crops as numpy arrays
        """
        try:
            # Initialize if needed
            self._initialize()
            
            if self._face_detection is None:
                logger.warning("MediaPipe Face Detection not available, using fallback")
                return self._fallback_detection(frame)
            
            # Convert BGR to RGB (MediaPipe expects RGB)
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            # Detect faces
            results = self._face_detection.process(rgb_frame)
            
            if results.detections is None:
                return []
            
            face_crops = []
            h, w = frame.shape[:2]
            
            for detection in results.detections:
                # Get bounding box
                bbox = detection.location_data.relative_bounding_box
                
                # Convert to absolute coordinates
                x1 = int(bbox.xmin * w)
                y1 = int(bbox.ymin * h)
                width = int(bbox.width * w)
                height = int(bbox.height * h)
                
                # Ensure coordinates are within frame bounds
                x1 = max(0, x1)
                y1 = max(0, y1)
                x2 = min(w, x1 + width)
                y2 = min(h, y1 + height)
                
                # Extract face crop
                if x2 > x1 and y2 > y1:
                    face_crop = frame[y1:y2, x1:x2]
                    face_crops.append(face_crop)
            
            logger.debug(f"Detected {len(face_crops)} faces")
            return face_crops
            
        except Exception as e:
            logger.error(f"Face detection failed: {e}")
            return []
    
    def detect_face_boxes(self, frame: np.ndarray) -> List[Tuple[int, int, int, int]]:
        """
        Detect faces and return bounding boxes
        
        Args:
            frame: Input frame (BGR format from cv2)
        
        Returns:
            List of bounding boxes as (x1, y1, x2, y2)
        """
        try:
            # Initialize if needed
            self._initialize()
            
            if self._face_detection is None:
                logger.warning("MediaPipe Face Detection not available, using fallback")
                return self._fallback_detection_boxes(frame)
            
            # Convert BGR to RGB
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            # Detect faces
            results = self._face_detection.process(rgb_frame)
            
            if results.detections is None:
                return []
            
            boxes = []
            h, w = frame.shape[:2]
            
            for detection in results.detections:
                bbox = detection.location_data.relative_bounding_box
                
                x1 = int(bbox.xmin * w)
                y1 = int(bbox.ymin * h)
                width = int(bbox.width * w)
                height = int(bbox.height * h)
                
                x1 = max(0, x1)
                y1 = max(0, y1)
                x2 = min(w, x1 + width)
                y2 = min(h, y1 + height)
                
                boxes.append((x1, y1, x2, y2))
            
            return boxes
            
        except Exception as e:
            logger.error(f"Face detection failed: {e}")
            return []
    
    def _fallback_detection(self, frame: np.ndarray) -> List[np.ndarray]:
        """Fallback face detection using OpenCV Haar cascade"""
        try:
            face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = face_cascade.detectMultiScale(
                gray,
                scaleFactor=1.1,
                minNeighbors=4,
                minSize=(48, 48)
            )
            
            face_crops = []
            for (x, y, w, h) in faces:
                face_crop = frame[y:y+h, x:x+w]
                face_crops.append(face_crop)
            
            return face_crops
            
        except Exception as e:
            logger.error(f"Fallback detection failed: {e}")
            return []
    
    def _fallback_detection_boxes(self, frame: np.ndarray) -> List[Tuple[int, int, int, int]]:
        """Fallback face detection using OpenCV Haar cascade"""
        try:
            face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = face_cascade.detectMultiScale(
                gray,
                scaleFactor=1.1,
                minNeighbors=4,
                minSize=(48, 48)
            )
            
            boxes = []
            for (x, y, w, h) in faces:
                boxes.append((x, y, x+w, y+h))
            
            return boxes
            
        except Exception as e:
            logger.error(f"Fallback detection failed: {e}")
            return []
    
    def is_available(self) -> bool:
        """Check if MediaPipe Face Detection is available"""
        return MEDIAPIPE_AVAILABLE and self._initialized

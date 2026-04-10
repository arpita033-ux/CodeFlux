"""
Video processing optimization utilities
Implements frame skipping and batch processing for edge deployment
"""

import cv2
import numpy as np
from typing import List, Tuple, Generator, Optional
import logging
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class VideoConfig:
    """Configuration for video processing optimization"""
    skip_frames: int = 2  # Skip every N frames (default: 2)
    batch_size: int = 4   # Process N frames at once (default: 4)
    target_fps: int = 15  # Target FPS for analysis (default: 15)
    max_frames: int = 30  # Maximum frames to analyze (default: 30)
    resize_dim: Tuple[int, int] = (224, 224)  # Target resolution


class VideoOptimizer:
    """Optimized video processor with frame skipping and batch processing"""
    
    def __init__(self, config: Optional[VideoConfig] = None):
        self.config = config or VideoConfig()
        logger.info(f"VideoOptimizer initialized: skip={self.config.skip_frames}, "
                   f"batch={self.config.batch_size}, target_fps={self.config.target_fps}")
    
    def extract_frames_with_skip(
        self,
        video_path: str
    ) -> Generator[np.ndarray, None, None]:
        """
        Extract frames from video with frame skipping
        
        Args:
            video_path: Path to video file
        
        Yields:
            Frames as numpy arrays
        """
        cap = cv2.VideoCapture(video_path)
        
        if not cap.isOpened():
            logger.error(f"Cannot open video: {video_path}")
            return
        
        fps = cap.get(cv2.CAP_PROP_FPS)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        
        logger.info(f"Video info: FPS={fps:.2f}, Total Frames={total_frames}")
        
        # Calculate frame skip to achieve target FPS
        if fps > self.config.target_fps:
            skip_interval = int(fps / self.config.target_fps)
        else:
            skip_interval = 1
        
        frame_count = 0
        extracted_count = 0
        
        while True:
            ret, frame = cap.read()
            
            if not ret:
                break
            
            # Skip frames based on interval
            if frame_count % skip_interval == 0:
                # Resize frame for faster processing
                resized_frame = cv2.resize(frame, self.config.resize_dim)
                yield resized_frame
                extracted_count += 1
                
                # Stop if max frames reached
                if extracted_count >= self.config.max_frames:
                    break
            
            frame_count += 1
        
        cap.release()
        logger.info(f"Extracted {extracted_count} frames from {frame_count} total frames")
    
    def batch_frames(
        self,
        frames: List[np.ndarray]
    ) -> List[np.ndarray]:
        """
        Batch frames for efficient processing
        
        Args:
            frames: List of frames
        
        Returns:
            List of batches
        """
        batches = []
        for i in range(0, len(frames), self.config.batch_size):
            batch = frames[i:i + self.config.batch_size]
            batches.append(np.array(batch))
        
        logger.info(f"Created {len(batches)} batches from {len(frames)} frames")
        return batches
    
    def process_video_optimized(
        self,
        video_path: str,
        process_fn: callable
    ) -> List[any]:
        """
        Process video with optimization (frame skipping + batch processing)
        
        Args:
            video_path: Path to video file
            process_fn: Function to process batch of frames
        
        Returns:
            List of results
        """
        # Extract frames with skipping
        frames = list(self.extract_frames_with_skip(video_path))
        
        if not frames:
            logger.warning("No frames extracted from video")
            return []
        
        # Convert to normalized format
        normalized_frames = [frame.astype(np.float32) / 255.0 for frame in frames]
        
        # Create batches
        batches = self.batch_frames(normalized_frames)
        
        # Process each batch
        results = []
        for batch in batches:
            batch_result = process_fn(batch)
            results.extend(batch_result)
        
        logger.info(f"Processed {len(results)} frames")
        return results
    
    def get_video_info(self, video_path: str) -> dict:
        """Get video metadata"""
        cap = cv2.VideoCapture(video_path)
        
        if not cap.isOpened():
            return {"error": "Cannot open video"}
        
        info = {
            "fps": cap.get(cv2.CAP_PROP_FPS),
            "frame_count": int(cap.get(cv2.CAP_PROP_FRAME_COUNT)),
            "width": int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
            "height": int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
            "duration": int(cap.get(cv2.CAP_PROP_FRAME_COUNT) / cap.get(cv2.CAP_PROP_FPS))
        }
        
        cap.release()
        return info


class FrameProcessor:
    """Fast frame processor for edge deployment"""
    
    def __init__(self, target_size: Tuple[int, int] = (224, 224)):
        self.target_size = target_size
    
    def preprocess_frame(self, frame: np.ndarray) -> np.ndarray:
        """
        Fast preprocessing for single frame
        
        Args:
            frame: Input frame
        
        Returns:
            Preprocessed frame
        """
        # Resize
        resized = cv2.resize(frame, self.target_size)
        
        # Normalize (fast)
        normalized = resized.astype(np.float32) / 255.0
        
        # Add batch dimension
        batched = np.expand_dims(normalized, axis=0)
        
        return batched
    
    def preprocess_batch(self, frames: List[np.ndarray]) -> np.ndarray:
        """
        Fast preprocessing for batch of frames
        
        Args:
            frames: List of frames
        
        Returns:
            Preprocessed batch
        """
        # Resize all frames
        resized = [cv2.resize(frame, self.target_size) for frame in frames]
        
        # Convert to numpy array
        array = np.array(resized, dtype=np.float32)
        
        # Normalize
        normalized = array / 255.0
        
        return normalized
    
    def extract_key_frames(
        self,
        frames: List[np.ndarray],
        threshold: float = 30.0
    ) -> List[int]:
        """
        Extract key frames based on scene change detection
        
        Args:
            frames: List of frames
            threshold: Difference threshold for scene change
        
        Returns:
            Indices of key frames
        """
        if len(frames) < 2:
            return list(range(len(frames)))
        
        key_indices = [0]
        prev_gray = cv2.cvtColor(frames[0], cv2.COLOR_BGR2GRAY)
        
        for i in range(1, len(frames)):
            curr_gray = cv2.cvtColor(frames[i], cv2.COLOR_BGR2GRAY)
            
            # Calculate frame difference
            diff = cv2.absdiff(prev_gray, curr_gray)
            mean_diff = np.mean(diff)
            
            if mean_diff > threshold:
                key_indices.append(i)
                prev_gray = curr_gray
        
        return key_indices

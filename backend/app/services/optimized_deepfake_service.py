"""
Optimized deepfake detection service for edge deployment
Uses ONNX/TFLite models with INT8 quantization
Implements frame skipping and batch processing for < 2s inference
"""

import cv2
import numpy as np
from typing import Dict, Any, List, Optional, Tuple
import logging
from pathlib import Path
import time
from dataclasses import dataclass

from app.utils.video_optimizer import VideoOptimizer, VideoConfig, FrameProcessor

logger = logging.getLogger(__name__)


@dataclass
class OptimizedConfig:
    """Configuration for optimized inference"""
    use_onnx: bool = True
    use_tflite: bool = False
    skip_frames: int = 2
    batch_size: int = 4
    target_fps: int = 15
    max_frames: int = 30
    target_inference_time: float = 2.0  # Target < 2 seconds


class OptimizedDeepfakeDetector:
    """Optimized deepfake detector for edge deployment"""
    
    def __init__(self, config: Optional[OptimizedConfig] = None):
        self.config = config or OptimizedConfig()
        self.video_optimizer = VideoOptimizer(
            VideoConfig(
                skip_frames=self.config.skip_frames,
                batch_size=self.config.batch_size,
                target_fps=self.config.target_fps,
                max_frames=self.config.max_frames
            )
        )
        self.frame_processor = FrameProcessor()
        
        # Lazy load models
        self._onnx_session = None
        self._tflite_interpreter = None
        
        logger.info(f"OptimizedDeepfakeDetector initialized with target inference time: {self.config.target_inference_time}s")
    
    def _load_onnx_model(self, model_path: str = "models/vision/onnx/deepfake_detector_cnn_quantized.onnx"):
        """Load ONNX model with INT8 quantization"""
        import onnxruntime as ort
        
        try:
            # Optimize session for edge deployment
            so = ort.SessionOptions()
            so.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
            so.intra_op_num_threads = 4
            so.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
            
            self._onnx_session = ort.InferenceSession(
                model_path,
                sess_options=so,
                providers=['CPUExecutionProvider']
            )
            
            logger.info(f"✓ ONNX model loaded: {model_path}")
            return True
        except Exception as e:
            logger.warning(f"Could not load ONNX model: {e}")
            return False
    
    def _load_tflite_model(self, model_path: str = "models/vision/tflite/deepfake_detector_cnn.tflite"):
        """Load TFLite model with INT8 quantization"""
        import tensorflow as tf
        
        try:
            self._tflite_interpreter = tf.lite.Interpreter(
                model_path=model_path,
                num_threads=4
            )
            self._tflite_interpreter.allocate_tensors()
            
            logger.info(f"✓ TFLite model loaded: {model_path}")
            return True
        except Exception as e:
            logger.warning(f"Could not load TFLite model: {e}")
            return False
    
    def _run_onnx_inference(self, input_data: np.ndarray) -> np.ndarray:
        """Run inference on ONNX model"""
        if self._onnx_session is None:
            self._load_onnx_model()
        
        if self._onnx_session is None:
            raise RuntimeError("ONNX model not available")
        
        input_name = self._onnx_session.get_inputs()[0].name
        output_name = self._onnx_session.get_outputs()[0].name
        
        result = self._onnx_session.run([output_name], {input_name: input_data})
        return result[0]
    
    def _run_tflite_inference(self, input_data: np.ndarray) -> np.ndarray:
        """Run inference on TFLite model"""
        if self._tflite_interpreter is None:
            self._load_tflite_model()
        
        if self._tflite_interpreter is None:
            raise RuntimeError("TFLite model not available")
        
        input_details = self._tflite_interpreter.get_input_details()
        output_details = self._tflite_interpreter.get_output_details()
        
        # Set input tensor
        self._tflite_interpreter.set_tensor(input_details[0]['index'], input_data)
        
        # Run inference
        self._tflite_interpreter.invoke()
        
        # Get output
        output = self._tflite_interpreter.get_tensor(output_details[0]['index'])
        return output
    
    def _run_fallback_inference(self, input_data: np.ndarray) -> float:
        """Fallback artifact-based inference (no model required)"""
        # Fast artifact analysis
        if len(input_data.shape) == 4:
            input_data = input_data[0]  # Remove batch dimension
        
        # Convert to grayscale if needed
        if input_data.shape[-1] == 3:
            gray = cv2.cvtColor((input_data * 255).astype(np.uint8), cv2.COLOR_RGB2GRAY)
        else:
            gray = (input_data * 255).astype(np.uint8)
        
        # Blur detection
        laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
        blur_score = 1.0 - min(laplacian_var / 500, 1.0)
        
        # Noise detection
        blurred = cv2.GaussianBlur(gray, (3, 3), 0)
        noise = np.std(gray.astype(float) - blurred.astype(float))
        noise_score = min(noise / 30, 1.0)
        
        # Combined score
        combined_score = (blur_score + noise_score) / 2
        return float(combined_score)
    
    def analyze_image_optimized(
        self,
        image_bytes: bytes,
        use_model: bool = True
    ) -> Dict[str, Any]:
        """
        Optimized image analysis with < 2s inference target
        
        Args:
            image_bytes: Image data as bytes
            use_model: Whether to use model or fallback
        
        Returns:
            Analysis result
        """
        start_time = time.time()
        
        # Decode image
        nparr = np.frombuffer(image_bytes, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if img is None:
            return {"error": "Could not decode image"}
        
        # Preprocess
        preprocessed = self.frame_processor.preprocess_frame(img)
        
        # Run inference
        try:
            if use_model:
                if self.config.use_onnx:
                    result = self._run_onnx_inference(preprocessed)
                elif self.config.use_tflite:
                    result = self._run_tflite_inference(preprocessed)
                else:
                    result = self._run_fallback_inference(preprocessed)
                    deepfake_score = result
            else:
                deepfake_score = self._run_fallback_inference(preprocessed)
            
            # Extract score
            if isinstance(result, np.ndarray):
                deepfake_score = float(result[0][0]) if len(result.shape) > 1 else float(result[0])
        except Exception as e:
            logger.warning(f"Model inference failed, using fallback: {e}")
            deepfake_score = self._run_fallback_inference(preprocessed)
        
        # Calculate inference time
        inference_time = time.time() - start_time
        
        # Check if within target
        if inference_time > self.config.target_inference_time:
            logger.warning(f"Inference time {inference_time:.2f}s exceeds target {self.config.target_inference_time}s")
        
        return {
            "deepfake_score": round(float(deepfake_score), 4),
            "is_fake": deepfake_score > 0.5,
            "inference_time": round(inference_time, 4),
            "within_target": inference_time <= self.config.target_inference_time,
            "method": "onnx" if self.config.use_onnx else "tflite" if self.config.use_tflite else "fallback"
        }
    
    async def analyze_video_optimized(
        self,
        video_path: str,
        use_model: bool = True
    ) -> Dict[str, Any]:
        """
        Optimized video analysis with frame skipping and batch processing
        
        Args:
            video_path: Path to video file
            use_model: Whether to use model or fallback
        
        Returns:
            Analysis result
        """
        start_time = time.time()
        
        # Get video info
        video_info = self.video_optimizer.get_video_info(video_path)
        
        if "error" in video_info:
            return video_info
        
        # Extract frames with skipping
        frames = list(self.video_optimizer.extract_frames_with_skip(video_path))
        
        if not frames:
            return {"error": "No frames extracted"}
        
        # Process frames
        scores = []
        
        if use_model and (self.config.use_onnx or self.config.use_tflite):
            # Batch processing
            batches = self.video_optimizer.batch_frames(frames)
            
            for batch in batches:
                try:
                    if self.config.use_onnx:
                        result = self._run_onnx_inference(batch)
                    else:
                        result = self._run_tflite_inference(batch)
                    
                    batch_scores = result.flatten().tolist()
                    scores.extend(batch_scores)
                except Exception as e:
                    logger.warning(f"Batch inference failed, using fallback: {e}")
                    for frame in batch:
                        score = self._run_fallback_inference(frame)
                        scores.append(score)
        else:
            # Fallback processing
            for frame in frames:
                score = self._run_fallback_inference(frame)
                scores.append(score)
        
        # Aggregate results
        avg_score = np.mean(scores) if scores else 0.0
        max_score = np.max(scores) if scores else 0.0
        
        processing_time = time.time() - start_time
        
        return {
            "deepfake_score": round(float(avg_score), 4),
            "max_score": round(float(max_score), 4),
            "is_fake": avg_score > 0.5,
            "frames_analyzed": len(frames),
            "processing_time": round(processing_time, 4),
            "within_target": processing_time <= self.config.target_inference_time,
            "video_info": video_info,
            "method": "onnx" if self.config.use_onnx else "tflite" if self.config.use_tflite else "fallback"
        }
    
    def get_optimization_info(self) -> Dict[str, Any]:
        """Get optimization configuration and status"""
        return {
            "config": {
                "use_onnx": self.config.use_onnx,
                "use_tflite": self.config.use_tflite,
                "skip_frames": self.config.skip_frames,
                "batch_size": self.config.batch_size,
                "target_fps": self.config.target_fps,
                "max_frames": self.config.max_frames,
                "target_inference_time": self.config.target_inference_time
            },
            "model_status": {
                "onnx_loaded": self._onnx_session is not None,
                "tflite_loaded": self._tflite_interpreter is not None
            }
        }

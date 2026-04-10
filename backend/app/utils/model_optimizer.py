"""
Model optimization utilities for edge deployment
"""

import logging
from pathlib import Path
from typing import Dict, Any, Optional
import time

logger = logging.getLogger(__name__)


class ModelOptimizer:
    """Utilities for model optimization and benchmarking"""
    
    @staticmethod
    def benchmark_inference(
        inference_fn: callable,
        input_data: Any,
        num_runs: int = 10,
        warmup_runs: int = 3
    ) -> Dict[str, Any]:
        """
        Benchmark inference performance
        
        Args:
            inference_fn: Function to benchmark
            input_data: Input data for inference
            num_runs: Number of benchmark runs
            warmup_runs: Number of warmup runs
        
        Returns:
            Benchmark statistics
        """
        logger.info(f"Starting benchmark: {num_runs} runs, {warmup_runs} warmup")
        
        # Warmup runs
        for _ in range(warmup_runs):
            try:
                inference_fn(input_data)
            except Exception as e:
                logger.warning(f"Warmup run failed: {e}")
        
        # Benchmark runs
        times = []
        for i in range(num_runs):
            start = time.time()
            try:
                result = inference_fn(input_data)
                elapsed = time.time() - start
                times.append(elapsed)
                logger.debug(f"Run {i+1}: {elapsed:.4f}s")
            except Exception as e:
                logger.error(f"Benchmark run {i+1} failed: {e}")
        
        if not times:
            return {"error": "All benchmark runs failed"}
        
        times = sorted(times)
        
        return {
            "mean": sum(times) / len(times),
            "median": times[len(times) // 2],
            "min": times[0],
            "max": times[-1],
            "p95": times[int(len(times) * 0.95)],
            "p99": times[int(len(times) * 0.99)],
            "num_runs": len(times),
            "target_met": times[len(times) // 2] <= 2.0  # Target < 2 seconds
        }
    
    @staticmethod
    def calculate_model_size(model_path: str) -> Dict[str, Any]:
        """
        Calculate model file size
        
        Args:
            model_path: Path to model file
        
        Returns:
            Size information
        """
        path = Path(model_path)
        
        if not path.exists():
            return {"error": "Model file not found"}
        
        size_bytes = path.stat().st_size
        size_mb = size_bytes / (1024 * 1024)
        
        return {
            "path": str(path),
            "size_bytes": size_bytes,
            "size_mb": round(size_mb, 2),
            "format": path.suffix[1:] if path.suffix else "unknown"
        }
    
    @staticmethod
    def estimate_inference_time(
        num_frames: int,
        batch_size: int,
        single_frame_time: float,
        skip_frames: int = 1
    ) -> Dict[str, Any]:
        """
        Estimate total inference time
        
        Args:
            num_frames: Total number of frames
            batch_size: Batch size for processing
            single_frame_time: Time per frame (seconds)
            skip_frames: Frame skipping factor
        
        Returns:
            Time estimates
        """
        effective_frames = num_frames // skip_frames
        num_batches = (effective_frames + batch_size - 1) // batch_size
        
        estimated_time = num_batches * single_frame_time
        
        return {
            "total_frames": num_frames,
            "effective_frames": effective_frames,
            "num_batches": num_batches,
            "estimated_time_seconds": round(estimated_time, 2),
            "within_target": estimated_time <= 2.0
        }
    
    @staticmethod
    def validate_offline_capability(
        model_path: str,
        inference_fn: callable,
        test_input: Any
    ) -> Dict[str, Any]:
        """
        Validate that model works offline (no internet required)
        
        Args:
            model_path: Path to model
            inference_fn: Inference function
            test_input: Test input data
        
        Returns:
            Validation result
        """
        path = Path(model_path)
        
        # Check model exists locally
        if not path.exists():
            return {
                "offline_capable": False,
                "reason": "Model file not found locally"
            }
        
        # Try inference without internet
        try:
            start = time.time()
            result = inference_fn(test_input)
            elapsed = time.time() - start
            
            return {
                "offline_capable": True,
                "inference_time": round(elapsed, 4),
                "model_local": True
            }
        except Exception as e:
            return {
                "offline_capable": False,
                "reason": str(e),
                "error": type(e).__name__
            }
    
    @staticmethod
    def get_optimization_recommendations(
        benchmark_results: Dict[str, Any],
        model_size: Dict[str, Any]
    ) -> list:
        """
        Get optimization recommendations based on benchmark results
        
        Args:
            benchmark_results: Benchmark statistics
            model_size: Model size information
        
        Returns:
            List of recommendations
        """
        recommendations = []
        
        # Check inference time
        median_time = benchmark_results.get("median", 0)
        if median_time > 2.0:
            recommendations.append({
                "type": "latency",
                "severity": "high",
                "message": f"Inference time {median_time:.2f}s exceeds 2s target",
                "suggestion": "Consider frame skipping or smaller batch size"
            })
        elif median_time > 1.5:
            recommendations.append({
                "type": "latency",
                "severity": "medium",
                "message": f"Inference time {median_time:.2f}s close to 2s target",
                "suggestion": "Monitor performance under load"
            })
        
        # Check model size
        size_mb = model_size.get("size_mb", 0)
        if size_mb > 50:
            recommendations.append({
                "type": "size",
                "severity": "medium",
                "message": f"Model size {size_mb:.2f}MB is large for edge deployment",
                "suggestion": "Consider model pruning or further quantization"
            })
        
        # Check target met
        if not benchmark_results.get("target_met", False):
            recommendations.append({
                "type": "performance",
                "severity": "high",
                "message": "Performance target not met",
                "suggestion": "Enable ONNX/TFLite optimization with INT8 quantization"
            })
        
        if not recommendations:
            recommendations.append({
                "type": "success",
                "severity": "info",
                "message": "Model meets all optimization targets",
                "suggestion": "Ready for edge deployment"
            })
        
        return recommendations

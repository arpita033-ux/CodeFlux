"""
Model loading and inference service
"""

import os
import logging
from typing import Dict, Any, Optional
from pathlib import Path
import onnxruntime as ort
import tensorflow as tf
import torch

logger = logging.getLogger(__name__)


class ModelService:
    """Service for loading and running AI models"""
    
    def __init__(self, models_dir: str = "models"):
        self.models_dir = Path(models_dir)
        self.loaded_models: Dict[str, Any] = {}
        self.available_models = self._scan_models()
    
    def _scan_models(self) -> Dict[str, Dict[str, Any]]:
        """Scan models directory for available models"""
        models = {
            "vision": [],
            "audio": [],
            "vlm": [],
            "llm": []
        }
        
        for model_type in models.keys():
            type_dir = self.models_dir / model_type
            if type_dir.exists():
                for model_file in type_dir.rglob("*"):
                    if model_file.is_file() and model_file.suffix in ['.onnx', '.tflite', '.pt', '.pth', '.gguf']:
                        models[model_type].append({
                            "name": model_file.stem,
                            "path": str(model_file),
                            "format": model_file.suffix[1:],  # Remove the dot
                            "size": model_file.stat().st_size
                        })
        
        return models
    
    async def load_model(self, model_type: str, model_name: str) -> bool:
        """Load a model into memory"""
        try:
            model_info = self._find_model(model_type, model_name)
            if not model_info:
                logger.error(f"Model {model_name} not found in {model_type}")
                return False
            
            model_key = f"{model_type}_{model_name}"
            
            if model_key in self.loaded_models:
                logger.info(f"Model {model_key} already loaded")
                return True
            
            # Load model based on format
            if model_info["format"] == "onnx":
                session = ort.InferenceSession(model_info["path"])
                self.loaded_models[model_key] = {
                    "type": "onnx",
                    "session": session,
                    "info": model_info
                }
            elif model_info["format"] == "tflite":
                interpreter = tf.lite.Interpreter(model_path=model_info["path"])
                interpreter.allocate_tensors()
                self.loaded_models[model_key] = {
                    "type": "tflite",
                    "interpreter": interpreter,
                    "info": model_info
                }
            elif model_info["format"] in ["pt", "pth"]:
                device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
                model = torch.load(model_info["path"], map_location=device)
                model.eval()
                self.loaded_models[model_key] = {
                    "type": "pytorch",
                    "model": model,
                    "device": device,
                    "info": model_info
                }
            
            logger.info(f"Model {model_key} loaded successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to load model {model_name}: {e}")
            return False
    
    def _find_model(self, model_type: str, model_name: str) -> Optional[Dict[str, Any]]:
        """Find model information"""
        for model in self.available_models.get(model_type, []):
            if model["name"] == model_name:
                return model
        return None
    
    async def unload_model(self, model_type: str, model_name: str) -> bool:
        """Unload a model from memory"""
        model_key = f"{model_type}_{model_name}"
        if model_key in self.loaded_models:
            del self.loaded_models[model_key]
            logger.info(f"Model {model_key} unloaded")
            return True
        return False
    
    async def run_inference(self, model_type: str, model_name: str, input_data: Any) -> Dict[str, Any]:
        """Run inference on a loaded model"""
        model_key = f"{model_type}_{model_name}"
        
        if model_key not in self.loaded_models:
            return {"error": f"Model {model_key} not loaded"}
        
        try:
            model = self.loaded_models[model_key]
            
            if model["type"] == "onnx":
                # TODO: Implement ONNX inference
                return {"status": "inference_not_implemented", "type": "onnx"}
            elif model["type"] == "tflite":
                # TODO: Implement TensorFlow Lite inference
                return {"status": "inference_not_implemented", "type": "tflite"}
            elif model["type"] == "pytorch":
                # TODO: Implement PyTorch inference
                return {"status": "inference_not_implemented", "type": "pytorch"}
            
        except Exception as e:
            logger.error(f"Inference failed for {model_key}: {e}")
            return {"error": str(e)}
    
    def get_model_info(self, model_type: str, model_name: str) -> Optional[Dict[str, Any]]:
        """Get model information"""
        return self._find_model(model_type, model_name)
    
    def list_models(self) -> Dict[str, Any]:
        """List all available models"""
        return self.available_models
    
    def list_loaded_models(self) -> Dict[str, Any]:
        """List currently loaded models"""
        return {
            key: {
                "type": model["type"],
                "info": model["info"]
            }
            for key, model in self.loaded_models.items()
        }

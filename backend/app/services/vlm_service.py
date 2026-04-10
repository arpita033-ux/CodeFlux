"""
Vision-Language Model (VLM) Service for Deepfake Explanation
Provides natural language explanations of detected anomalies
Supports offline inference with lightweight fallback
"""

import cv2
import numpy as np
from typing import Dict, Any, List, Optional, Tuple
import logging
from pathlib import Path
from datetime import datetime

from app.config import Config

logger = logging.getLogger(__name__)


class VLMExplanationEngine:
    """
    Hybrid VLM service that combines:
    1. Lightweight vision-language model (if available)
    2. Rule-based explanation engine (fallback)
    """
    
    def __init__(self, models_dir: str = "models/vlm"):
        self.models_dir = Path(models_dir)
        self.model = None
        self.processor = None
        self.model_type = "rule_based"  # Default to fast rule-based
        self.device = "cpu"
        self._model_loading_attempted = False
        
        # Initialize rule-based explanation templates (fast)
        self._init_explanation_templates()
        
        logger.info("VLM Explanation Engine initialized (rule-based mode, lazy loading enabled)")
    
    def _load_model(self):
        """Lazy load VLM model when needed"""
        if self._model_loading_attempted:
            return  # Already tried loading
        
        self._model_loading_attempted = True
        
        try:
            # Try loading BLIP (lightweight)
            self._try_load_blip()
        except Exception as e:
            logger.warning(f"Could not load BLIP: {e}")
            try:
                # Try loading lightweight LLaVA variant
                self._try_load_llava()
            except Exception as e2:
                logger.warning(f"Could not load LLaVA: {e2}")
                logger.info("Using rule-based explanation engine (no VLM model loaded)")
                self.model_type = "rule_based"
    
    def _try_load_blip(self):
        """Try to load BLIP model for image captioning (local only in offline mode)"""
        try:
            from transformers import BlipProcessor, BlipForConditionalGeneration
            import torch
            
            # In offline mode, only load from local directory
            if Config.is_offline():
                model_path = self.models_dir / "blip"
                if not model_path.exists():
                    raise Exception(f"Local BLIP model not found at {model_path}")
                model_name = str(model_path)
            else:
                model_name = "Salesforce/blip-image-captioning-base"
                logger.warning("⚠️ Online mode: will attempt to download model from HuggingFace")
            
            logger.info(f"Loading BLIP model: {model_name}")
            
            # Disable downloads in offline mode
            kwargs = {}
            if Config.is_offline():
                kwargs["local_files_only"] = True
            
            self.processor = BlipProcessor.from_pretrained(model_name, **kwargs)
            self.model = BlipForConditionalGeneration.from_pretrained(model_name, **kwargs)
            self.model.eval()
            
            self.model_type = "blip"
            logger.info("✅ BLIP model loaded successfully")
            
        except ImportError:
            raise Exception("transformers library not installed")
        except Exception as e:
            raise Exception(f"Failed to load BLIP: {e}")
    
    def _try_load_llava(self):
        """Try to load lightweight LLaVA variant (local only)"""
        try:
            # Try to load a smaller LLaVA model if available locally
            llava_path = self.models_dir / "llava-v1.5-7b"
            
            if not llava_path.exists():
                raise Exception("Local LLaVA model not found")
            
            # This would require llama-cpp-python or similar for local inference
            logger.info("LLaVA model path found, attempting to load...")
            
            # For now, skip actual loading as it requires significant setup
            raise Exception("LLaVA loading not implemented - using fallback")
            
        except Exception as e:
            raise e
    
    def _init_explanation_templates(self):
        """Initialize rule-based explanation templates"""
        
        # Artifact explanation templates
        self.artifact_explanations = {
            "blur_score": {
                "high": [
                    "Unnatural smoothing detected, suggesting digital manipulation",
                    "Excessive blur artifacts consistent with deepfake generation",
                    "Facial features appear artificially softened"
                ],
                "medium": [
                    "Some blurring present in facial regions",
                    "Minor smoothness inconsistencies detected"
                ],
                "low": [
                    "Natural texture and sharpness detected",
                    "Facial features appear authentic with appropriate detail"
                ]
            },
            "noise_score": {
                "high": [
                    "Unnatural noise patterns suggest synthetic generation",
                    "Inconsistent grain structure across facial regions",
                    "Digital artifacts visible in noise distribution"
                ],
                "medium": [
                    "Minor noise inconsistencies present",
                    "Some regions show atypical texture patterns"
                ],
                "low": [
                    "Natural noise distribution consistent with authentic media",
                    "Texture appears organic and consistent"
                ]
            },
            "edge_score": {
                "high": [
                    "Unnatural edge transitions around facial boundaries",
                    "Artifacts detected at face-background boundaries",
                    "Inconsistent edge sharpness suggests manipulation"
                ],
                "medium": [
                    "Some edge irregularities present",
                    "Boundary transitions show minor inconsistencies"
                ],
                "low": [
                    "Natural edge transitions consistent with real photography",
                    "Boundary regions appear authentic"
                ]
            },
            "frequency_score": {
                "high": [
                    "Unusual frequency distribution in high-detail regions",
                    "Missing or unnatural high-frequency components",
                    "Spectral anomalies suggest generation artifacts"
                ],
                "medium": [
                    "Some frequency domain irregularities",
                    "Minor spectral inconsistencies detected"
                ],
                "low": [
                    "Natural frequency spectrum consistent with authentic capture",
                    "Spectral distribution appears normal"
                ]
            },
            "symmetry_score": {
                "high": [
                    "Unnatural facial asymmetry detected",
                    "Inconsistent features between left and right sides",
                    "Asymmetry patterns atypical of natural faces"
                ],
                "medium": [
                    "Minor asymmetry inconsistencies",
                    "Some facial features show uneven distribution"
                ],
                "low": [
                    "Natural facial symmetry within expected range",
                    "Feature distribution appears balanced"
                ]
            },
            "texture_score": {
                "high": [
                    "Unnatural skin texture patterns detected",
                    "Skin appears artificially generated with repetitive patterns",
                    "Texture inconsistencies suggest digital synthesis"
                ],
                "medium": [
                    "Minor texture irregularities in skin regions",
                    "Some areas show unnatural smoothness"
                ],
                "low": [
                    "Natural skin texture with appropriate variation",
                    "Pore and skin detail appears authentic"
                ]
            }
        }
        
        # Overall assessment templates
        self.overall_assessments = {
            "high_fake": [
                "High confidence of manipulation. Multiple artifacts consistent with deepfake generation detected.",
                "Significant indicators of synthetic media present. Facial regions show signs of AI generation.",
                "Strong evidence of digital manipulation across multiple analysis dimensions."
            ],
            "medium_fake": [
                "Some suspicious artifacts detected. Possible manipulation but requires further verification.",
                "Moderate indicators of synthetic content. Some facial regions show anomalies.",
                "Potential deepfake characteristics present, though not conclusive."
            ],
            "low_fake": [
                "Minimal suspicious artifacts. Media appears likely authentic.",
                "Few anomalies detected. Content shows characteristics of genuine capture.",
                "Low probability of manipulation. Features consistent with authentic media."
            ],
            "uncertain": [
                "Analysis inconclusive. Unable to definitively determine authenticity.",
                "Conflicting indicators present. Manual review recommended.",
                "Insufficient confidence for definitive assessment."
            ]
        }
        
        # Scene reasoning templates
        self.scene_reasoning = {
            "single_face": {
                "fake": "Isolated subject with clear manipulation indicators. Direct portrait with synthetic facial features.",
                "real": "Single subject portrait with natural characteristics. Consistent lighting and authentic facial features."
            },
            "multiple_faces": {
                "fake": "Multiple subjects detected with varying anomaly scores. Potential selective manipulation of individuals.",
                "real": "Group scene with multiple subjects showing consistent authentic characteristics."
            },
            "no_face": {
                "generic": "Scene analyzed but no facial regions detected for deepfake assessment. General content without human subjects."
            }
        }
    
    def _get_score_level(self, score: float) -> str:
        """Convert numeric score to qualitative level"""
        if score > 0.6:
            return "high"
        elif score > 0.4:
            return "medium"
        else:
            return "low"
    
    def _select_template(self, templates: List[str], seed: int = 0) -> str:
        """Select a template deterministically based on seed"""
        if not templates:
            return "No specific observation."
        return templates[seed % len(templates)]
    
    def generate_rule_based_explanation(
        self,
        detection_result: Dict[str, Any],
        image: Optional[np.ndarray] = None
    ) -> Dict[str, Any]:
        """
        Generate explanation using rule-based approach
        This works completely offline without any ML model
        """
        explanations = []
        anomaly_descriptions = []
        scene_context = []
        
        # Get face detection info
        num_faces = detection_result.get("num_faces", 0)
        face_detected = detection_result.get("face_detected", False)
        deepfake_score = detection_result.get("deepfake_score", 0.0)
        is_fake = detection_result.get("is_fake", False)
        confidence = detection_result.get("confidence", 0.0)
        
        # Generate scene reasoning
        if not face_detected or num_faces == 0:
            scene_description = self.scene_reasoning["no_face"]["generic"]
        elif num_faces == 1:
            scene_description = self.scene_reasoning["single_face"]["fake" if is_fake else "real"]
        else:
            scene_description = self.scene_reasoning["multiple_faces"]["fake" if is_fake else "real"]
        
        scene_context.append(scene_description)
        
        # Get overall assessment
        if confidence < 0.3:
            overall = self._select_template(self.overall_assessments["uncertain"])
        elif is_fake and deepfake_score > 0.7:
            overall = self._select_template(self.overall_assessments["high_fake"])
        elif is_fake:
            overall = self._select_template(self.overall_assessments["medium_fake"])
        else:
            overall = self._select_template(self.overall_assessments["low_fake"])
        
        explanations.append(overall)
        
        # Analyze per-face artifacts if available
        faces = detection_result.get("faces", [])
        
        for i, face in enumerate(faces):
            face_explanations = []
            artifacts = face.get("artifacts", {})
            
            # Generate explanations for each artifact
            for artifact_name, score in artifacts.items():
                if artifact_name in self.artifact_explanations:
                    level = self._get_score_level(score)
                    templates = self.artifact_explanations[artifact_name].get(level, [])
                    if templates:
                        explanation = self._select_template(templates, seed=i)
                        face_explanations.append({
                            "artifact": artifact_name,
                            "score": round(score, 4),
                            "description": explanation
                        })
            
            if face_explanations:
                # Sort by score (highest first)
                face_explanations.sort(key=lambda x: x["score"], reverse=True)
                
                # Take top 3 most significant
                top_explanations = face_explanations[:3]
                
                face_summary = f"Face {i+1}: " + "; ".join([
                    f"{exp['description']}" for exp in top_explanations
                ])
                
                anomaly_descriptions.append({
                    "face_id": i,
                    "bbox": face.get("bbox", []),
                    "fake_score": face.get("fake_score", 0),
                    "key_anomalies": top_explanations
                })
        
        # Generate final summary
        if anomaly_descriptions:
            primary_face = anomaly_descriptions[0]
            summary = self._generate_summary(primary_face, deepfake_score, is_fake)
        else:
            summary = "No significant anomalies detected." if not is_fake else "Anomalies detected but details unavailable."
        
        return {
            "summary": summary,
            "scene_reasoning": scene_context[0] if scene_context else "",
            "overall_assessment": overall,
            "anomaly_details": anomaly_descriptions,
            "detection_confidence": round(confidence, 4),
            "is_fake": is_fake,
            "model_used": "rule_based_explanation_engine",
            "timestamp": datetime.now().isoformat()
        }
    
    def _generate_summary(
        self,
        primary_face: Dict[str, Any],
        overall_score: float,
        is_fake: bool
    ) -> str:
        """Generate a human-readable summary"""
        anomalies = primary_face.get("key_anomalies", [])
        
        if not anomalies:
            return "Analysis complete. No specific anomalies identified."
        
        # Get the most significant anomaly
        top_anomaly = anomalies[0]
        
        if is_fake and overall_score > 0.7:
            return f"Strong indicators of manipulation. {top_anomaly['description']}. Overall confidence: {round(overall_score * 100)}%"
        elif is_fake:
            return f"Potential manipulation detected. {top_anomaly['description']}. Review recommended."
        else:
            return f"Likely authentic. Minor observation: {top_anomaly['description']}."
    
    def explain_with_vlm(
        self,
        image: np.ndarray,
        detection_result: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Generate explanation using VLM model
        Falls back to rule-based if model not available
        """
        # Try to load model on first use (lazy loading)
        if not self._model_loading_attempted and self.model_type == "rule_based":
            logger.info("Attempting lazy model load...")
            self._load_model()
        
        # If we have a loaded VLM model, use it
        if self.model is not None and self.model_type == "blip":
            try:
                return self._explain_with_blip(image, detection_result)
            except Exception as e:
                logger.warning(f"BLIP explanation failed: {e}, using fallback")
                return self.generate_rule_based_explanation(detection_result, image)
        else:
            # Use rule-based fallback (fast, always works)
            return self.generate_rule_based_explanation(detection_result, image)
    
    def _explain_with_blip(
        self,
        image: np.ndarray,
        detection_result: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Generate explanation using BLIP model"""
        try:
            from PIL import Image
            import torch
            
            # Convert OpenCV image to PIL
            image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            pil_image = Image.fromarray(image_rgb)
            
            # Prepare prompt for BLIP
            is_fake = detection_result.get("is_fake", False)
            deepfake_score = detection_result.get("deepfake_score", 0.0)
            
            if is_fake:
                prompt = f"a manipulated face with {round(deepfake_score * 100)}% confidence of being fake"
            else:
                prompt = "a real authentic face"
            
            # Process image
            inputs = self.processor(pil_image, prompt, return_tensors="pt")
            
            # Generate caption/explanation
            with torch.no_grad():
                output = self.model.generate(**inputs, max_new_tokens=100)
            
            caption = self.processor.decode(output[0], skip_special_tokens=True)
            
            # Combine with rule-based for detailed explanation
            rule_based = self.generate_rule_based_explanation(detection_result, image)
            
            return {
                "summary": f"VLM Observation: {caption}. Technical Analysis: {rule_based['summary']}",
                "scene_reasoning": rule_based["scene_reasoning"],
                "overall_assessment": rule_based["overall_assessment"],
                "anomaly_details": rule_based["anomaly_details"],
                "vlm_caption": caption,
                "detection_confidence": rule_based["detection_confidence"],
                "is_fake": is_fake,
                "model_used": "blip_vlm",
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"BLIP explanation error: {e}")
            raise e


class VLMService:
    """Main service for VLM-based deepfake explanations"""
    
    def __init__(self):
        self.explanation_engine = VLMExplanationEngine()
        logger.info("VLM Service initialized")
    
    async def explain_detection(
        self,
        image_bytes: bytes,
        detection_result: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Generate explanation for a deepfake detection result
        
        Args:
            image_bytes: Raw image bytes
            detection_result: Result from deepfake detection
            
        Returns:
            Dictionary with explanation details
        """
        try:
            # Convert bytes to image
            nparr = np.frombuffer(image_bytes, np.uint8)
            image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            if image is None:
                return {
                    "error": "Could not decode image",
                    "explanation": None,
                    "model_used": "none"
                }
            
            # Generate explanation
            explanation = self.explanation_engine.explain_with_vlm(image, detection_result)
            
            return {
                "success": True,
                "explanation": explanation,
                "model_type": self.explanation_engine.model_type,
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"VLM explanation service error: {e}")
            import traceback
            traceback.print_exc()
            return {
                "success": False,
                "error": str(e),
                "explanation": None,
                "model_used": "error_fallback"
            }
    
    async def explain_video_frame(
        self,
        frame: np.ndarray,
        detection_result: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Generate explanation for a video frame
        
        Args:
            frame: Video frame as numpy array
            detection_result: Result from deepfake detection
            
        Returns:
            Dictionary with explanation details
        """
        try:
            explanation = self.explanation_engine.explain_with_vlm(frame, detection_result)
            
            return {
                "success": True,
                "explanation": explanation,
                "model_type": self.explanation_engine.model_type,
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"VLM video explanation error: {e}")
            return {
                "success": False,
                "error": str(e),
                "explanation": None
            }
    
    def get_model_info(self) -> Dict[str, Any]:
        """Get information about the loaded model"""
        return {
            "model_type": self.explanation_engine.model_type,
            "model_loaded": self.explanation_engine.model is not None,
            "device": self.explanation_engine.device,
            "mode": "vlm" if self.explanation_engine.model else "rule_based",
            "capabilities": [
                "deepfake_explanation",
                "anomaly_description",
                "scene_reasoning",
                "artifact_analysis"
            ]
        }

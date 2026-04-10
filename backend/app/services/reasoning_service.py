"""
Local LLM Reasoning Service for Deepfake Detection
Combines vision, audio, and VLM analysis to provide final reasoning
Supports LLaMA/Mistral with rule-based fallback
"""

import logging
from typing import Dict, Any, Optional
from pathlib import Path
from datetime import datetime
import json

logger = logging.getLogger(__name__)


class ReasoningService:
    """
    Hybrid reasoning service that combines:
    1. Local LLM (LLaMA/Mistral) for nuanced reasoning
    2. Rule-based fallback for fast, deterministic decisions
    """
    
    def __init__(self, models_dir: str = "models/llm"):
        self.models_dir = Path(models_dir)
        self.llm = None
        self.model_type = "rule_based"  # Default to rule-based
        self._model_loading_attempted = False
        
        logger.info("Reasoning Service initialized (rule-based mode, lazy loading enabled)")
    
    def _load_llm(self):
        """Lazy load local LLM when needed"""
        if self._model_loading_attempted:
            return
        
        self._model_loading_attempted = True
        
        try:
            self._try_load_llama()
        except Exception as e:
            logger.warning(f"Could not load LLaMA: {e}")
            try:
                self._try_load_mistral()
            except Exception as e2:
                logger.warning(f"Could not load Mistral: {e2}")
                logger.info("Using rule-based reasoning engine (no LLM loaded)")
                self.model_type = "rule_based"
    
    def _try_load_llama(self):
        """Try to load LLaMA model using llama-cpp-python"""
        try:
            from llama_cpp import Llama
            
            # Check for local LLaMA model
            model_path = self.models_dir / "llama-2-7b-chat.Q4_K_M.gguf"
            
            if not model_path.exists():
                # Try alternative paths
                alt_paths = [
                    self.models_dir / "llama-2-7b.Q4_K_M.gguf",
                    self.models_dir / "llama-3-8b-instruct.Q4_K_M.gguf",
                    Path("models") / "llama-2-7b-chat.Q4_K_M.gguf",
                ]
                
                for alt_path in alt_paths:
                    if alt_path.exists():
                        model_path = alt_path
                        break
                else:
                    raise Exception(f"LLaMA model not found in {self.models_dir}")
            
            logger.info(f"Loading LLaMA model: {model_path}")
            
            self.llm = Llama(
                model_path=str(model_path),
                n_ctx=2048,
                n_threads=4,
                n_batch=512,
                verbose=False
            )
            
            self.model_type = "llama"
            logger.info("✅ LLaMA model loaded successfully")
            
        except ImportError:
            raise Exception("llama-cpp-python not installed")
        except Exception as e:
            raise Exception(f"Failed to load LLaMA: {e}")
    
    def _try_load_mistral(self):
        """Try to load Mistral model using llama-cpp-python"""
        try:
            from llama_cpp import Llama
            
            # Check for local Mistral model
            model_path = self.models_dir / "mistral-7b-instruct-v0.2.Q4_K_M.gguf"
            
            if not model_path.exists():
                # Try alternative paths
                alt_paths = [
                    self.models_dir / "mistral-7b-instruct.Q4_K_M.gguf",
                    Path("models") / "mistral-7b-instruct-v0.2.Q4_K_M.gguf",
                ]
                
                for alt_path in alt_paths:
                    if alt_path.exists():
                        model_path = alt_path
                        break
                else:
                    raise Exception(f"Mistral model not found in {self.models_dir}")
            
            logger.info(f"Loading Mistral model: {model_path}")
            
            self.llm = Llama(
                model_path=str(model_path),
                n_ctx=2048,
                n_threads=4,
                n_batch=512,
                verbose=False
            )
            
            self.model_type = "mistral"
            logger.info("✅ Mistral model loaded successfully")
            
        except ImportError:
            raise Exception("llama-cpp-python not installed")
        except Exception as e:
            raise Exception(f"Failed to load Mistral: {e}")
    
    def _rule_based_reasoning(
        self,
        vision_score: float,
        audio_score: float,
        vlm_explanation: str
    ) -> Dict[str, Any]:
        """
        Rule-based reasoning fallback
        Uses weighted scoring and thresholds for deterministic decision
        """
        
        # Normalize scores to 0-1 range
        vision_score = max(0.0, min(1.0, float(vision_score)))
        audio_score = max(0.0, min(1.0, float(audio_score)))
        
        # Weighted combination (vision has higher weight for visual deepfakes)
        weights = {
            "vision": 0.6,
            "audio": 0.4
        }
        
        # Calculate combined score
        combined_score = (vision_score * weights["vision"] + 
                         audio_score * weights["audio"])
        
        # Determine risk level based on combined score
        if combined_score >= 0.7:
            risk_level = "high"
            is_fake = True
        elif combined_score >= 0.4:
            risk_level = "medium"
            is_fake = combined_score > 0.55  # Slightly higher threshold for medium
        else:
            risk_level = "low"
            is_fake = False
        
        # Generate explanation based on scores
        explanation_parts = []
        
        if vision_score > 0.5:
            if vision_score > 0.8:
                explanation_parts.append("Visual analysis indicates strong evidence of manipulation.")
            else:
                explanation_parts.append("Visual analysis shows some suspicious artifacts.")
        
        if audio_score > 0.5:
            if audio_score > 0.8:
                explanation_parts.append("Audio analysis indicates strong evidence of synthetic content.")
            else:
                explanation_parts.append("Audio analysis shows some anomalies.")
        
        if vlm_explanation:
            explanation_parts.append(f"VLM analysis: {vlm_explanation}")
        
        if not explanation_parts:
            if is_fake:
                explanation_parts.append("Combined analysis suggests potential manipulation.")
            else:
                explanation_parts.append("Analysis indicates content appears authentic.")
        
        explanation = " ".join(explanation_parts)
        
        # Confidence calculation
        if risk_level == "high":
            confidence = 0.8 + (combined_score - 0.7) * 0.6
        elif risk_level == "medium":
            confidence = 0.5 + (combined_score - 0.4) * 1.0
        else:
            confidence = 1.0 - combined_score
        
        confidence = max(0.1, min(0.99, confidence))
        
        return {
            "is_fake": is_fake,
            "confidence": round(confidence, 4),
            "risk_level": risk_level,
            "explanation": explanation,
            "combined_score": round(combined_score, 4),
            "method": "rule_based"
        }
    
    def _llm_reasoning(
        self,
        vision_score: float,
        audio_score: float,
        vlm_explanation: str
    ) -> Dict[str, Any]:
        """
        LLM-based reasoning for nuanced decision making
        """
        
        # Lazy load LLM if not already loaded
        if self.llm is None:
            self._load_llm()
        
        if self.llm is None:
            # Fallback to rule-based if LLM loading failed
            logger.warning("LLM not available, falling back to rule-based reasoning")
            return self._rule_based_reasoning(vision_score, audio_score, vlm_explanation)
        
        # Construct prompt for LLM
        prompt = f"""You are a deepfake detection expert. Analyze the following scores and explanation to determine if content is fake.

Vision Deepfake Score (0-1, higher = more likely fake): {vision_score}
Audio Deepfake Score (0-1, higher = more likely fake): {audio_score}
VLM Explanation: {vlm_explanation if vlm_explanation else "No VLM explanation provided."}

Provide your analysis in the following JSON format only:
{{
    "is_fake": true/false,
    "confidence": 0.0-1.0,
    "risk_level": "low/medium/high",
    "explanation": "brief explanation of your reasoning"
}}

Consider:
- Scores above 0.7 strongly suggest fake content
- Scores between 0.4-0.7 are ambiguous
- Scores below 0.4 suggest authentic content
- VLM explanation may provide additional context
- Be confident in high/low risk cases, more cautious in medium risk cases

JSON:"""
        
        try:
            # Generate response from LLM
            response = self.llm(
                prompt,
                max_tokens=512,
                temperature=0.3,
                stop=["\n\n", "```"],
                echo=False
            )
            
            response_text = response["choices"][0]["text"].strip()
            
            # Extract JSON from response
            if "```json" in response_text:
                json_start = response_text.find("```json") + 7
                json_end = response_text.find("```", json_start)
                json_text = response_text[json_start:json_end].strip()
            elif "```" in response_text:
                json_start = response_text.find("```") + 3
                json_end = response_text.find("```", json_start)
                json_text = response_text[json_start:json_end].strip()
            else:
                json_text = response_text
            
            # Parse JSON response
            result = json.loads(json_text)
            
            # Validate and sanitize response
            result["is_fake"] = bool(result.get("is_fake", False))
            result["confidence"] = max(0.1, min(0.99, float(result.get("confidence", 0.5))))
            result["risk_level"] = result.get("risk_level", "medium")
            if result["risk_level"] not in ["low", "medium", "high"]:
                result["risk_level"] = "medium"
            result["explanation"] = str(result.get("explanation", "No explanation provided"))
            result["method"] = f"llm_{self.model_type}"
            
            return result
            
        except Exception as e:
            logger.error(f"LLM reasoning failed: {e}, falling back to rule-based")
            return self._rule_based_reasoning(vision_score, audio_score, vlm_explanation)
    
    async def reason(
        self,
        vision_score: float,
        audio_score: float,
        vlm_explanation: str,
        use_llm: bool = True
    ) -> Dict[str, Any]:
        """
        Main reasoning endpoint that combines vision, audio, and VLM analysis
        
        Args:
            vision_score: Vision deepfake score (0-1, higher = more fake)
            audio_score: Audio deepfake score (0-1, higher = more fake)
            vlm_explanation: VLM explanation text
            use_llm: Whether to use LLM (if available) or force rule-based
        
        Returns:
            Dict with is_fake, confidence, risk_level, explanation
        """
        
        logger.info(f"Reasoning: vision={vision_score}, audio={audio_score}, use_llm={use_llm}")
        
        if use_llm:
            result = self._llm_reasoning(vision_score, audio_score, vlm_explanation)
        else:
            result = self._rule_based_reasoning(vision_score, audio_score, vlm_explanation)
        
        result["timestamp"] = datetime.now().isoformat()
        
        logger.info(f"Reasoning result: is_fake={result['is_fake']}, "
                   f"confidence={result['confidence']}, "
                   f"risk_level={result['risk_level']}")
        
        return result
    
    def get_model_info(self) -> Dict[str, Any]:
        """Get information about the reasoning service"""
        return {
            "model_type": self.model_type,
            "llm_loaded": self.llm is not None,
            "models_dir": str(self.models_dir),
            "fallback_available": True,
            "supported_models": ["llama", "mistral", "rule_based"],
            "capabilities": {
                "llm_reasoning": self.llm is not None,
                "rule_based_reasoning": True,
                "vision_audio_fusion": True,
                "vlm_integration": True
            }
        }

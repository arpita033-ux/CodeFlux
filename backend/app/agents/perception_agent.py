"""
Perception Agent - Handles vision and audio analysis
"""

from typing import Dict, Any, Optional
import logging
import tempfile
import os

from app.services.deepfake_service import DeepfakeService
from app.services.audio_service import AudioService
from app.services.vlm_service import VLMService
from .base_agent import BaseAgent

logger = logging.getLogger(__name__)


class PerceptionAgent(BaseAgent):
    """
    Perception Agent
    - Analyzes visual content using deepfake detection
    - Analyzes audio content using audio deepfake detection
    - Generates VLM explanation
    """
    
    def __init__(
        self,
        deepfake_service: Optional[DeepfakeService] = None,
        audio_service: Optional[AudioService] = None,
        vlm_service: Optional[VLMService] = None
    ):
        super().__init__("perception")
        self.deepfake_service = deepfake_service or DeepfakeService()
        self.audio_service = audio_service or AudioService()
        self.vlm_service = vlm_service or VLMService()
    
    async def execute(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute perception analysis
        
        Input:
        - image_bytes: Optional image bytes
        - video_path: Optional video file path
        - audio_bytes: Optional audio bytes
        - audio_ext: Optional audio file extension
        
        Output:
        - vision_score: Vision deepfake score (0-1)
        - audio_score: Audio deepfake score (0-1)
        - vlm_explanation: VLM explanation text
        - perception_details: Detailed analysis results
        """
        
        image_bytes = input_data.get("image_bytes")
        video_path = input_data.get("video_path")
        audio_bytes = input_data.get("audio_bytes")
        audio_ext = input_data.get("audio_ext", ".wav")
        
        vision_score = 0.0
        audio_score = 0.0
        vlm_explanation = ""
        perception_details = {}
        
        # Vision analysis
        if image_bytes:
            try:
                vision_result = await self.deepfake_service.analyze_image(image_bytes)
                vision_score = vision_result.get("deepfake_score", 0.0)
                perception_details["vision"] = vision_result
                
                # Generate VLM explanation
                try:
                    vlm_result = await self.vlm_service.explain_detection(
                        image_bytes,
                        vision_result
                    )
                    vlm_explanation = vlm_result.get("explanation", {}).get("summary", "")
                    perception_details["vlm"] = vlm_result
                except Exception as e:
                    self.logger.warning(f"VLM explanation failed: {e}")
                    
            except Exception as e:
                self.logger.error(f"Vision analysis failed: {e}")
                perception_details["vision_error"] = str(e)
        
        elif video_path:
            try:
                vision_result = await self.deepfake_service.analyze_video(video_path)
                vision_score = vision_result.get("deepfake_score", 0.0)
                perception_details["vision"] = vision_result
            except Exception as e:
                self.logger.error(f"Video analysis failed: {e}")
                perception_details["vision_error"] = str(e)
        
        # Audio analysis
        if audio_bytes:
            try:
                audio_result = await self.audio_service.analyze_audio_from_bytes(
                    audio_bytes,
                    audio_ext
                )
                audio_score = audio_result.get("audio_fake_score", 0.0)
                perception_details["audio"] = audio_result
            except Exception as e:
                self.logger.error(f"Audio analysis failed: {e}")
                perception_details["audio_error"] = str(e)
        
        output = {
            "vision_score": vision_score,
            "audio_score": audio_score,
            "vlm_explanation": vlm_explanation,
            "perception_details": perception_details
        }
        
        self.log_execution(input_data, output)
        return output

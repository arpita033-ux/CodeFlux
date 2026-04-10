"""
Reasoning Agent - Uses LLM for nuanced reasoning
"""

from typing import Dict, Any, Optional
import logging

from app.services.reasoning_service import ReasoningService
from .base_agent import BaseAgent

logger = logging.getLogger(__name__)


class ReasoningAgent(BaseAgent):
    """
    Reasoning Agent
    - Uses local LLM (LLaMA/Mistral) for nuanced reasoning
    - Falls back to rule-based reasoning if LLM unavailable
    - Generates natural language explanations
    """
    
    def __init__(self, reasoning_service: Optional[ReasoningService] = None):
        super().__init__("reasoning")
        self.reasoning_service = reasoning_service or ReasoningService()
    
    async def execute(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute reasoning on analysis data
        
        Input:
        - vision_score: Vision deepfake score (0-1)
        - audio_score: Audio deepfake score (0-1)
        - vlm_explanation: VLM explanation text
        - combined_score: Combined analysis score (0-1)
        - analysis_summary: Analysis summary text
        - use_llm: Whether to use LLM (default: True)
        
        Output:
        - is_fake: Whether content is fake
        - confidence: Confidence in decision (0-1)
        - risk_level: Risk level (low/medium/high)
        - explanation: Natural language explanation
        - reasoning_method: Method used (llama/mistral/rule_based)
        """
        
        vision_score = input_data.get("vision_score", 0.0)
        audio_score = input_data.get("audio_score", 0.0)
        vlm_explanation = input_data.get("vlm_explanation", "")
        combined_score = input_data.get("combined_score", 0.0)
        analysis_summary = input_data.get("analysis_summary", "")
        use_llm = input_data.get("use_llm", True)
        
        # Build enhanced VLM explanation with analysis summary
        enhanced_explanation = f"{vlm_explanation} {analysis_summary}".strip()
        
        # Call reasoning service
        reasoning_result = await self.reasoning_service.reason(
            vision_score=vision_score,
            audio_score=audio_score,
            vlm_explanation=enhanced_explanation,
            use_llm=use_llm
        )
        
        # Add analysis context to output
        output = {
            "is_fake": reasoning_result.get("is_fake", False),
            "confidence": reasoning_result.get("confidence", 0.5),
            "risk_level": reasoning_result.get("risk_level", "medium"),
            "explanation": reasoning_result.get("explanation", ""),
            "reasoning_method": reasoning_result.get("method", "rule_based"),
            "combined_score": combined_score,
            "analysis_context": {
                "dominant_signal": input_data.get("dominant_signal", "unknown"),
                "anomaly_indicators": input_data.get("anomaly_indicators", [])
            }
        }
        
        self.log_execution(input_data, output)
        return output

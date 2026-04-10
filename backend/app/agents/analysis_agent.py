"""
Analysis Agent - Combines and analyzes scores
"""

from typing import Dict, Any
import logging

from .base_agent import BaseAgent

logger = logging.getLogger(__name__)


class AnalysisAgent(BaseAgent):
    """
    Analysis Agent
    - Combines vision and audio scores
    - Calculates weighted scores
    - Detects anomalies in score patterns
    """
    
    def __init__(self):
        super().__init__("analysis")
        # Weights for score combination
        self.vision_weight = 0.6
        self.audio_weight = 0.4
    
    async def execute(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute analysis on perception data
        
        Input:
        - vision_score: Vision deepfake score (0-1)
        - audio_score: Audio deepfake score (0-1)
        - vlm_explanation: VLM explanation text
        
        Output:
        - combined_score: Weighted combination of scores
        - score_discrepancy: Difference between vision and audio scores
        - dominant_signal: Which signal is stronger (vision/audio/none)
        - analysis_summary: Summary of analysis
        """
        
        vision_score = float(input_data.get("vision_score", 0.0))
        audio_score = float(input_data.get("audio_score", 0.0))
        vlm_explanation = input_data.get("vlm_explanation", "")
        
        # Calculate weighted combined score
        combined_score = (
            vision_score * self.vision_weight +
            audio_score * self.audio_weight
        )
        
        # Calculate score discrepancy
        score_discrepancy = abs(vision_score - audio_score)
        
        # Determine dominant signal
        if vision_score > audio_score + 0.2:
            dominant_signal = "vision"
        elif audio_score > vision_score + 0.2:
            dominant_signal = "audio"
        else:
            dominant_signal = "balanced"
        
        # Analyze anomaly patterns
        anomaly_indicators = []
        
        if vision_score > 0.7:
            anomaly_indicators.append("high_vision_risk")
        if audio_score > 0.7:
            anomaly_indicators.append("high_audio_risk")
        if score_discrepancy > 0.4:
            anomaly_indicators.append("high_score_discrepancy")
        if combined_score > 0.7:
            anomaly_indicators.append("high_combined_risk")
        
        # Generate analysis summary
        summary_parts = []
        
        if combined_score > 0.7:
            summary_parts.append("High overall manipulation risk detected")
        elif combined_score > 0.4:
            summary_parts.append("Moderate manipulation risk detected")
        else:
            summary_parts.append("Low manipulation risk detected")
        
        if dominant_signal == "vision":
            summary_parts.append("with visual anomalies dominating")
        elif dominant_signal == "audio":
            summary_parts.append("with audio anomalies dominating")
        
        if score_discrepancy > 0.4:
            summary_parts.append("Significant discrepancy between modalities")
        
        analysis_summary = ". ".join(summary_parts) + "."
        
        output = {
            "combined_score": round(combined_score, 4),
            "score_discrepancy": round(score_discrepancy, 4),
            "dominant_signal": dominant_signal,
            "anomaly_indicators": anomaly_indicators,
            "analysis_summary": analysis_summary,
            "vision_score": round(vision_score, 4),
            "audio_score": round(audio_score, 4)
        }
        
        self.log_execution(input_data, output)
        return output

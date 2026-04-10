"""
Reasoning routes for combining vision, audio, and VLM analysis
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
import logging

from app.services.reasoning_service import ReasoningService

reasoning_router = APIRouter()
reasoning_service = ReasoningService()

logger = logging.getLogger(__name__)


class ReasoningRequest(BaseModel):
    """Request model for reasoning endpoint"""
    vision_score: float = Field(..., ge=0.0, le=1.0, description="Vision deepfake score (0-1, higher = more fake)")
    audio_score: float = Field(..., ge=0.0, le=1.0, description="Audio deepfake score (0-1, higher = more fake)")
    vlm_explanation: str = Field(default="", description="VLM explanation text")
    use_llm: bool = Field(default=True, description="Use LLM if available, otherwise rule-based")


class ReasoningResponse(BaseModel):
    """Response model for reasoning endpoint"""
    is_fake: bool = Field(..., description="Whether content is determined to be fake")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence in the decision")
    risk_level: str = Field(..., description="Risk level: low/medium/high")
    explanation: str = Field(..., description="Explanation of the reasoning")
    combined_score: Optional[float] = Field(None, description="Combined score (rule-based only)")
    method: str = Field(..., description="Method used: llama/mistral/rule_based")
    timestamp: str = Field(..., description="Timestamp of analysis")


@reasoning_router.post(
    "/analyze/reason",
    response_model=ReasoningResponse,
    summary="Combine vision, audio, and VLM analysis for final reasoning"
)
async def reason(request: ReasoningRequest) -> Dict[str, Any]:
    """
    Combine vision score, audio score, and VLM explanation to determine if content is fake.
    
    This endpoint:
    1. Accepts vision and audio deepfake scores (0-1 range)
    2. Accepts optional VLM explanation
    3. Uses local LLM (LLaMA/Mistral) or rule-based fallback
    4. Returns final decision with confidence and risk level
    
    **Input:**
    - vision_score: 0.0 (real) to 1.0 (fake)
    - audio_score: 0.0 (real) to 1.0 (fake)
    - vlm_explanation: Text explanation from VLM analysis
    - use_llm: True to use LLM if available, False for rule-only
    
    **Output:**
    - is_fake: Boolean indicating if content is fake
    - confidence: 0.0-1.0 confidence score
    - risk_level: "low", "medium", or "high"
    - explanation: Natural language explanation
    - method: Which reasoning method was used
    
    **Example Request:**
    ```json
    {
      "vision_score": 0.75,
      "audio_score": 0.60,
      "vlm_explanation": "Face shows unnatural blending near jawline",
      "use_llm": true
    }
    ```
    
    **Example Response:**
    ```json
    {
      "is_fake": true,
      "confidence": 0.85,
      "risk_level": "high",
      "explanation": "Visual analysis indicates strong evidence of manipulation...",
      "method": "llama",
      "timestamp": "2024-01-15T10:30:00"
    }
    ```
    """
    
    try:
        result = await reasoning_service.reason(
            vision_score=request.vision_score,
            audio_score=request.audio_score,
            vlm_explanation=request.vlm_explanation,
            use_llm=request.use_llm
        )
        
        logger.info(f"Reasoning completed: is_fake={result['is_fake']}, "
                   f"risk_level={result['risk_level']}")
        
        return result
        
    except Exception as e:
        logger.error(f"Reasoning failed: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Reasoning failed: {str(e)}"
        )


@reasoning_router.get(
    "/analyze/reason/info",
    summary="Get reasoning service information"
)
async def get_reasoning_info() -> Dict[str, Any]:
    """
    Get information about the reasoning service and available models.
    
    Returns:
    - Model type (llama/mistral/rule_based)
    - Whether LLM is loaded
    - Supported models
    - Capabilities
    """
    try:
        return reasoning_service.get_model_info()
    except Exception as e:
        logger.error(f"Failed to get reasoning info: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get reasoning service info: {str(e)}"
        )

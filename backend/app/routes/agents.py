"""
AI agent management routes
"""

from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
import logging
import tempfile
import os

from app.agents.orchestrator import AgentOrchestrator

orchestrator = AgentOrchestrator()
logger = logging.getLogger(__name__)

agents_router = APIRouter()


class AgentConfig(BaseModel):
    name: str
    type: str
    model: str
    config: Dict[str, Any] = {}


@agents_router.get("/agents")
async def list_agents() -> Dict[str, Any]:
    """List available AI agents"""
    return {
        "agents": [],
        "total": 0
    }


@agents_router.post("/agents")
async def create_agent(agent_config: AgentConfig) -> Dict[str, Any]:
    """Create a new AI agent"""
    # TODO: Implement agent creation logic
    return {
        "message": f"Agent {agent_config.name} created",
        "agent_id": "temp_id",
        "status": "created"
    }


@agents_router.get("/agents/{agent_id}")
async def get_agent(agent_id: str) -> Dict[str, Any]:
    """Get information about a specific agent"""
    # TODO: Implement agent retrieval logic
    return {
        "agent_id": agent_id,
        "status": "not_found"
    }


@agents_router.put("/agents/{agent_id}")
async def update_agent(agent_id: str, agent_config: AgentConfig) -> Dict[str, Any]:
    """Update an existing AI agent"""
    # TODO: Implement agent update logic
    return {
        "message": f"Agent {agent_id} updated",
        "status": "updated"
    }


@agents_router.delete("/agents/{agent_id}")
async def delete_agent(agent_id: str) -> Dict[str, Any]:
    """Delete an AI agent"""
    # TODO: Implement agent deletion logic
    return {
        "message": f"Agent {agent_id} deleted",
        "status": "deleted"
    }


@agents_router.post("/agents/{agent_id}/execute")
async def execute_agent(agent_id: str, input_data: Dict[str, Any]) -> Dict[str, Any]:
    """Execute an AI agent with input data"""
    # TODO: Implement agent execution logic
    return {
        "agent_id": agent_id,
        "status": "executing",
        "execution_id": "temp_execution_id"
    }


@agents_router.post("/analyze/full", summary="Full analysis with agent pipeline")
async def analyze_full(
    image: Optional[UploadFile] = File(None, description="Image file to analyze"),
    video: Optional[UploadFile] = File(None, description="Video file to analyze"),
    audio: Optional[UploadFile] = File(None, description="Audio file to analyze"),
    vision_score: Optional[float] = Form(None, description="Vision score (if not providing file)"),
    audio_score: Optional[float] = Form(None, description="Audio score (if not providing file)"),
    vlm_explanation: Optional[str] = Form(None, description="VLM explanation (if not providing file)"),
    use_llm: bool = Form(default=True, description="Use LLM in reasoning")
) -> Dict[str, Any]:
    """
    Execute full analysis pipeline using agent system:
    Input → Perception → Analysis → Reasoning → Action
    
    **Two modes:**
    1. File-based analysis: Upload image/video/audio files for automated analysis
    2. Score-based analysis: Provide pre-computed scores for reasoning only
    
    **Pipeline:**
    - Perception: Analyzes vision and audio content
    - Analysis: Combines scores and detects anomalies
    - Reasoning: Uses LLM for nuanced decision making
    - Action: Makes final decision (allow/flag/block/review)
    """
    
    try:
        if image or video or audio:
            # File-based mode
            input_data = {}
            
            if image:
                image_bytes = await image.read()
                input_data["image_bytes"] = image_bytes
                logger.info(f"Processing image: {image.filename}")
            
            if video:
                temp_video = tempfile.NamedTemporaryFile(delete=False, suffix=".mp4")
                temp_video.write(await video.read())
                temp_video.close()
                input_data["video_path"] = temp_video.name
                logger.info(f"Processing video: {video.filename}")
            
            if audio:
                audio_bytes = await audio.read()
                audio_ext = os.path.splitext(audio.filename)[1].lower()
                input_data["audio_bytes"] = audio_bytes
                input_data["audio_ext"] = audio_ext
                logger.info(f"Processing audio: {audio.filename}")
            
            result = await orchestrator.execute_pipeline(input_data, use_llm=use_llm)
            
            if "video_path" in input_data:
                try:
                    os.unlink(input_data["video_path"])
                except:
                    pass
            
        elif vision_score is not None or audio_score is not None:
            # Score-based mode
            logger.info("Score-based mode: skipping perception")
            
            if vision_score is None:
                vision_score = 0.0
            if audio_score is None:
                audio_score = 0.0
            if vlm_explanation is None:
                vlm_explanation = ""
            
            from app.agents.analysis_agent import AnalysisAgent
            from app.agents.reasoning_agent import ReasoningAgent
            from app.agents.action_agent import ActionAgent
            
            analysis_agent = AnalysisAgent()
            reasoning_agent = ReasoningAgent()
            action_agent = ActionAgent()
            
            pipeline_result = {}
            
            perception_output = {
                "vision_score": vision_score,
                "audio_score": audio_score,
                "vlm_explanation": vlm_explanation
            }
            
            analysis_output = await analysis_agent.execute(perception_output)
            pipeline_result["analysis"] = analysis_output
            
            reasoning_input = {**perception_output, **analysis_output, "use_llm": use_llm}
            reasoning_output = await reasoning_agent.execute(reasoning_input)
            pipeline_result["reasoning"] = reasoning_output
            
            action_output = await action_agent.execute(reasoning_output)
            pipeline_result["action"] = action_output
            
            result = {
                "final_decision": action_output["decision"],
                "pipeline_result": pipeline_result,
                "execution_time": 0.0,
                "timestamp": None,
                "status": "completed",
                "mode": "score_based"
            }
            
        else:
            raise HTTPException(
                status_code=400,
                detail="Either provide a file (image/video/audio) or scores (vision_score/audio_score)"
            )
        
        logger.info(f"Full analysis completed: decision={result['final_decision']}")
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Full analysis failed: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Full analysis failed: {str(e)}"
        )


@agents_router.get("/analyze/full/info", summary="Get agent pipeline information")
async def get_pipeline_info() -> Dict[str, Any]:
    """Get information about the agent pipeline and its capabilities."""
    try:
        return orchestrator.get_pipeline_info()
    except Exception as e:
        logger.error(f"Failed to get pipeline info: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get pipeline info: {str(e)}"
        )

"""
Agent Orchestrator - Manages the agent pipeline
"""

from typing import Dict, Any, Optional
import logging
import asyncio
from datetime import datetime

from .perception_agent import PerceptionAgent
from .analysis_agent import AnalysisAgent
from .reasoning_agent import ReasoningAgent
from .action_agent import ActionAgent

logger = logging.getLogger(__name__)


class AgentOrchestrator:
    """
    Orchestrates the agent pipeline:
    Input → Perception → Analysis → Reasoning → Action
    """
    
    def __init__(
        self,
        perception_agent: Optional[PerceptionAgent] = None,
        analysis_agent: Optional[AnalysisAgent] = None,
        reasoning_agent: Optional[ReasoningAgent] = None,
        action_agent: Optional[ActionAgent] = None
    ):
        self.perception_agent = perception_agent or PerceptionAgent()
        self.analysis_agent = analysis_agent or AnalysisAgent()
        self.reasoning_agent = reasoning_agent or ReasoningAgent()
        self.action_agent = action_agent or ActionAgent()
        
        logger.info("Agent Orchestrator initialized")
    
    async def execute_pipeline(
        self,
        input_data: Dict[str, Any],
        use_llm: bool = True
    ) -> Dict[str, Any]:
        """
        Execute the full agent pipeline
        
        Input:
        - image_bytes: Optional image bytes
        - video_path: Optional video file path
        - audio_bytes: Optional audio bytes
        - audio_ext: Optional audio file extension
        - use_llm: Whether to use LLM in reasoning (default: True)
        
        Output:
        - pipeline_result: Complete pipeline result with all agent outputs
        - final_decision: Final action decision
        - execution_time: Total execution time
        """
        
        start_time = datetime.now()
        pipeline_result = {}
        
        try:
            # Step 1: Perception
            logger.info("Step 1: Perception Agent")
            perception_output = await self.perception_agent.execute(input_data)
            pipeline_result["perception"] = perception_output
            
            # Step 2: Analysis
            logger.info("Step 2: Analysis Agent")
            analysis_input = {
                "vision_score": perception_output["vision_score"],
                "audio_score": perception_output["audio_score"],
                "vlm_explanation": perception_output["vlm_explanation"]
            }
            analysis_output = await self.analysis_agent.execute(analysis_input)
            pipeline_result["analysis"] = analysis_output
            
            # Step 3: Reasoning
            logger.info("Step 3: Reasoning Agent")
            reasoning_input = {
                **analysis_input,
                **analysis_output,
                "use_llm": use_llm
            }
            reasoning_output = await self.reasoning_agent.execute(reasoning_input)
            pipeline_result["reasoning"] = reasoning_output
            
            # Step 4: Action
            logger.info("Step 4: Action Agent")
            action_input = reasoning_output
            action_output = await self.action_agent.execute(action_input)
            pipeline_result["action"] = action_output
            
            # Calculate execution time
            end_time = datetime.now()
            execution_time = (end_time - start_time).total_seconds()
            
            result = {
                "final_decision": action_output["decision"],
                "pipeline_result": pipeline_result,
                "execution_time": round(execution_time, 4),
                "timestamp": end_time.isoformat(),
                "status": "completed"
            }
            
            logger.info(f"Pipeline completed in {execution_time:.4f}s")
            return result
            
        except Exception as e:
            logger.error(f"Pipeline execution failed: {e}")
            end_time = datetime.now()
            execution_time = (end_time - start_time).total_seconds()
            
            return {
                "final_decision": "error",
                "pipeline_result": pipeline_result,
                "execution_time": round(execution_time, 4),
                "timestamp": end_time.isoformat(),
                "status": "failed",
                "error": str(e)
            }
    
    def get_pipeline_info(self) -> Dict[str, Any]:
        """Get information about the pipeline and agents"""
        return {
            "pipeline": "Input → Perception → Analysis → Reasoning → Action",
            "agents": {
                "perception": {
                    "name": "Perception Agent",
                    "description": "Analyzes vision and audio content",
                    "capabilities": ["vision_analysis", "audio_analysis", "vlm_explanation"]
                },
                "analysis": {
                    "name": "Analysis Agent",
                    "description": "Combines and analyzes scores",
                    "capabilities": ["score_combination", "anomaly_detection", "pattern_analysis"]
                },
                "reasoning": {
                    "name": "Reasoning Agent",
                    "description": "Uses LLM for nuanced reasoning",
                    "capabilities": ["llm_reasoning", "rule_based_fallback", "explanation_generation"]
                },
                "action": {
                    "name": "Action Agent",
                    "description": "Makes final decision",
                    "capabilities": ["decision_making", "recommendation_generation", "review_flagging"]
                }
            },
            "supported_decisions": ["allow", "flag", "block", "review"],
            "risk_levels": ["low", "medium", "high"]
        }

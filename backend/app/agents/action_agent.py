"""
Action Agent - Makes final decision based on reasoning
"""

from typing import Dict, Any
import logging
from datetime import datetime
from enum import Enum

from .base_agent import BaseAgent

logger = logging.getLogger(__name__)


class ActionDecision(Enum):
    """Possible action decisions"""
    ALLOW = "allow"
    FLAG = "flag"
    BLOCK = "block"
    REVIEW = "review"


class ActionAgent(BaseAgent):
    """
    Action Agent
    - Makes final decision based on reasoning output
    - Determines action (allow/flag/block/review)
    - Provides actionable recommendations
    """
    
    def __init__(self):
        super().__init__("action")
        # Thresholds for decision making
        self.block_threshold = 0.8  # Confidence threshold for blocking
        self.flag_threshold = 0.5   # Confidence threshold for flagging
        self.review_threshold = 0.3 # Confidence threshold for review
    
    async def execute(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute action decision based on reasoning
        
        Input:
        - is_fake: Whether content is fake
        - confidence: Confidence in decision (0-1)
        - risk_level: Risk level (low/medium/high)
        - explanation: Natural language explanation
        - reasoning_method: Method used
        
        Output:
        - decision: Final action decision (allow/flag/block/review)
        - confidence: Confidence in decision
        - recommendation: Actionable recommendation
        - requires_human_review: Whether human review is needed
        - action_details: Details about the decision
        """
        
        is_fake = input_data.get("is_fake", False)
        confidence = float(input_data.get("confidence", 0.5))
        risk_level = input_data.get("risk_level", "medium")
        explanation = input_data.get("explanation", "")
        reasoning_method = input_data.get("reasoning_method", "rule_based")
        
        # Determine decision based on risk level and confidence
        decision = ActionDecision.ALLOW
        requires_human_review = False
        
        if risk_level == "high" and confidence >= self.block_threshold:
            decision = ActionDecision.BLOCK
        elif risk_level == "high":
            decision = ActionDecision.FLAG
            requires_human_review = True
        elif risk_level == "medium" and confidence >= self.flag_threshold:
            decision = ActionDecision.FLAG
            requires_human_review = True
        elif risk_level == "medium":
            decision = ActionDecision.REVIEW
            requires_human_review = True
        elif risk_level == "low" and confidence < self.review_threshold:
            decision = ActionDecision.REVIEW
            requires_human_review = True
        else:
            decision = ActionDecision.ALLOW
        
        # Generate recommendation
        if decision == ActionDecision.BLOCK:
            recommendation = (
                "Content should be blocked due to high confidence detection of manipulation. "
                "The analysis indicates strong evidence of synthetic or altered content."
            )
        elif decision == ActionDecision.FLAG:
            recommendation = (
                "Content should be flagged for review. Analysis suggests potential manipulation "
                "but requires human verification before taking action."
            )
        elif decision == ActionDecision.REVIEW:
            recommendation = (
                "Content should be reviewed by a human moderator. The automated analysis "
                "is inconclusive and human judgment is recommended."
            )
        else:
            recommendation = (
                "Content appears authentic and can be allowed. Analysis indicates low risk "
                "of manipulation."
            )
        
        output = {
            "decision": decision.value,
            "confidence": round(confidence, 4),
            "risk_level": risk_level,
            "recommendation": recommendation,
            "requires_human_review": requires_human_review,
            "action_details": {
                "is_fake": is_fake,
                "reasoning_method": reasoning_method,
                "explanation": explanation,
                "decision_timestamp": datetime.now().isoformat()
            }
        }
        
        self.log_execution(input_data, output)
        return output

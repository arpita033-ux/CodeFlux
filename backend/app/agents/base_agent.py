"""
Base Agent Class for Agent System
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)


class BaseAgent(ABC):
    """Abstract base class for all agents in the system"""
    
    def __init__(self, name: str):
        self.name = name
        self.logger = logging.getLogger(f"agent.{name}")
    
    @abstractmethod
    async def execute(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute the agent's logic
        
        Args:
            input_data: Input data for the agent
            
        Returns:
            Dict with agent's output
        """
        pass
    
    def log_execution(self, input_data: Dict[str, Any], output_data: Dict[str, Any]):
        """Log agent execution for debugging"""
        self.logger.info(f"{self.name} executed")
        self.logger.debug(f"Input: {input_data}")
        self.logger.debug(f"Output: {output_data}")

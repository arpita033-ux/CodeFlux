"""
AI agent management and execution service
"""

import asyncio
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime
import uuid

from app.services.model_service import ModelService
from app.services.database_service import DatabaseService

logger = logging.getLogger(__name__)


class AgentService:
    """Service for managing and executing AI agents"""
    
    def __init__(self, model_service: ModelService, db_service: DatabaseService):
        self.model_service = model_service
        self.db_service = db_service
        self.active_agents: Dict[str, Dict[str, Any]] = {}
        self.running_executions: Dict[str, Dict[str, Any]] = {}
    
    async def create_agent(self, name: str, agent_type: str, model_type: str, model_name: str, config: Dict[str, Any] = None) -> str:
        """Create a new AI agent"""
        try:
            # Generate agent ID
            agent_id = str(uuid.uuid4())
            
            # Get model info
            model_info = self.model_service.get_model_info(model_type, model_name)
            if not model_info:
                raise ValueError(f"Model {model_name} not found in {model_type}")
            
            # Save to database
            await self.db_service.execute_update(
                "INSERT INTO agents (id, name, type, model_id, config, status) VALUES (?, ?, ?, ?, ?, ?)",
                (agent_id, name, agent_type, f"{model_type}_{model_name}", str(config or {}), "inactive")
            )
            
            # Create agent object
            agent = {
                "id": agent_id,
                "name": name,
                "type": agent_type,
                "model_type": model_type,
                "model_name": model_name,
                "config": config or {},
                "status": "inactive",
                "created_at": datetime.now()
            }
            
            self.active_agents[agent_id] = agent
            logger.info(f"Agent {name} created with ID {agent_id}")
            
            return agent_id
            
        except Exception as e:
            logger.error(f"Failed to create agent {name}: {e}")
            raise
    
    async def get_agent(self, agent_id: str) -> Optional[Dict[str, Any]]:
        """Get agent information"""
        # Check active agents first
        if agent_id in self.active_agents:
            return self.active_agents[agent_id]
        
        # Query database
        agents = await self.db_service.execute_query(
            "SELECT * FROM agents WHERE id = ?", (agent_id,)
        )
        
        if agents:
            agent = agents[0]
            self.active_agents[agent_id] = agent
            return agent
        
        return None
    
    async def list_agents(self) -> List[Dict[str, Any]]:
        """List all agents"""
        try:
            agents = await self.db_service.execute_query("SELECT * FROM agents")
            return agents
        except Exception as e:
            logger.error(f"Failed to list agents: {e}")
            return []
    
    async def update_agent(self, agent_id: str, updates: Dict[str, Any]) -> bool:
        """Update agent configuration"""
        try:
            agent = await self.get_agent(agent_id)
            if not agent:
                return False
            
            # Update in memory
            self.active_agents[agent_id].update(updates)
            
            # Update database
            set_clauses = []
            params = []
            
            for key, value in updates.items():
                if key in ["name", "type", "config", "status"]:
                    set_clauses.append(f"{key} = ?")
                    params.append(value)
            
            if set_clauses:
                params.append(agent_id)
                query = f"UPDATE agents SET {', '.join(set_clauses)} WHERE id = ?"
                await self.db_service.execute_update(query, tuple(params))
            
            logger.info(f"Agent {agent_id} updated")
            return True
            
        except Exception as e:
            logger.error(f"Failed to update agent {agent_id}: {e}")
            return False
    
    async def delete_agent(self, agent_id: str) -> bool:
        """Delete an agent"""
        try:
            # Remove from active agents
            if agent_id in self.active_agents:
                del self.active_agents[agent_id]
            
            # Delete from database
            await self.db_service.execute_update("DELETE FROM agents WHERE id = ?", (agent_id,))
            
            logger.info(f"Agent {agent_id} deleted")
            return True
            
        except Exception as e:
            logger.error(f"Failed to delete agent {agent_id}: {e}")
            return False
    
    async def execute_agent(self, agent_id: str, input_data: Dict[str, Any]) -> str:
        """Execute an agent with input data"""
        try:
            agent = await self.get_agent(agent_id)
            if not agent:
                raise ValueError(f"Agent {agent_id} not found")
            
            # Create execution record
            execution_id = str(uuid.uuid4())
            await self.db_service.execute_update(
                "INSERT INTO executions (id, agent_id, input_data, status) VALUES (?, ?, ?, ?)",
                (execution_id, agent_id, str(input_data), "running")
            )
            
            # Start execution in background
            execution_task = asyncio.create_task(
                self._run_agent_execution(agent_id, execution_id, input_data)
            )
            
            self.running_executions[execution_id] = {
                "agent_id": agent_id,
                "task": execution_task,
                "status": "running",
                "started_at": datetime.now()
            }
            
            logger.info(f"Agent {agent_id} execution started with ID {execution_id}")
            return execution_id
            
        except Exception as e:
            logger.error(f"Failed to execute agent {agent_id}: {e}")
            raise
    
    async def _run_agent_execution(self, agent_id: str, execution_id: str, input_data: Dict[str, Any]):
        """Run the actual agent execution"""
        try:
            agent = await self.get_agent(agent_id)
            
            # Load model if not already loaded
            await self.model_service.load_model(agent["model_type"], agent["model_name"])
            
            # Run inference
            result = await self.model_service.run_inference(
                agent["model_type"], 
                agent["model_name"], 
                input_data
            )
            
            # Update execution record
            await self.db_service.execute_update(
                "UPDATE executions SET output_data = ?, status = ?, completed_at = ? WHERE id = ?",
                (str(result), "completed", datetime.now(), execution_id)
            )
            
            # Update running executions
            if execution_id in self.running_executions:
                self.running_executions[execution_id]["status"] = "completed"
            
            logger.info(f"Agent execution {execution_id} completed")
            
        except Exception as e:
            logger.error(f"Agent execution {execution_id} failed: {e}")
            
            # Update execution record with error
            await self.db_service.execute_update(
                "UPDATE executions SET output_data = ?, status = ?, completed_at = ? WHERE id = ?",
                (str({"error": str(e)}), "failed", datetime.now(), execution_id)
            )
            
            if execution_id in self.running_executions:
                self.running_executions[execution_id]["status"] = "failed"
    
    async def get_execution_status(self, execution_id: str) -> Optional[Dict[str, Any]]:
        """Get execution status"""
        try:
            executions = await self.db_service.execute_query(
                "SELECT * FROM executions WHERE id = ?", (execution_id,)
            )
            
            if executions:
                return executions[0]
            
            return None
            
        except Exception as e:
            logger.error(f"Failed to get execution status {execution_id}: {e}")
            return None

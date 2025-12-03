from abc import ABC, abstractmethod
from typing import Dict, Any, List
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class BaseAgent(ABC):
    """Base class for all agents in the system"""
    
    def __init__(self, name: str, role: str):
        self.name = name
        self.role = role
        self.memory = []
        
    @abstractmethod
    async def execute(self, task: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Execute the agent's primary task"""
        pass
    
    def add_to_memory(self, content: str):
        """Store important information in agent's memory"""
        self.memory.append(content)
        logger.info(f"{self.name} added to memory: {content[:50]}...")
    
    def get_memory(self) -> List[str]:
        """Retrieve agent's memory"""
        return self.memory
    
    def clear_memory(self):
        """Clear agent's memory"""
        self.memory = []
        
    def __str__(self):
        return f"Agent(name={self.name}, role={self.role})"
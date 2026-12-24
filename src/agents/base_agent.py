import logging
from abc import ABC, abstractmethod
from typing import Any, Dict


class BaseAgent(ABC):
    """An agent does one step of the research: it reads the shared run and returns what it adds to it."""

    name = ""
    role = ""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = logging.getLogger(self.name)

    @abstractmethod
    async def execute(self, run: Dict[str, Any]) -> Dict[str, Any]:
        """Does the work. The returned entries are added to the run."""

    @abstractmethod
    def summary(self, run: Dict[str, Any]) -> str:
        """One line about what this agent did in the run."""

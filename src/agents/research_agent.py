from .base_agent import BaseAgent
from typing import Dict, Any, List
import asyncio
from duckduckgo_search import DDGS
import logging

logger = logging.getLogger(__name__)

class ResearchAgent(BaseAgent):
    """Agent responsible for searching and gathering information from the web"""
    
    def __init__(self, name: str = "ResearchAgent"):
        super().__init__(name=name, role="Web Researcher and Information Gatherer")
        self.ddgs = DDGS()
        self.max_results = 5
        
    async def execute(self, task: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Search for information based on the task
        
        Args:
            task: Search query or research topic
            context: Additional context (optional)
            
        Returns:
            Dictionary containing search results
        """
        logger.info(f"{self.name} executing task: {task}")
        
        try:
            # Perform web search
            results = await self._search_web(task)
            
            # Store in memory
            self.add_to_memory(f"Researched: {task}")
            
            return {
                "status": "success",
                "agent": self.name,
                "task": task,
                "results": results,
                "summary": f"Found {len(results)} sources on '{task}'"
            }
            
        except Exception as e:
            logger.error(f"{self.name} error: {str(e)}")
            return {
                "status": "error",
                "agent": self.name,
                "task": task,
                "error": str(e),
                "results": []
            }
    
    async def _search_web(self, query: str) -> List[Dict[str, str]]:
        """Perform web search using DuckDuckGo"""
        try:
            # Use DuckDuckGo search (free, no API key needed)
            results = []
            search_results = self.ddgs.text(query, max_results=self.max_results)
            
            for i, result in enumerate(search_results):
                results.append({
                    "title": result.get("title", "No Title"),
                    "url": result.get("href", ""),
                    "snippet": result.get("body", ""),
                    "rank": i + 1
                })
                
            logger.info(f"{self.name} found {len(results)} results for '{query}'")
            return results
            
        except Exception as e:
            logger.error(f"Search error: {str(e)}")
            # Fallback: Return empty results instead of crashing
            return []
    
    async def search_multiple_topics(self, topics: List[str]) -> Dict[str, List[Dict[str, str]]]:
        """Search multiple topics concurrently"""
        tasks = [self._search_web(topic) for topic in topics]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        all_results = {}
        for topic, result in zip(topics, results):
            if isinstance(result, Exception):
                logger.error(f"Error searching '{topic}': {str(result)}")
                all_results[topic] = []
            else:
                all_results[topic] = result
                
        return all_results
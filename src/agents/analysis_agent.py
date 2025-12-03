from .base_agent import BaseAgent
from typing import Dict, Any, List
import logging
from langchain.llms import OpenAI
from langchain.chat_models import ChatOpenAI
from langchain.schema import HumanMessage, SystemMessage
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

logger = logging.getLogger(__name__)

class AnalysisAgent(BaseAgent):
    """Agent responsible for analyzing and synthesizing information"""
    
    def __init__(self, name: str = "AnalysisAgent"):
        super().__init__(name=name, role="Data Analyzer and Information Synthesizer")
        
        # Initialize LLM (using free options)
        self.llm = self._initialize_llm()
        
    def _initialize_llm(self):
        """Initialize language model - using free options"""
        api_key = os.getenv("OPENAI_API_KEY")
        
        if api_key and api_key != "your_key_here_optional":
            # Use OpenAI if API key is provided
            logger.info("Using OpenAI GPT model")
            return ChatOpenAI(
                model="gpt-3.5-turbo",
                temperature=0.7,
                openai_api_key=api_key
            )
        else:
            # Use free local model or fallback
            logger.info("OpenAI API key not found. Using simple analysis method.")
            return None
    
    async def execute(self, task: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Analyze research data and extract key insights
        
        Args:
            task: Analysis task description
            context: Should contain 'research_data' from ResearchAgent
            
        Returns:
            Dictionary containing analysis results
        """
        logger.info(f"{self.name} executing analysis task: {task}")
        
        if context is None:
            context = {}
            
        research_data = context.get("research_data", [])
        
        if not research_data:
            return {
                "status": "error",
                "agent": self.name,
                "task": task,
                "error": "No research data provided for analysis",
                "insights": []
            }
        
        try:
            # Analyze the research data
            insights = await self._analyze_data(research_data, task)
            
            # Store in memory
            self.add_to_memory(f"Analyzed: {task} with {len(research_data)} sources")
            
            return {
                "status": "success",
                "agent": self.name,
                "task": task,
                "insights": insights,
                "summary": f"Generated {len(insights)} key insights"
            }
            
        except Exception as e:
            logger.error(f"{self.name} analysis error: {str(e)}")
            return {
                "status": "error",
                "agent": self.name,
                "task": task,
                "error": str(e),
                "insights": []
            }
    
    async def _analyze_data(self, research_data: List[Dict], task: str) -> List[str]:
        """Analyze research data and extract insights"""
        
        if self.llm:
            # Use LLM for analysis if available
            return await self._analyze_with_llm(research_data, task)
        else:
            # Simple rule-based analysis as fallback
            return await self._simple_analysis(research_data, task)
    
    async def _analyze_with_llm(self, research_data: List[Dict], task: str) -> List[str]:
        """Analyze using language model"""
        try:
            # Prepare research content
            research_content = ""
            for i, item in enumerate(research_data[:3]):  # Limit to top 3 sources
                research_content += f"Source {i+1}:\n"
                research_content += f"Title: {item.get('title', 'N/A')}\n"
                research_content += f"Content: {item.get('snippet', 'N/A')[:500]}\n\n"
            
            # Create analysis prompt
            prompt = f"""
            Task: {task}
            
            Research Sources:
            {research_content}
            
            Based on the research sources above, provide 3-5 key insights or findings.
            Format each insight as a clear, concise bullet point.
            Focus on factual information and important patterns.
            """
            
            messages = [
                SystemMessage(content="You are a research analyst. Analyze information and extract key insights."),
                HumanMessage(content=prompt)
            ]
            
            response = await self.llm.agenerate([messages])
            insights_text = response.generations[0][0].text
            
            # Parse insights from response
            insights = []
            for line in insights_text.split('\n'):
                line = line.strip()
                if line and (line.startswith('-') or line.startswith('•') or line[0].isdigit()):
                    # Clean the bullet point
                    insight = line.lstrip('-• ').lstrip('1234567890). ')
                    if insight:
                        insights.append(insight)
            
            return insights[:5]  # Return max 5 insights
            
        except Exception as e:
            logger.warning(f"LLM analysis failed: {str(e)}. Falling back to simple analysis.")
            return await self._simple_analysis(research_data, task)
    
    async def _simple_analysis(self, research_data: List[Dict], task: str) -> List[str]:
        """Simple rule-based analysis when LLM is not available"""
        insights = []
        
        # Extract common themes from titles
        titles = [item.get('title', '').lower() for item in research_data[:5]]
        
        # Simple keyword extraction
        keywords = {}
        for title in titles:
            words = title.split()
            for word in words:
                if len(word) > 4:  # Skip short words
                    keywords[word] = keywords.get(word, 0) + 1
        
        # Get top keywords
        sorted_keywords = sorted(keywords.items(), key=lambda x: x[1], reverse=True)[:5]
        
        for word, count in sorted_keywords:
            if count > 1:
                insights.append(f"Keyword '{word}' appears in {count} different sources")
        
        # Add source count insight
        insights.append(f"Found {len(research_data)} relevant sources on this topic")
        
        # Add task-specific insight
        insights.append(f"Research focused on: {task}")
        
        return insights
    
    async def compare_sources(self, sources: List[Dict]) -> List[str]:
        """Compare multiple sources and identify agreements/disagreements"""
        comparisons = []
        
        if len(sources) >= 2:
            comparisons.append(f"Comparing {len(sources)} different sources")
            
            # Check for overlapping information
            all_text = " ".join([s.get('snippet', '') for s in sources[:3]])
            unique_words = set(all_text.lower().split())
            
            comparisons.append(f"Total unique concepts: {len(unique_words)}")
        
        return comparisons
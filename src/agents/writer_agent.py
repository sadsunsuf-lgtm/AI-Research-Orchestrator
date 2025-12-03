from .base_agent import BaseAgent
from typing import Dict, Any, List
import logging
from datetime import datetime
import os

logger = logging.getLogger(__name__)

class WriterAgent(BaseAgent):
    """Agent responsible for creating reports and documents"""
    
    def __init__(self, name: str = "WriterAgent"):
        super().__init__(name=name, role="Document Writer and Report Generator")
        self.output_dir = "outputs"
        
        # Ensure output directory exists
        os.makedirs(self.output_dir, exist_ok=True)
    
    async def execute(self, task: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Create a report or document based on analysis
        
        Args:
            task: Type of document to create (e.g., "research_report", "summary")
            context: Should contain 'research_data' and 'analysis_results'
            
        Returns:
            Dictionary containing the generated document
        """
        logger.info(f"{self.name} creating document: {task}")
        
        if context is None:
            context = {}
            
        research_data = context.get("research_data", [])
        analysis_results = context.get("analysis_results", [])
        
        if not research_data and not analysis_results:
            return {
                "status": "error",
                "agent": self.name,
                "task": task,
                "error": "No data provided for document creation",
                "document_path": None
            }
        
        try:
            # Generate document based on task type
            if task == "research_report":
                document_path = await self._create_research_report(
                    research_data, 
                    analysis_results,
                    context.get("topic", "Unknown Topic")
                )
            elif task == "executive_summary":
                document_path = await self._create_executive_summary(
                    analysis_results,
                    context.get("topic", "Unknown Topic")
                )
            else:
                document_path = await self._create_general_report(
                    research_data,
                    analysis_results,
                    task
                )
            
            # Store in memory
            self.add_to_memory(f"Created {task} document: {os.path.basename(document_path)}")
            
            return {
                "status": "success",
                "agent": self.name,
                "task": task,
                "document_path": document_path,
                "summary": f"Document saved to {document_path}"
            }
            
        except Exception as e:
            logger.error(f"{self.name} writing error: {str(e)}")
            return {
                "status": "error",
                "agent": self.name,
                "task": task,
                "error": str(e),
                "document_path": None
            }
    
    async def _create_research_report(self, research_data: List[Dict], 
                                    analysis_results: List[str], 
                                    topic: str) -> str:
        """Create a comprehensive research report"""
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"research_report_{topic.replace(' ', '_')}_{timestamp}.md"
        filepath = os.path.join(self.output_dir, filename)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(f"# Research Report: {topic}\n\n")
            f.write(f"*Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*\n\n")
            
            f.write("## Executive Summary\n\n")
            for insight in analysis_results[:3]:
                f.write(f"- {insight}\n")
            f.write("\n")
            
            f.write("## Research Methodology\n\n")
            f.write(f"- Sources analyzed: {len(research_data)}\n")
            f.write("- Data collected from web search\n")
            f.write("- Analysis performed by AI agents\n\n")
            
            f.write("## Key Findings\n\n")
            for i, insight in enumerate(analysis_results, 1):
                f.write(f"{i}. {insight}\n")
            f.write("\n")
            
            f.write("## Source Details\n\n")
            for i, source in enumerate(research_data[:10], 1):  # Limit to top 10 sources
                f.write(f"### Source {i}: {source.get('title', 'No Title')}\n")
                f.write(f"- **URL**: {source.get('url', 'N/A')}\n")
                f.write(f"- **Summary**: {source.get('snippet', 'No summary available')[:200]}...\n\n")
            
            f.write("## Conclusion\n\n")
            f.write(f"This research on '{topic}' revealed {len(analysis_results)} key insights. ")
            f.write("The findings are based on analysis of multiple sources and should be ")
            f.write("considered as part of a broader research context.\n")
        
        logger.info(f"Research report saved to: {filepath}")
        return filepath
    
    async def _create_executive_summary(self, analysis_results: List[str], 
                                      topic: str) -> str:
        """Create a brief executive summary"""
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"executive_summary_{topic.replace(' ', '_')}_{timestamp}.md"
        filepath = os.path.join(self.output_dir, filename)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(f"# Executive Summary: {topic}\n\n")
            f.write(f"*Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*\n\n")
            
            f.write("## Overview\n\n")
            f.write(f"This document summarizes key findings from research on '{topic}'.\n\n")
            
            f.write("## Key Insights\n\n")
            for i, insight in enumerate(analysis_results, 1):
                f.write(f"{i}. {insight}\n")
            f.write("\n")
            
            f.write("## Recommendations\n\n")
            f.write("1. Consider these insights when making decisions related to this topic\n")
            f.write("2. Further research may be needed for comprehensive understanding\n")
            f.write("3. Verify critical findings with additional sources\n")
        
        logger.info(f"Executive summary saved to: {filepath}")
        return filepath
    
    async def _create_general_report(self, research_data: List[Dict], 
                                   analysis_results: List[str], 
                                   title: str) -> str:
        """Create a general purpose report"""
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"report_{title.replace(' ', '_')[:20]}_{timestamp}.md"
        filepath = os.path.join(self.output_dir, filename)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(f"# {title}\n\n")
            f.write(f"*Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*\n\n")
            
            f.write("## Analysis Results\n\n")
            for insight in analysis_results:
                f.write(f"- {insight}\n")
            f.write("\n")
            
            if research_data:
                f.write("## Sources Referenced\n\n")
                for i, source in enumerate(research_data[:5], 1):
                    f.write(f"{i}. **{source.get('title', 'No Title')}**\n")
                    f.write(f"   URL: {source.get('url', 'N/A')}\n\n")
        
        logger.info(f"General report saved to: {filepath}")
        return filepath
    
    async def create_multiple_formats(self, content: str, base_name: str) -> Dict[str, str]:
        """Create documents in multiple formats (future enhancement)"""
        # This can be extended to create PDF, HTML, DOCX formats
        return {
            "markdown": f"{base_name}.md",
            "note": "Other formats (PDF, HTML) would require additional libraries"
        }
import asyncio
from typing import Dict, Any, List
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

class Orchestrator:
    """Orchestrates the multi-agent research workflow"""
    
    def __init__(self, agents: Dict[str, Any]):
        """
        Initialize orchestrator with agents
        
        Args:
            agents: Dictionary of agent instances
        """
        self.agents = agents
        self.workflow_history = []
        
    async def run_research_workflow(self, topic: str, 
                                   subtopics: List[str] = None) -> Dict[str, Any]:
        """
        Run complete research workflow for a topic
        
        Args:
            topic: Main research topic
            subtopics: Optional list of subtopics to explore
            
        Returns:
            Complete workflow results
        """
        logger.info(f"Starting research workflow for topic: {topic}")
        
        workflow_id = f"workflow_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        workflow_results = {
            "workflow_id": workflow_id,
            "topic": topic,
            "start_time": datetime.now().isoformat(),
            "agents_used": list(self.agents.keys()),
            "results": {}
        }
        
        try:
            # Step 1: Research Phase
            research_results = await self._research_phase(topic, subtopics)
            workflow_results["results"]["research"] = research_results
            
            # Step 2: Analysis Phase
            analysis_results = await self._analysis_phase(
                topic, 
                research_results
            )
            workflow_results["results"]["analysis"] = analysis_results
            
            # Step 3: Writing Phase
            writing_results = await self._writing_phase(
                topic,
                research_results,
                analysis_results
            )
            workflow_results["results"]["writing"] = writing_results
            
            # Record workflow completion
            workflow_results["end_time"] = datetime.now().isoformat()
            workflow_results["status"] = "completed"
            
            self.workflow_history.append(workflow_results)
            logger.info(f"Workflow {workflow_id} completed successfully")
            
            return workflow_results
            
        except Exception as e:
            error_msg = f"Workflow failed: {str(e)}"
            logger.error(error_msg)
            workflow_results["end_time"] = datetime.now().isoformat()
            workflow_results["status"] = "failed"
            workflow_results["error"] = error_msg
            
            self.workflow_history.append(workflow_results)
            return workflow_results
    
    async def _research_phase(self, topic: str, subtopics: List[str] = None) -> Dict[str, Any]:
        """Execute research phase using ResearchAgent"""
        logger.info(f"Starting research phase for: {topic}")
        
        research_agent = self.agents.get("research")
        if not research_agent:
            raise ValueError("ResearchAgent not found in agents")
        
        # Prepare search queries
        search_queries = [topic]
        if subtopics:
            search_queries.extend(subtopics)
        
        # Execute research
        research_tasks = []
        for query in search_queries:
            task_result = await research_agent.execute(
                task=f"Search for information about: {query}",
                context={"query_type": "primary" if query == topic else "subtopic"}
            )
            research_tasks.append(task_result)
        
        # Consolidate results
        all_results = []
        for task_result in research_tasks:
            if task_result["status"] == "success":
                all_results.extend(task_result["results"])
        
        return {
            "phase": "research",
            "queries": search_queries,
            "total_sources": len(all_results),
            "results": all_results,
            "agent_outputs": research_tasks
        }
    
    async def _analysis_phase(self, topic: str, research_results: Dict[str, Any]) -> Dict[str, Any]:
        """Execute analysis phase using AnalysisAgent"""
        logger.info(f"Starting analysis phase for: {topic}")
        
        analysis_agent = self.agents.get("analysis")
        if not analysis_agent:
            raise ValueError("AnalysisAgent not found in agents")
        
        research_data = research_results.get("results", [])
        
        if not research_data:
            logger.warning("No research data available for analysis")
            return {
                "phase": "analysis",
                "insights": ["No data available for analysis"],
                "total_insights": 0,
                "status": "skipped"
            }
        
        # Execute analysis
        analysis_result = await analysis_agent.execute(
            task=f"Analyze research findings about: {topic}",
            context={"research_data": research_data}
        )
        
        insights = analysis_result.get("insights", []) if analysis_result["status"] == "success" else []
        
        return {
            "phase": "analysis",
            "insights": insights,
            "total_insights": len(insights),
            "agent_output": analysis_result,
            "status": analysis_result["status"]
        }
    
    async def _writing_phase(self, topic: str, 
                           research_results: Dict[str, Any],
                           analysis_results: Dict[str, Any]) -> Dict[str, Any]:
        """Execute writing phase using WriterAgent"""
        logger.info(f"Starting writing phase for: {topic}")
        
        writer_agent = self.agents.get("writer")
        if not writer_agent:
            raise ValueError("WriterAgent not found in agents")
        
        research_data = research_results.get("results", [])
        analysis_data = analysis_results.get("insights", [])
        
        # Create comprehensive research report
        report_result = await writer_agent.execute(
            task="research_report",
            context={
                "topic": topic,
                "research_data": research_data,
                "analysis_results": analysis_data
            }
        )
        
        # Create executive summary
        summary_result = await writer_agent.execute(
            task="executive_summary",
            context={
                "topic": topic,
                "research_data": research_data,
                "analysis_results": analysis_data
            }
        )
        
        documents = []
        if report_result["status"] == "success":
            documents.append({
                "type": "research_report",
                "path": report_result["document_path"]
            })
        
        if summary_result["status"] == "success":
            documents.append({
                "type": "executive_summary",
                "path": summary_result["document_path"]
            })
        
        return {
            "phase": "writing",
            "documents_created": documents,
            "research_report": report_result,
            "executive_summary": summary_result,
            "total_documents": len(documents)
        }
    
    async def run_quick_research(self, topic: str) -> Dict[str, Any]:
        """Run a quick research workflow (simplified version)"""
        logger.info(f"Running quick research for: {topic}")
        
        # Get research data
        research_agent = self.agents.get("research")
        research_result = await research_agent.execute(
            task=f"Quick search about: {topic}"
        )
        
        if research_result["status"] != "success":
            return {"status": "failed", "error": "Research phase failed"}
        
        # Simple analysis
        analysis_agent = self.agents.get("analysis")
        analysis_result = await analysis_agent.execute(
            task=f"Quick analysis of: {topic}",
            context={"research_data": research_result["results"][:3]}  # Use top 3 results
        )
        
        return {
            "topic": topic,
            "research": research_result,
            "analysis": analysis_result,
            "timestamp": datetime.now().isoformat()
        }
    
    def get_workflow_history(self) -> List[Dict[str, Any]]:
        """Get history of all workflows run"""
        return self.workflow_history
    
    def clear_history(self):
        """Clear workflow history"""
        self.workflow_history = []
        
    def get_agent_status(self) -> Dict[str, str]:
        """Get status of all agents"""
        status = {}
        for name, agent in self.agents.items():
            status[name] = {
                "name": agent.name,
                "role": agent.role,
                "memory_entries": len(agent.memory)
            }
        return status
    
        async def run_advanced_workflow(self, topic: str):
         """Run workflow with all 5 agents"""
        logger.info(f"Running advanced workflow for: {topic}")
        
        # Get all agents
        research_agent = self.agents.get("research")
        analysis_agent = self.agents.get("analysis")
        writer_agent = self.agents.get("writer")
        validation_agent = self.agents.get("validation")
        visualization_agent = self.agents.get("visualization")
        
        results = {}
        
        # 1. Research phase
        if research_agent:
            results["research"] = await research_agent.execute(
                f"Research: {topic}",
                {"mode": "advanced"}
            )
        
        # 2. Analysis phase
        if analysis_agent:
            results["analysis"] = await analysis_agent.execute(
                f"Analyze: {topic}",
                {"research_data": results.get("research", {}).get("results", [])}
            )
        
        # 3. Validation phase
        if validation_agent:
            results["validation"] = await validation_agent.execute(
                f"Validate: {topic}",
                {
                    "research_data": results.get("research", {}).get("results", []),
                    "analysis_results": results.get("analysis", {}).get("insights", [])
                }
            )
        
        # 4. Writing phase
        if writer_agent:
            results["writing"] = await writer_agent.execute(
                "research_report",
                {
                    "topic": topic,
                    "research_data": results.get("research", {}).get("results", []),
                    "analysis_results": results.get("analysis", {}).get("insights", [])
                }
            )
        
        # 5. Visualization phase
        if visualization_agent:
            results["visualization"] = await visualization_agent.execute(
                f"Visualize: {topic}",
                {
                    "data": {
                        "topic": topic,
                        "insights": results.get("analysis", {}).get("insights", []),
                        "validation_score": results.get("validation", {}).get("validation_score", 0)
                    }
                }
            )
        
        return {
            "topic": topic,
            "agents_used": list(self.agents.keys()),
            "results": results,
            "timestamp": datetime.now().isoformat()
        }
#!/usr/bin/env python3
"""
Multi-Agent Research Assistant
Astonishing Agentic AI Project for Autonomous Research
"""

import asyncio
import sys
import os
from typing import List, Optional
import logging

# Add src to Python path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from src.agents.research_agent import ResearchAgent
from src.agents.analysis_agent import AnalysisAgent
from src.agents.writer_agent import WriterAgent
from src.orchestration.orchestrator import Orchestrator
from src.utils.helpers import load_config, format_results_for_display, save_results, validate_topic

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('research_assistant.log')
    ]
)

logger = logging.getLogger(__name__)

class MultiAgentResearchAssistant:
    """Main application class for the Multi-Agent Research Assistant"""
    
    def __init__(self):
        self.config = load_config()
        self.agents = {}
        self.orchestrator = None
        self._initialize_agents()
    
    def _initialize_agents(self):
        """Initialize all agents"""
        logger.info("Initializing agents...")
        
        # Research Agent
        research_config = self.config['agents']['research']
        self.agents['research'] = ResearchAgent()
        self.agents['research'].max_results = research_config['max_results']
        
        # Analysis Agent
        analysis_config = self.config['agents']['analysis']
        self.agents['analysis'] = AnalysisAgent()
        
        # Writer Agent
        writer_config = self.config['agents']['writer']
        self.agents['writer'] = WriterAgent()
        
        # Create orchestrator
        self.orchestrator = Orchestrator(self.agents)
        
        logger.info(f"Initialized {len(self.agents)} agents: {list(self.agents.keys())}")
    
    async def run_complete_research(self, topic: str, subtopics: Optional[List[str]] = None):
        """Run complete research workflow"""
        print(f"\n{'='*60}")
        print(f"STARTING RESEARCH: {topic}")
        print(f"{'='*60}\n")
        
        if not validate_topic(topic):
            print("Error: Invalid topic. Please provide a meaningful research topic.")
            return None
        
        logger.info(f"Starting complete research for topic: {topic}")
        
        try:
            # Run the workflow
            results = await self.orchestrator.run_research_workflow(topic, subtopics)
            
            # Display results
            print("\n" + "="*60)
            print("RESEARCH COMPLETED!")
            print("="*60)
            print(format_results_for_display(results))
            
            # Save results to file
            json_path = save_results(results)
            if json_path:
                print(f"\nFull results saved to: {json_path}")
            
            # Show document paths
            if "results" in results and "writing" in results["results"]:
                documents = results["results"]["writing"].get("documents_created", [])
                if documents:
                    print("\nGenerated Documents:")
                    for doc in documents:
                        print(f"  • {doc['type'].replace('_', ' ').title()}: {doc['path']}")
            
            return results
            
        except Exception as e:
            logger.error(f"Research workflow failed: {str(e)}")
            print(f"\nError: Research workflow failed - {str(e)}")
            return None
    
    async def run_quick_research(self, topic: str):
        """Run quick research (fast mode)"""
        print(f"\n🚀 Running Quick Research: {topic}")
        
        if not validate_topic(topic):
            print("Error: Invalid topic.")
            return None
        
        try:
            results = await self.orchestrator.run_quick_research(topic)
            
            print("\nQuick Research Results:")
            print("-" * 40)
            
            if results["research"]["status"] == "success":
                research_data = results["research"]["results"]
                print(f"📚 Found {len(research_data)} sources")
                
                if research_data:
                    print("\nTop Sources:")
                    for i, source in enumerate(research_data[:3], 1):
                        print(f"  {i}. {source.get('title', 'No title')}")
                        print(f"     URL: {source.get('url', 'N/A')}")
            
            if results["analysis"]["status"] == "success":
                insights = results["analysis"].get("insights", [])
                print(f"\n💡 Generated {len(insights)} insights:")
                for insight in insights[:5]:
                    print(f"  • {insight}")
            
            return results
            
        except Exception as e:
            logger.error(f"Quick research failed: {str(e)}")
            print(f"\nError: Quick research failed - {str(e)}")
            return None
    
    async def interactive_mode(self):
        """Run in interactive mode"""
        print("\n" + "="*60)
        print("MULTI-AGENT RESEARCH ASSISTANT")
        print("="*60)
        print("An Astonishing Agentic AI Project")
        print("="*60)
        
        while True:
            print("\nOptions:")
            print("  1. Complete Research Workflow")
            print("  2. Quick Research")
            print("  3. Show Agent Status")
            print("  4. View Workflow History")
            print("  5. Exit")
            
            choice = input("\nEnter your choice (1-5): ").strip()
            
            if choice == "1":
                topic = input("\nEnter research topic: ").strip()
                if topic:
                    subtopics_input = input("Enter subtopics (comma-separated, optional): ").strip()
                    subtopics = [s.strip() for s in subtopics_input.split(",")] if subtopics_input else None
                    await self.run_complete_research(topic, subtopics)
            
            elif choice == "2":
                topic = input("\nEnter research topic: ").strip()
                if topic:
                    await self.run_quick_research(topic)
            
            elif choice == "3":
                status = self.orchestrator.get_agent_status()
                print("\nAgent Status:")
                print("-" * 40)
                for agent_name, agent_info in status.items():
                    print(f"\n{agent_name.upper()}:")
                    print(f"  Name: {agent_info['name']}")
                    print(f"  Role: {agent_info['role']}")
                    print(f"  Memory entries: {agent_info['memory_entries']}")
            
            elif choice == "4":
                history = self.orchestrator.get_workflow_history()
                if not history:
                    print("\nNo workflow history found.")
                else:
                    print(f"\nWorkflow History ({len(history)} entries):")
                    print("-" * 40)
                    for i, workflow in enumerate(history, 1):
                        print(f"\n{i}. {workflow.get('workflow_id', 'Unknown')}")
                        print(f"   Topic: {workflow.get('topic', 'N/A')}")
                        print(f"   Status: {workflow.get('status', 'N/A')}")
                        print(f"   Time: {workflow.get('start_time', 'N/A')}")
            
            elif choice == "5":
                print("\nThank you for using the Multi-Agent Research Assistant!")
                print("Exiting...")
                break
            
            else:
                print("\nInvalid choice. Please try again.")
    
    def get_system_info(self):
        """Get system information"""
        info = {
            "project": "Multi-Agent Research Assistant",
            "agents": list(self.agents.keys()),
            "config": self.config,
            "output_directory": "outputs",
            "log_file": "research_assistant.log"
        }
        return info


async def main():
    """Main entry point"""
    
    # Parse command line arguments
    import argparse
    parser = argparse.ArgumentParser(description="Multi-Agent Research Assistant")
    parser.add_argument("--topic", help="Research topic")
    parser.add_argument("--quick", action="store_true", help="Run quick research")
    parser.add_argument("--interactive", "-i", action="store_true", help="Interactive mode")
    parser.add_argument("--subtopics", help="Comma-separated list of subtopics")
    parser.add_argument("--info", action="store_true", help="Show system information")
    
    args = parser.parse_args()
    
    # Create application instance
    app = MultiAgentResearchAssistant()
    
    if args.info:
        # Show system information
        info = app.get_system_info()
        print("\nSystem Information:")
        print("=" * 60)
        print(f"Project: {info['project']}")
        print(f"Agents: {', '.join(info['agents'])}")
        print(f"Output Directory: {info['output_directory']}")
        print(f"Log File: {info['log_file']}")
        return
    
    if args.topic:
        # Command line mode
        subtopics = args.subtopics.split(",") if args.subtopics else None
        
        if args.quick:
            await app.run_quick_research(args.topic)
        else:
            await app.run_complete_research(args.topic, subtopics)
    
    elif args.interactive:
        # Interactive mode
        await app.interactive_mode()
    
    else:
        # Default: show help and enter interactive mode
        print("\nNo arguments provided. Starting interactive mode...")
        await app.interactive_mode()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\nResearch interrupted by user. Exiting...")
    except Exception as e:
        logger.error(f"Application error: {str(e)}")
        print(f"\nError: {str(e)}")
        sys.exit(1)
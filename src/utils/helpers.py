import json
import yaml
import os
from typing import Dict, Any, List
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

def load_config(config_path: str = "config/config.yaml") -> Dict[str, Any]:
    """Load configuration from YAML file"""
    default_config = {
        "agents": {
            "research": {
                "max_results": 5,
                "search_timeout": 30
            },
            "analysis": {
                "max_insights": 5,
                "use_llm": True
            },
            "writer": {
                "output_format": "markdown",
                "save_path": "outputs"
            }
        },
        "workflow": {
            "max_concurrent_tasks": 3,
            "timeout_seconds": 300
        }
    }
    
    if os.path.exists(config_path):
        try:
            with open(config_path, 'r') as f:
                user_config = yaml.safe_load(f)
                # Merge with default config
                return _deep_merge(default_config, user_config)
        except Exception as e:
            logger.warning(f"Error loading config {config_path}: {str(e)}. Using defaults.")
    
    return default_config

def _deep_merge(base: Dict, update: Dict) -> Dict:
    """Deep merge two dictionaries"""
    result = base.copy()
    
    for key, value in update.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = value
    
    return result

def save_results(results: Dict[str, Any], filename: str = None) -> str:
    """Save results to JSON file"""
    if filename is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"results_{timestamp}.json"
    
    output_dir = "outputs"
    os.makedirs(output_dir, exist_ok=True)
    
    filepath = os.path.join(output_dir, filename)
    
    try:
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, default=str)
        logger.info(f"Results saved to {filepath}")
        return filepath
    except Exception as e:
        logger.error(f"Error saving results: {str(e)}")
        return None

def format_results_for_display(results: Dict[str, Any]) -> str:
    """Format results for console display"""
    output = []
    
    if "workflow_id" in results:
        output.append(f"Workflow ID: {results['workflow_id']}")
        output.append(f"Topic: {results.get('topic', 'N/A')}")
        output.append(f"Status: {results.get('status', 'N/A')}")
        output.append(f"Duration: {results.get('start_time', 'N/A')} to {results.get('end_time', 'N/A')}")
        output.append("")
    
    if "results" in results:
        for phase, phase_results in results["results"].items():
            output.append(f"=== {phase.upper()} PHASE ===")
            
            if phase == "research":
                output.append(f"Sources found: {phase_results.get('total_sources', 0)}")
                output.append(f"Search queries: {', '.join(phase_results.get('queries', []))}")
            
            elif phase == "analysis":
                insights = phase_results.get('insights', [])
                output.append(f"Insights generated: {len(insights)}")
                for i, insight in enumerate(insights[:3], 1):
                    output.append(f"  {i}. {insight}")
                if len(insights) > 3:
                    output.append(f"  ... and {len(insights) - 3} more")
            
            elif phase == "writing":
                documents = phase_results.get('documents_created', [])
                output.append(f"Documents created: {len(documents)}")
                for doc in documents:
                    output.append(f"  - {doc.get('type', 'unknown')}: {doc.get('path', 'N/A')}")
            
            output.append("")
    
    return "\n".join(output)

def validate_topic(topic: str) -> bool:
    """Validate if topic is appropriate for research"""
    if not topic or not isinstance(topic, str):
        return False
    
    topic = topic.strip()
    
    # Check minimum length
    if len(topic) < 3:
        return False
    
    # Check for inappropriate content (basic filter)
    inappropriate_words = ["harmful", "illegal", "explicit", "dangerous"]
    for word in inappropriate_words:
        if word in topic.lower():
            return False
    
    return True

def cleanup_old_files(days_old: int = 7, directory: str = "outputs"):
    """Clean up files older than specified days"""
    try:
        cutoff_time = datetime.now().timestamp() - (days_old * 24 * 60 * 60)
        
        for filename in os.listdir(directory):
            filepath = os.path.join(directory, filename)
            if os.path.isfile(filepath):
                file_time = os.path.getmtime(filepath)
                if file_time < cutoff_time:
                    os.remove(filepath)
                    logger.info(f"Removed old file: {filename}")
        
        return True
    except Exception as e:
        logger.error(f"Error cleaning up files: {str(e)}")
        return False
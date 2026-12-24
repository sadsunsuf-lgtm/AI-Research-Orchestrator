import json
import logging
import secrets
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from src.agents.analysis_agent import AnalysisAgent
from src.agents.research_agent import ResearchAgent
from src.agents.validation_agent import ValidationAgent
from src.agents.visualization_agent import VisualizationAgent
from src.agents.writer_agent import CITATION_STYLES, WriterAgent
from src.utils.cache import cache
from src.utils.helpers import ROOT, clean_topic, env_value, load_config
from src.utils.llm import get_language_model

logger = logging.getLogger(__name__)
DEPTHS = ("Quick", "Standard", "Deep")
MAX_SUBTOPICS = 4


class LimitReached(Exception):
    """The site has done its research runs for today."""


class Orchestrator:
    """Runs the five agents one after the other. Each one works with what the agents before it found."""

    def __init__(self, config: Optional[Dict[str, Any]] = None, language_model=None):
        self.config = config or load_config()
        self.language_model = language_model or get_language_model(self.config)
        self.agents = [ResearchAgent(self.config), AnalysisAgent(self.config, self.language_model),
                       ValidationAgent(self.config), VisualizationAgent(self.config),
                       WriterAgent(self.config, self.language_model)]

    async def run(self, topic: str, subtopics: Optional[List[str]] = None, depth: str = "Standard",
                  citation_style: str = "APA", on_step: Callable[[str, str], None] = lambda name, text: None,
                  run_id: str = "") -> Dict[str, Any]:
        """Returns the whole run. Its status is "completed", or "no_sources" if nothing was found.

        on_step(agent, text) is called with "" when an agent starts and with one line when it is done.
        """
        topic = clean_topic(topic)
        subtopics = [clean_topic(subtopic) for subtopic in subtopics or [] if subtopic.strip()]
        if len(subtopics) > MAX_SUBTOPICS:
            raise ValueError(f"Please enter at most {MAX_SUBTOPICS} subtopics.")
        if depth not in DEPTHS or citation_style not in CITATION_STYLES:
            raise ValueError("This depth or citation style does not exist.")
        self._count_run()

        clock, started = time.monotonic(), datetime.now()
        run = {"id": run_id or f"{started:%Y%m%d-%H%M%S}-{secrets.token_hex(4)}", "topic": topic,
               "subtopics": subtopics, "depth": depth, "citation_style": citation_style,
               "started": started.isoformat(timespec="seconds")}
        folder = ROOT / self.config["writer"]["output_folder"] / run["id"]
        folder.mkdir(parents=True, exist_ok=True)
        run["folder"] = str(folder)
        for agent in self.agents:
            on_step(agent.name, "")
            run.update(await agent.execute(run))
            on_step(agent.name, agent.summary(run))
            if not run["sources"]:
                folder.rmdir()
                message = ("The search services did not answer. Please try again in a minute." if run["search_failed"]
                           else "No sources were found for this topic. Please try other words.")
                return {**run, "status": "no_sources", "message": message, "seconds": round(time.monotonic() - clock, 1)}
        run.update(status="completed", seconds=round(time.monotonic() - clock, 1))
        (Path(folder) / "run.json").write_text(json.dumps(run, indent=2, ensure_ascii=False), encoding="utf-8")
        return run

    @staticmethod
    def _count_run() -> None:
        limit = int(env_value("RESEARCH_DAILY_LIMIT") or 50)
        if limit and cache.count(f"runs:{datetime.now():%Y-%m-%d}", 24 * 3600) > limit:
            raise LimitReached("The free research runs for today are used up. Please come back tomorrow.")

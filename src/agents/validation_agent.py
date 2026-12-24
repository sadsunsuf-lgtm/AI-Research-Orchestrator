from typing import Any, Dict, List

from src.agents.base_agent import BaseAgent
from src.utils.helpers import numbers, overlap

ENOUGH_SOURCES = 3
ENOUGH_WEBSITES = 3
MIN_SUPPORT = 0.5           # at least half of an insight's words must be in the sources it names


class ValidationAgent(BaseAgent):
    name = "Validation Agent"
    role = "Checks every insight against its sources and scores the run"

    async def execute(self, run: Dict[str, Any]) -> Dict[str, Any]:
        sources = {source["number"]: source for source in run["sources"]}
        insights = [{**insight, "problem": self._problem(insight, sources)} for insight in run["insights"]]
        websites = {source["website"] for source in run["sources"]}
        named = sum(1 for insight in insights if insight["sources"] and all(n in sources for n in insight["sources"]))
        supported = sum(1 for insight in insights if not insight["problem"])
        total = len(insights)
        checks = [
            self._check("Enough sources", len(sources), ENOUGH_SOURCES, f"{len(sources)} found, {ENOUGH_SOURCES} wanted"),
            self._check("Different websites", len(websites), ENOUGH_WEBSITES,
                        f"{len(websites)} found, {ENOUGH_WEBSITES} wanted"),
            self._check("Insights name a source", named, total, f"{named} of {total}"),
            self._check("Insights match their source", supported, total, f"{supported} of {total}"),
        ]
        return {"insights": insights,
                "validation": {"score": round(sum(check["points"] for check in checks)), "checks": checks,
                               "recommendations": self._recommendations(checks)}}

    def summary(self, run: Dict[str, Any]) -> str:
        flagged = sum(1 for insight in run["insights"] if insight["problem"])
        return f"score {run['validation']['score']} of 100, {flagged} insights flagged"

    @staticmethod
    def _problem(insight: Dict[str, Any], sources: Dict[int, Dict[str, Any]]) -> str:
        if not insight["sources"]:
            return "No source is named"
        if any(number not in sources for number in insight["sources"]):
            return "It names a source that does not exist"
        text = " ".join(f"{sources[number]['title']} {sources[number]['text']}" for number in insight["sources"])
        missing = numbers(insight["text"]) - numbers(text)
        if missing:
            return f"Not in the source: {', '.join(sorted(missing))}"
        if overlap(insight["text"], text) < MIN_SUPPORT:
            return "The source uses mostly other words, please check it"
        return ""

    @staticmethod
    def _check(name: str, reached: int, wanted: int, detail: str) -> Dict[str, Any]:
        """Each of the four checks is worth 25 points."""
        return {"name": name, "points": 25 * min(reached / wanted, 1) if wanted else 0, "detail": detail,
                "passed": bool(wanted) and reached >= wanted}

    @staticmethod
    def _recommendations(checks: List[Dict[str, Any]]) -> List[str]:
        advice = ["Use a wider topic or the Deep setting to find more sources.",
                  "Compare with other websites: these sources come from only a few.",
                  "Look for a source for the insights that name none.",
                  "Open the source of each flagged insight before you use it."]
        return [text for check, text in zip(checks, advice) if not check["passed"]]

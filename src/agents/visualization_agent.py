from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Tuple

from matplotlib.figure import Figure

from src.agents.base_agent import BaseAgent
from src.utils.helpers import key_words

COLOR = "#4c51bf"
MAX_BARS = 8


class VisualizationAgent(BaseAgent):
    name = "Visualization Agent"
    role = "Draws charts of the sources and their most used words"

    async def execute(self, run: Dict[str, Any]) -> Dict[str, Any]:
        websites = Counter(source["website"] for source in run["sources"]).most_common(MAX_BARS)
        words = Counter()
        for source in run["sources"]:       # a word counts once for each source
            words.update(set(key_words(f"{source['title']} {source['text']}")))
        common = [(word, count) for word, count in sorted(words.items(), key=lambda entry: (-entry[1], entry[0]))
                  if count > 1][:MAX_BARS]
        charts = [self._bars(run["folder"], "sources_by_website", "Sources by website", websites)]
        if common:
            charts.append(self._bars(run["folder"], "common_words", "Words found in the most sources", common))
        return {"charts": charts}

    def summary(self, run: Dict[str, Any]) -> str:
        return f"drew {len(run['charts'])} charts"

    @staticmethod
    def _bars(folder: str, name: str, title: str, rows: List[Tuple[str, int]]) -> Dict[str, str]:
        figure = Figure(figsize=(7, 0.45 * max(len(rows), 3) + 1.2), layout="constrained")
        axes = figure.subplots()
        bars = axes.barh([label for label, _ in rows], [count for _, count in rows], color=COLOR, height=0.6)
        axes.bar_label(bars, padding=4)
        axes.set_ylim(max(len(rows), 3) - 0.5, -0.5)        # a single bar must not fill the chart
        axes.set_title(title, loc="left", fontsize=12)
        axes.set_xlim(0, max(count for _, count in rows) * 1.1)
        axes.xaxis.set_visible(False)
        axes.tick_params(left=False)
        axes.spines[:].set_visible(False)
        path = Path(folder) / f"{name}.png"
        figure.savefig(path, dpi=150)
        return {"title": title, "path": str(path)}

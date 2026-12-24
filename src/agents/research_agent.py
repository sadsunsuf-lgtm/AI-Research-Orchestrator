import asyncio
import hashlib
import threading
import time
from typing import Any, Dict, List, Tuple
from urllib.parse import urlparse

import requests
from ddgs import DDGS

from src.agents.base_agent import BaseAgent
from src.utils.cache import cache
from src.utils.helpers import overlap

SOURCE_LENGTH = 1500
MIN_OVERLAP = 0.34          # a source must have at least a third of the search's words
WIKIPEDIA_TRIES = 3
_wikipedia = threading.Lock()


def search_web(query: str, limit: int, timeout: int) -> List[Dict[str, str]]:
    """Free web search without a key."""
    return [{"title": found.get("title"), "url": found.get("href"), "text": found.get("body")}
            for found in DDGS(timeout=timeout).text(query, max_results=limit)]


def search_wikipedia(query: str, limit: int, timeout: int) -> List[Dict[str, str]]:
    params = {"action": "query", "format": "json", "generator": "search", "gsrsearch": query, "gsrlimit": limit,
              "prop": "extracts|info", "inprop": "url", "exintro": 1, "explaintext": 1, "exlimit": "max"}
    with _wikipedia:        # one search at a time, as Wikipedia asks
        for attempt in range(1, WIKIPEDIA_TRIES + 1):
            response = requests.get("https://en.wikipedia.org/w/api.php", params=params, timeout=timeout,
                                    headers={"User-Agent": "ai-research-orchestrator/2.0"})
            # Wikipedia sometimes asks shared servers to slow down for a moment
            if response.status_code != 429 or attempt == WIKIPEDIA_TRIES:
                break
            time.sleep(2 * attempt)
    response.raise_for_status()
    pages = response.json().get("query", {}).get("pages", {}).values()
    return [{"title": page.get("title"), "url": page.get("fullurl"), "text": page.get("extract")}
            for page in sorted(pages, key=lambda page: page.get("index", 0))]


class ResearchAgent(BaseAgent):
    name = "Research Agent"
    role = "Searches the web and Wikipedia for sources"

    async def execute(self, run: Dict[str, Any]) -> Dict[str, Any]:
        queries = self._queries(run)
        found = await asyncio.gather(*(asyncio.to_thread(self._search, query, run["depth"]) for query in queries))
        sources, seen = [], set()
        for query, (results, _) in zip(queries, found):
            for source in results:
                address = source["url"].split("#")[0].rstrip("/")
                if address not in seen:
                    seen.add(address)
                    sources.append({"number": len(sources) + 1, "query": query, **source})
        search_failed = not sources and any(failed for _, failed in found)
        return {"queries": queries, "sources": sources, "search_failed": search_failed}

    def summary(self, run: Dict[str, Any]) -> str:
        return f"found {len(run['sources'])} sources with {len(run['queries'])} searches"

    @staticmethod
    def _queries(run: Dict[str, Any]) -> List[str]:
        topic = run["topic"]
        queries = [topic] + [f"{topic} {subtopic}" for subtopic in run["subtopics"]]
        if run["depth"] == "Deep":
            queries += [f"{topic} statistics", f"{topic} challenges"]
        return list(dict.fromkeys(queries))

    def _search(self, query: str, depth: str) -> Tuple[List[Dict[str, str]], bool]:
        """The sources, and whether no search service answered."""
        settings = self.config["research"]
        limit = settings["results_per_query"][depth]
        key = "search:" + hashlib.sha256(f"{limit}:{query.lower()}".encode()).hexdigest()
        sources = cache.get(key)
        if sources is not None:
            return sources, False
        sources, failures = [], 0
        for search in (search_web, search_wikipedia):       # Wikipedia fills up what the web search leaves open
            if len(sources) >= limit:
                break
            try:
                results = search(query, limit, settings["search_timeout"])
            except Exception as error:      # search services fail in many ways, and the next one may still work
                self.logger.warning("%s: %s", search.__name__, type(error).__name__)
                failures += 1
                continue
            sources += [self._tidy(result) for result in results if self._is_useful(query, result)]
        sources = sources[:limit]
        if sources:
            cache.set(key, sources, settings["cache_hours"] * 3600)
        return sources, failures == 2

    @staticmethod
    def _is_useful(query: str, result: Dict[str, str]) -> bool:
        title, url, text = result["title"], result["url"], result["text"]
        return bool(title and text and str(url).startswith(("https://", "http://"))
                    and "may refer to" not in text[:120] and overlap(query, f"{title} {text}") >= MIN_OVERLAP)

    @staticmethod
    def _tidy(result: Dict[str, str]) -> Dict[str, str]:
        return {"title": " ".join(result["title"].split()), "url": result["url"],
                "website": urlparse(result["url"]).netloc.lower().replace("www.", "", 1),
                "text": " ".join(result["text"].split())[:SOURCE_LENGTH]}

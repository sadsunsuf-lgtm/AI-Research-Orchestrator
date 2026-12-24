import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from database import database as database_module
from src.agents import research_agent
from src.utils import cache as cache_module, helpers

SOURCES = [
    {"title": "Solar power in Pakistan", "url": "https://en.wikipedia.org/wiki/Solar_power_in_Pakistan",
     "text": "Pakistan has some of the highest solar potential in the world. Solar panels reached 17 GW of imports in "
             "2024, mostly for homes and farms."},
    {"title": "Pakistan's solar boom", "url": "https://www.example.com/boom",
     "text": "Many homes in Pakistan bought solar panels because grid electricity became expensive in recent years."},
    {"title": "Energy policy", "url": "https://energy.example.org/policy",
     "text": "The government of Pakistan plans that solar power and wind supply more electricity by 2030."},
]


@pytest.fixture(autouse=True)
def offline(monkeypatch, tmp_path):
    """No key, no network, an empty cache, and files in a temporary folder."""
    for name in ("GROQ_API_KEY", "OPENAI_API_KEY", "RESEARCH_DAILY_LIMIT"):
        monkeypatch.setenv(name, "")
    fresh = cache_module.Cache()
    from api import main
    from api.utils import auth
    from src.orchestration import orchestrator
    for module in (research_agent, auth, orchestrator, main):
        monkeypatch.setattr(module, "cache", fresh)
    monkeypatch.setattr(orchestrator, "ROOT", tmp_path)
    monkeypatch.setattr(database_module, "_database", database_module.Database(f"sqlite:///{tmp_path / 'test.db'}"))
    monkeypatch.setattr(research_agent, "search_web", lambda query, limit, timeout: [dict(source) for source in SOURCES])
    monkeypatch.setattr(research_agent, "search_wikipedia", lambda query, limit, timeout: [])


class FakeModel:
    """Gives the prepared answers one after the other. An error among them is raised."""
    provider = "Groq"

    def __init__(self, *answers):
        self.answers, self.questions = list(answers), []

    def ask(self, instructions, text):
        self.questions.append(text)
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer


@pytest.fixture
def fake_model():
    return FakeModel

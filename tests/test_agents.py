import asyncio
import json
from pathlib import Path

import pytest

from src.agents import research_agent
from src.agents.analysis_agent import parse_insights
from src.agents.writer_agent import cite, escape
from src.orchestration.orchestrator import LimitReached, Orchestrator
from src.utils.helpers import clean_topic, load_config, numbers, overlap
from src.utils.llm import LanguageModel, LLMError, get_language_model

TOPIC = "solar power in Pakistan"
GOOD = "- Pakistan imported 17 GW of solar panels in 2024 [1]\n- Homes bought solar panels because electricity is expensive [2]"


def research(model=None, topic=TOPIC, **options):
    return asyncio.run(Orchestrator(language_model=model).run(topic, **options))


def test_run_without_ai():
    steps = []
    run = research(on_step=lambda name, text: steps.append(name))
    assert run["status"] == "completed" and len(run["sources"]) == 3 and run["insights"]
    assert run["method"] == "Key sentences (no AI)" and run["validation"]["score"] == 100
    texts = {source["number"]: source["text"] for source in run["sources"]}
    assert all(insight["text"] in texts[insight["sources"][0]] for insight in run["insights"])
    assert steps[::2] == steps[1::2] == [agent.name for agent in Orchestrator().agents]


def test_files_are_real():
    run = research()
    assert Path(run["documents"]["pdf"]).read_bytes().startswith(b"%PDF")
    assert len(run["charts"]) == 2
    assert all(Path(chart["path"]).read_bytes().startswith(b"\x89PNG") for chart in run["charts"])
    assert "Solar\\_power" not in run["report"] and "https://en.wikipedia.org/wiki/Solar_power_in_Pakistan" in run["report"]
    assert json.loads((Path(run["folder"]) / "run.json").read_text(encoding="utf-8"))["topic"] == TOPIC


def test_run_with_ai(fake_model):
    model = fake_model(GOOD, "Pakistan imported 17 GW of solar panels in 2024.")
    run = research(model)
    assert run["method"] == "AI (Groq)" and run["overview"].startswith("Pakistan imported")
    assert [insight["sources"] for insight in run["insights"]] == [[1], [2]]
    assert not any(insight["problem"] for insight in run["insights"])
    assert "grid electricity became expensive" in model.questions[0]


def test_invented_facts_are_flagged_and_kept_out_of_the_summary(fake_model):
    model = fake_model(GOOD + "\n- Solar panels in Pakistan reached 99 GW [1]\n- Pakistan homes like solar panels [9]"
                       "\n- Pakistan homes like solar panels a lot", "Imports were 17 GW.")
    run = research(model)
    assert [insight["problem"] for insight in run["insights"][2:]] == [
        "Not in the source: 99", "It names a source that does not exist", "No source is named"]
    assert run["validation"]["score"] < 100 and "99 GW" not in model.questions[1]
    assert "Check this: Not in the source: 99" in run["report"]


def test_summary_with_new_figures_is_left_out(fake_model):
    run = research(fake_model(GOOD, "Solar grew by 80% in 2024."))
    assert run["overview"] == "" and "left out" in run["notes"][0]


def test_ai_failure_still_gives_a_report(fake_model):
    run = research(fake_model(LLMError("Groq did not answer.")))
    assert run["status"] == "completed" and run["insights"] and "Groq did not answer." in run["report"]


def test_few_sources_lower_the_score(monkeypatch):
    first = research_agent.search_web("", 1, 1)[:1]
    monkeypatch.setattr(research_agent, "search_web", lambda *_: first)
    run = research()
    assert run["validation"]["score"] == 67 and len(run["validation"]["recommendations"]) == 2


def fail(*_):
    raise TimeoutError


def test_wikipedia_when_the_web_search_fails(monkeypatch):
    pages = research_agent.search_web("", 1, 1)[:1]
    monkeypatch.setattr(research_agent, "search_web", fail)
    monkeypatch.setattr(research_agent, "search_wikipedia", lambda *_: pages)
    assert len(research()["sources"]) == 1


def test_nothing_is_made_up_without_sources(monkeypatch, tmp_path):
    run = research(topic="asdfgh zxcvbn")
    assert run["status"] == "no_sources" and "other words" in run["message"] and "report" not in run
    assert not list((tmp_path / "outputs").iterdir())
    monkeypatch.setattr(research_agent, "search_web", fail)
    monkeypatch.setattr(research_agent, "search_wikipedia", fail)
    assert "try again" in research(topic="solar energy")["message"]


def test_searches_and_cache(monkeypatch):
    asked = []
    sources = research_agent.search_web("", 1, 1)
    monkeypatch.setattr(research_agent, "search_web", lambda query, limit, _: asked.append((query, limit)) or sources)
    run = research(subtopics=["cost", " "], depth="Deep")
    assert run["queries"] == [TOPIC, f"{TOPIC} cost", f"{TOPIC} statistics", f"{TOPIC} challenges"]
    assert len(run["sources"]) == 3 and {limit for _, limit in asked} == {6}
    research(subtopics=["cost"], depth="Deep")
    assert len(asked) == 4


@pytest.mark.parametrize("options", [{"depth": "Endless"}, {"citation_style": "None"}, {"subtopics": ["abc"] * 5}])
def test_wrong_settings(options):
    with pytest.raises(ValueError):
        research(**options)


def test_daily_limit(monkeypatch):
    monkeypatch.setenv("RESEARCH_DAILY_LIMIT", "1")
    research()
    with pytest.raises(LimitReached):
        research()


def test_text_from_the_web_stays_text(monkeypatch):
    source = {"title": "Solar power in Pakistan ![x](https://bad.example/p.png)", "url": "https://a.example/x",
              "text": "<script>alert(1)</script> Solar power in Pakistan keeps growing for homes and farms every year."}
    monkeypatch.setattr(research_agent, "search_web", lambda *_: [
        source, {**source, "url": "javascript:alert(1)"}, {**source, "url": "https://b.example", "text": None}])
    run = research()
    assert len(run["sources"]) == 1
    assert "![x]" not in run["report"] and "<script>" not in run["report"]


def test_parse_insights():
    answer = "Here are the findings:\n1. **Solar** power grew fast [1, 3]\n* Prices fell by half 【2】\n2024 was a record solar year [1]"
    assert parse_insights(answer) == [
        {"text": "Solar power grew fast", "sources": [1, 3]}, {"text": "Prices fell by half", "sources": [2]},
        {"text": "2024 was a record solar year", "sources": [1]}]
    assert parse_insights("NONE") == []


def test_topic():
    assert clean_topic("  solar\n power ") == "solar power" and clean_topic("پاکستان میں شمسی توانائی")
    assert clean_topic("dangerous weather")
    for topic in ("", "ab", "12345", "???", "x" * 301):
        with pytest.raises(ValueError):
            clean_topic(topic)


def test_numbers_and_overlap():
    assert numbers("1,200.50 and 17, then 007") == {"1200.5", "17", "7"}
    assert overlap("accurate models", "the accuracy of a model") == 1 and overlap("cats", "dogs") == 0


def test_citation_styles():
    source = {"title": "Solar.", "website": "a.org", "url": "https://a.org/x"}
    date = "2026-01-05T10:00:00"
    assert cite(source, "APA", date) == "Solar. (n.d.). a.org. Retrieved January 5, 2026, from https://a.org/x"
    assert cite(source, "MLA", date) == "“Solar.” a.org, https://a.org/x. Accessed 5 Jan 2026."
    assert cite(source, "IEEE", date).endswith("[Accessed: 5 Jan 2026].")
    assert cite(source, "Chicago", date) == "“Solar.” a.org. Accessed January 5, 2026. https://a.org/x."
    assert escape("a [b](c)\n# d") == "a \\[b\\](c) \\# d"


def test_key_choice(monkeypatch):
    config = load_config()
    assert get_language_model(config) is None
    monkeypatch.setenv("OPENAI_API_KEY", "your_key_here_optional")
    assert get_language_model(config) is None
    monkeypatch.setenv("OPENAI_API_KEY", "abc")
    assert get_language_model(config).provider == "OpenAI"
    monkeypatch.setenv("GROQ_API_KEY", "abc")
    assert get_language_model(config).provider == "Groq"


def test_next_model_when_one_is_busy():
    class Model:
        def __init__(self, name, answer):
            self.model_name, self.answer = name, answer

        def invoke(self, messages):
            if isinstance(self.answer, Exception):
                raise self.answer
            return type("Answer", (), {"content": self.answer})

    model = LanguageModel("Groq", [], "key")
    model.models = [Model("a", TimeoutError()), Model("b", " yes ")]
    assert model.ask("", "") == "yes"
    model.models = [Model("a", TimeoutError())]
    with pytest.raises(LLMError, match="did not answer"):
        model.ask("", "")

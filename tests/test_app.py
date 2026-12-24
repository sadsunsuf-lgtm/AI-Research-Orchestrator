from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from database.database import get_database


@pytest.fixture
def app():
    return AppTest.from_file(str(Path(__file__).parents[1] / "app.py"), default_timeout=30).run()


def press(app, label):
    next(button for button in app.button if button.label == label).click()
    app.run()
    assert not app.exception
    return app


def metric(app, label):
    return next(metric.value for metric in app.metric if metric.label == label)


def test_no_made_up_numbers_at_the_start(app):
    assert not app.exception and not app.metric


def test_research_and_analytics(app):
    press(app, "Solar power in Pakistan")
    press(app, "Start research")
    assert metric(app, "Sources") == "3" and metric(app, "Quality check") == "100 / 100"
    app.run()       # the history and analytics tabs show the finished run
    assert metric(app, "Research runs") == "1" and metric(app, "Sources read") == "3"


def test_empty_topic_and_no_sources(app):
    press(app, "Start research")
    assert "enter a topic" in app.error[0].value
    app.text_area[0].set_value("asdfgh zxcvbn")
    press(app, "Start research")
    assert "No sources" in app.warning[0].value and not app.metric


def test_account_keeps_the_history(app):
    press(app, "Solar power in Pakistan")
    press(app, "Start research")
    app.sidebar.text_input[2].set_value("a@example.com")
    app.sidebar.text_input[3].set_value("long password")
    press(app, "Register")
    runs = get_database().list_runs(1)
    assert [run["topic"] for run in runs] == ["Solar power in Pakistan"]
    press(app, "Delete from history")
    assert get_database().list_runs(1) == []
    press(app, "Log out")
    assert not app.metric

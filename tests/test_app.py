"""End-to-end tests of the Streamlit frontend, running the real app against the real API code."""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parent.parent / "app" / "dashboard.py")


@pytest.fixture
def app():
    at = AppTest.from_file(APP, default_timeout=90)
    at.run()
    return at


def metric(at, label):
    return next(m.value for m in at.metric if m.label == label)


def test_app_loads_without_errors(app):
    assert not app.exception
    assert [t.label for t in app.tabs] == ["Overview", "Priority countries", "What-if tool", "Country explorer"]


def test_overview_shows_headline_numbers(app):
    assert metric(app, "Median under-5 mortality, 2023") == "48.9"
    assert metric(app, "Countries at or above 90% DPT") == "15 of 30"


def test_what_if_tool_defaults_to_nigeria_at_90(app):
    assert metric(app, "Mortality now") == "116.8"
    assert metric(app, "Best estimate") == "75.2"
    assert metric(app, "Cautious estimate") == "99.1"


def test_what_if_tool_updates_when_the_target_changes(app):
    app.slider[0].set_value(100).run()
    assert not app.exception
    assert float(metric(app, "Best estimate")) < 75.2


def test_what_if_tool_explains_when_the_target_is_already_met(app):
    app.selectbox[1].select("Algeria").run()
    app.slider[0].set_value(50).run()
    assert not app.exception
    assert any("already at" in i.value for i in app.info)


def test_country_explorer_switches_country_and_indicator(app):
    app.selectbox[2].select("Ethiopia").run()
    app.radio[0].set_value("dpt").run()
    assert not app.exception

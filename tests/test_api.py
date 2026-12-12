"""End-to-end tests: real raw CSV -> cleaning -> analysis -> API responses."""
import pytest
from fastapi.testclient import TestClient

from app.api import app


@pytest.fixture(scope="module")
def client():
    return TestClient(app)


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok", "countries": 30, "data_year": 2023}


def test_countries_are_sorted_worst_first(client):
    rows = client.get("/countries").json()
    assert len(rows) == 30
    assert rows[0]["country_name"] == "Nigeria"
    values = [r["u5mr"] for r in rows]
    assert values == sorted(values, reverse=True)


def test_countries_filter_by_region_ignores_case(client):
    rows = client.get("/countries", params={"sub_region": "western africa"}).json()
    assert rows and {r["sub_region"] for r in rows} == {"Western Africa"}


def test_countries_filter_by_tier(client):
    rows = client.get("/countries", params={"tier": "Tier 1: act first"}).json()
    assert {r["country_name"] for r in rows} == {"Nigeria", "Chad", "South Sudan", "DR Congo", "Liberia"}


def test_missing_values_come_back_as_null_not_nan(client):
    rows = client.get("/countries").json()
    south_sudan = next(r for r in rows if r["country_code"] == "SSD")
    assert south_sudan["gdp_per_capita"] is None


def test_country_history(client):
    body = client.get("/countries/nga").json()
    assert body["country_name"] == "Nigeria"
    years = [h["year"] for h in body["history"]]
    assert years == list(range(2000, 2024))


def test_unknown_country_is_a_404(client):
    assert client.get("/countries/XXX").status_code == 404
    assert client.get("/scenario", params={"country": "XXX"}).status_code == 404


def test_priority_list(client):
    rows = client.get("/priority").json()
    assert len(rows) == 10
    assert all(r["u5mr"] > 50 and r["dpt"] < 90 for r in rows)


def test_scenario_for_nigeria_matches_the_report(client):
    r = client.get("/scenario", params={"country": "NGA", "target_dpt": 90}).json()
    assert r["points_to_target"] == 23.0
    assert r["lower_best_pct"] == pytest.approx(35.6, abs=0.1)
    assert r["lower_cautious_pct"] == pytest.approx(15.2, abs=0.1)
    assert r["u5mr_best"] < r["u5mr_cautious"] < r["u5mr_now"]


def test_scenario_defaults_to_90(client):
    assert client.get("/scenario", params={"country": "NGA"}).json()["target_dpt"] == 90


def test_scenario_rejects_targets_outside_0_to_100(client):
    assert client.get("/scenario", params={"country": "NGA", "target_dpt": 120}).status_code == 422
    assert client.get("/scenario", params={"country": "NGA", "target_dpt": -1}).status_code == 422


def test_scenario_for_country_already_above_target_changes_nothing(client):
    r = client.get("/scenario", params={"country": "DZA", "target_dpt": 50}).json()
    assert r["points_to_target"] == 0 and r["lower_best_pct"] == 0


def test_model_endpoint_matches_the_notebook(client):
    m = client.get("/model").json()
    assert m["n_countries"] == 28
    assert m["change_in_mortality_per_10_dpt_points_pct"] == pytest.approx(-17.4, abs=0.2)


def test_summary(client):
    s = client.get("/summary").json()
    assert s["countries"] == 30 and s["median_u5mr"] == 48.9

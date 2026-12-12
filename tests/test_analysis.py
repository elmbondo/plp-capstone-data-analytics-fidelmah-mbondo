"""Unit tests for the priority rule, the regression and the what-if estimate."""
import numpy as np
import pandas as pd
import pytest

from src import analysis


@pytest.mark.parametrize("u5mr, dpt, expected", [
    (116.8, 67, analysis.TIER_1),
    (75.1, 89, analysis.TIER_1),
    (75.0, 89, analysis.PRIORITY),        # exactly 75 is not above 75
    (60, 80, analysis.PRIORITY),
    (50.1, 89.9, analysis.PRIORITY),
    (50.0, 80, analysis.MONITOR),         # exactly 50 is not above 50
    (60, 90, analysis.LOOK_BEYOND),       # exactly 90 meets the benchmark
    (30, 70, analysis.MONITOR),
    (np.nan, 70, analysis.MONITOR),
    (80, np.nan, analysis.MONITOR),
])
def test_assign_tier(u5mr, dpt, expected):
    assert analysis.assign_tier(u5mr, dpt) == expected


def fake_model(b=-0.02, se=0.005, t=2.06):
    return {"coef": np.array([0.0, b, 0.0, 0.0]), "se": np.array([0, se, 0, 0]), "t_crit": t}


def test_what_if_changes_nothing_when_target_is_not_above_current():
    r = analysis.what_if(fake_model(), 50, 92, 90)
    assert r["points_to_target"] == 0
    assert r["lower_best_pct"] == 0 and r["u5mr_best"] == 50


def test_what_if_cautious_is_never_bigger_than_best():
    r = analysis.what_if(fake_model(), 100, 60, 90)
    assert 0 < r["lower_cautious_pct"] < r["lower_best_pct"]
    assert r["u5mr_best"] < r["u5mr_cautious"] < 100


def test_what_if_grows_with_the_target():
    low = analysis.what_if(fake_model(), 100, 60, 80)["lower_best_pct"]
    high = analysis.what_if(fake_model(), 100, 60, 95)["lower_best_pct"]
    assert high > low


def test_what_if_matches_the_formula_by_hand():
    r = analysis.what_if(fake_model(b=-0.02), 100, 60, 90)
    assert r["lower_best_pct"] == pytest.approx((1 - np.exp(-0.02 * 30)) * 100, abs=0.05)


def test_regression_recovers_known_coefficients():
    rng = np.random.default_rng(1)
    n = 200
    dpt = rng.uniform(40, 99, n)
    gdp = rng.uniform(500, 8000, n)
    govt = rng.uniform(0.3, 4, n)
    u5mr = np.exp(5 - 0.02 * dpt - 0.3 * np.log(gdp) + 0.01 * govt + rng.normal(0, 0.01, n))
    snap = pd.DataFrame({"u5mr": u5mr, "dpt": dpt, "gdp_per_capita": gdp, "govt_health_exp_gdp": govt})
    m = analysis.fit_regression(snap)
    assert m["coef"][1] == pytest.approx(-0.02, abs=0.001)
    assert m["coef"][2] == pytest.approx(-0.3, abs=0.02)
    assert m["n"] == n and m["r2"] > 0.99


def test_regression_drops_countries_with_missing_inputs():
    snap = pd.DataFrame({
        "u5mr": [50, 60, 70, 80, 90, 100, 110, 120],
        "dpt": [90, 80, 70, 60, 50, 45, 40, np.nan],
        "gdp_per_capita": [3000, 2000, 1500, 1000, np.nan, 800, 700, 600],
        "govt_health_exp_gdp": [2, 1.5, 1, 1.2, 0.8, 0.5, 0.6, 0.4]})
    assert analysis.fit_regression(snap)["n"] == 6


# --- checks against the real data, to make sure the app agrees with the notebooks ---
def test_real_snapshot_has_30_countries_in_2023(real_snap):
    assert len(real_snap) == 30 and (real_snap["year"] == 2023).all()


def test_real_priority_group_is_the_ten_countries_in_the_report(real_snap):
    expected = {"Nigeria", "Chad", "South Sudan", "DR Congo", "Liberia",
                "Cameroon", "Sudan", "Ethiopia", "Angola", "Djibouti"}
    got = set(real_snap.loc[real_snap["tier"].isin([analysis.TIER_1, analysis.PRIORITY]), "country_name"])
    assert got == expected


def test_real_look_beyond_group(real_snap):
    got = set(real_snap.loc[real_snap["tier"] == analysis.LOOK_BEYOND, "country_name"])
    assert got == {"Burkina Faso", "Togo"}


def test_real_regression_matches_the_notebook(real_snap):
    m = analysis.fit_regression(real_snap)
    assert m["n"] == 28
    assert m["coef"][1] == pytest.approx(-0.0192, abs=0.0002)
    assert m["p"][1] == pytest.approx(0.003, abs=0.001)
    assert m["r2"] == pytest.approx(0.605, abs=0.002)


def test_real_summary_numbers(real_snap, real_panel):
    s = analysis.summary(real_snap, real_panel)
    assert s["median_u5mr"] == 48.9
    assert s["countries_above_75"] == 6 and s["countries_at_or_below_25"] == 4
    assert s["countries_dpt_at_least_90"] == 15 and s["priority_countries"] == 10

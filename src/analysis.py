"""Shared analysis logic for the capstone.

The API, the Streamlit app and the tests all import from here, so the numbers
a user sees in the app are the same numbers the notebooks produce.
"""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from src.cleaning import clean_wdi, to_panel

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_RAW = ROOT / "data" / "raw" / "wdi_africa_health_2000_2023.csv"

LATEST_YEAR = 2023
TIER_1 = "Tier 1: act first"
PRIORITY = "Priority"
LOOK_BEYOND = "Look beyond immunisation"
MONITOR = "Monitor"


def load_panel(raw_path=None):
    """Read the raw World Bank file, clean it, and return (panel, log).

    The panel has one row per country and year with one column per indicator.
    """
    raw = pd.read_csv(raw_path or DEFAULT_RAW)
    tables, log = clean_wdi(raw)
    return to_panel(tables), log


def assign_tier(u5mr, dpt):
    """Put a country into a priority group from its mortality and DPT coverage.

    The thresholds are the ones used in the notebooks: 75 and 50 deaths per
    1,000 live births, and the 90 percent immunisation benchmark. A missing
    value never triggers a tier, so the country falls into Monitor.
    """
    if pd.isna(u5mr) or pd.isna(dpt):
        return MONITOR
    if u5mr > 75 and dpt < 90:
        return TIER_1
    if u5mr > 50 and dpt < 90:
        return PRIORITY
    if u5mr > 50 and dpt >= 90:
        return LOOK_BEYOND
    return MONITOR


def snapshot(panel, year=LATEST_YEAR):
    """One row per country for a single year, with its priority tier added."""
    snap = panel[panel["year"] == year].copy()
    snap["tier"] = [assign_tier(u, d) for u, d in zip(snap["u5mr"], snap["dpt"])]
    return snap.reset_index(drop=True)


def fit_regression(snap):
    """Regress log mortality on DPT, log GDP per capita and government health spending.

    Returns the coefficients, standard errors, p-values, R squared and the
    degrees of freedom. Countries with any missing input are left out.
    """
    d = snap[["u5mr", "dpt", "gdp_per_capita", "govt_health_exp_gdp"]].dropna()
    X = np.column_stack([np.ones(len(d)), d["dpt"], np.log(d["gdp_per_capita"]), d["govt_health_exp_gdp"]])
    y = np.log(d["u5mr"].to_numpy())
    b, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ b
    dof = len(y) - X.shape[1]
    sigma2 = resid @ resid / dof
    se = np.sqrt(np.diag(sigma2 * np.linalg.inv(X.T @ X)))
    p = 2 * stats.t.sf(np.abs(b / se), dof)
    r2 = 1 - resid @ resid / ((y - y.mean()) @ (y - y.mean()))
    return {
        "names": ["intercept", "dpt", "log_gdp_per_capita", "govt_health_exp_gdp"],
        "coef": b, "se": se, "p": p, "r2": float(r2), "dof": int(dof), "n": int(len(y)),
        "t_crit": float(stats.t.ppf(0.975, dof)),
    }


def what_if(model, u5mr_now, dpt_now, target_dpt):
    """Estimate the change in mortality if DPT coverage rose to a target.

    The best estimate uses the fitted DPT coefficient. The cautious estimate
    uses the end of the 95 percent interval that sits closest to zero, so it
    never overstates the effect. A target at or below today's coverage
    changes nothing. This is an association from a cross-country model, not
    a forecast.
    """
    b_dpt, se_dpt, t_crit = model["coef"][1], model["se"][1], model["t_crit"]
    gap = max(float(target_dpt) - float(dpt_now), 0.0)
    best_pct = (1 - np.exp(b_dpt * gap)) * 100
    cautious_pct = (1 - np.exp((b_dpt + t_crit * se_dpt) * gap)) * 100
    return {
        "points_to_target": round(gap, 1),
        "lower_best_pct": round(float(best_pct), 1),
        "lower_cautious_pct": round(float(cautious_pct), 1),
        "u5mr_best": round(float(u5mr_now * (1 - best_pct / 100)), 1),
        "u5mr_cautious": round(float(u5mr_now * (1 - cautious_pct / 100)), 1),
    }


def summary(snap, panel):
    """The headline numbers shown at the top of the app."""
    y2000 = panel[panel["year"] == 2000].set_index("country_code")["u5mr"]
    now = snap.set_index("country_code")["u5mr"]
    change = (now / y2000.reindex(now.index) - 1) * 100
    return {
        "year": int(snap["year"].iloc[0]),
        "countries": int(len(snap)),
        "median_u5mr": round(float(snap["u5mr"].median()), 1),
        "median_change_since_2000_pct": round(float(change.median()), 0),
        "median_dpt": round(float(snap["dpt"].median()), 1),
        "countries_at_or_below_25": int((snap["u5mr"] <= 25).sum()),
        "countries_above_75": int((snap["u5mr"] > 75).sum()),
        "countries_dpt_at_least_90": int((snap["dpt"] >= 90).sum()),
        "priority_countries": int(snap["tier"].isin([TIER_1, PRIORITY]).sum()),
    }

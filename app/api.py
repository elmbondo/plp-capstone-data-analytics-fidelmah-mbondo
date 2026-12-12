"""Backend API for the child survival project.

Run it locally with:  uvicorn app.api:app --reload
Interactive docs are served at /docs.
"""
import os
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src import analysis  # noqa: E402

app = FastAPI(
    title="Child Survival in Africa API",
    description="World Bank indicators for 30 African countries, with a what-if tool for immunisation coverage.",
    version="1.0.0",
)

# --- the Streamlit app runs on a different address, so allow it to call this API ---
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["GET"], allow_headers=["*"])


@lru_cache(maxsize=1)
def get_data():
    # --- clean the raw file once, then keep the result in memory for every request ---
    panel, log = analysis.load_panel(os.environ.get("DATA_PATH"))
    snap = analysis.snapshot(panel)
    model = analysis.fit_regression(snap)
    return panel, snap, model, log


def clean_records(df):
    # --- JSON cannot hold NaN, so missing values go out as null ---
    return df.astype(object).where(df.notna(), None).to_dict(orient="records")


COUNTRY_COLUMNS = ["country_code", "country_name", "iso2", "sub_region", "u5mr", "dpt", "measles",
                   "govt_health_exp_gdp", "gdp_per_capita", "population", "tier"]


@app.get("/health")
def health():
    """Quick check that the service is up and the data loaded."""
    panel, snap, _, _ = get_data()
    return {"status": "ok", "countries": int(len(snap)), "data_year": analysis.LATEST_YEAR}


@app.get("/summary")
def get_summary():
    """Headline numbers for the latest year."""
    panel, snap, _, _ = get_data()
    return analysis.summary(snap, panel)


@app.get("/countries")
def list_countries(sub_region: str | None = None, tier: str | None = None):
    """Latest-year snapshot, highest mortality first. Optionally filter by sub-region or tier."""
    _, snap, _, _ = get_data()
    out = snap
    if sub_region:
        out = out[out["sub_region"].str.lower() == sub_region.lower()]
    if tier:
        out = out[out["tier"].str.lower() == tier.lower()]
    out = out.sort_values("u5mr", ascending=False)
    return clean_records(out[COUNTRY_COLUMNS])


@app.get("/countries/{code}")
def country_history(code: str):
    """Year-by-year indicators for one country, using its three-letter World Bank code."""
    panel, _, _, _ = get_data()
    rows = panel[panel["country_code"] == code.upper()]
    if rows.empty:
        raise HTTPException(status_code=404, detail=f"No country with code {code.upper()}")
    keep = ["year", "u5mr", "dpt", "measles", "govt_health_exp_gdp", "gdp_per_capita", "life_expectancy"]
    return {"country_code": code.upper(), "country_name": rows["country_name"].iloc[0],
            "history": clean_records(rows[keep])}


@app.get("/priority")
def priority_list():
    """Countries with mortality above 50 and DPT below 90 percent, worst first."""
    _, snap, _, _ = get_data()
    out = snap[snap["tier"].isin([analysis.TIER_1, analysis.PRIORITY])].sort_values("u5mr", ascending=False)
    return clean_records(out[COUNTRY_COLUMNS])


@app.get("/model")
def model_summary():
    """The regression behind the what-if tool, so the numbers can be checked."""
    _, _, model, _ = get_data()
    per10 = float((np.exp(10 * model["coef"][1]) - 1) * 100)
    return {
        "n_countries": model["n"], "r_squared": round(model["r2"], 3),
        "dpt_coefficient": round(float(model["coef"][1]), 4),
        "dpt_p_value": round(float(model["p"][1]), 4),
        "change_in_mortality_per_10_dpt_points_pct": round(per10, 1),
        "note": "Association across countries, not proof of cause.",
    }


@app.get("/scenario")
def scenario(country: str, target_dpt: float = Query(90, ge=0, le=100)):
    """What-if: estimated mortality if DPT coverage rose to target_dpt (the advanced feature)."""
    _, snap, model, _ = get_data()
    row = snap[snap["country_code"] == country.upper()]
    if row.empty:
        raise HTTPException(status_code=404, detail=f"No country with code {country.upper()}")
    r = row.iloc[0]
    if np.isnan(r["dpt"]) or np.isnan(r["u5mr"]):
        raise HTTPException(status_code=422, detail="This country has no DPT or mortality value for 2023")
    result = analysis.what_if(model, r["u5mr"], r["dpt"], target_dpt)
    return {"country_code": r["country_code"], "country_name": r["country_name"],
            "u5mr_now": round(float(r["u5mr"]), 1), "dpt_now": float(r["dpt"]),
            "target_dpt": target_dpt, **result,
            "caveat": "Upper-bound illustration from a cross-country model, not a forecast."}

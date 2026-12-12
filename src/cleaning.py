"""Cleaning pipeline for the World Bank health indicators extract.

Usage in a notebook:

    from src.cleaning import clean_wdi
    tables, log = clean_wdi(raw)

`raw` is the DataFrame exactly as read from the World Bank CSV.
"""

import numpy as np
import pandas as pd

# ------------------------------------------------------------
# The ten indicators: code -> (short name, full name, unit)
# ------------------------------------------------------------
INDICATORS = {
    "SH.DYN.MORT": ("u5mr", "Under-5 mortality rate", "per 1,000 live births"),
    "SH.IMM.IDPT": ("dpt", "DPT immunisation coverage", "% of children aged 12-23 months"),
    "SH.IMM.MEAS": ("measles", "Measles immunisation coverage", "% of children aged 12-23 months"),
    "SH.XPD.CHEX.GD.ZS": ("health_exp_gdp", "Current health expenditure", "% of GDP"),
    "SH.XPD.GHED.GD.ZS": ("govt_health_exp_gdp", "Government health expenditure", "% of GDP"),
    "SH.MED.PHYS.ZS": ("physicians", "Physicians", "per 1,000 people"),
    "SH.STA.BRTC.ZS": ("skilled_births", "Births attended by skilled health staff", "% of births"),
    "SP.DYN.LE00.IN": ("life_expectancy", "Life expectancy at birth", "years"),
    "NY.GDP.PCAP.CD": ("gdp_per_capita", "GDP per capita", "current US$"),
    "SP.POP.TOTL": ("population", "Total population", "people"),
}
SHORT = {code: v[0] for code, v in INDICATORS.items()}

# values outside these limits cannot be true, so they would be set to missing
VALID_RANGE = {
    "u5mr": (0, 1000), "dpt": (0, 100), "measles": (0, 100), "skilled_births": (0, 100),
    "health_exp_gdp": (0, 30), "govt_health_exp_gdp": (0, 30), "physicians": (0, 10),
    "life_expectancy": (20, 90), "gdp_per_capita": (1, 200000), "population": (1, 2e9),
}

# a year-on-year move bigger than this is flagged (kept, never deleted)
JUMP_RULE = {
    "dpt": ("points", 15), "measles": ("points", 15), "skilled_births": ("points", 15),
    "u5mr": ("percent", 10), "life_expectancy": ("years", 3), "population": ("percent", 8),
    "gdp_per_capita": ("percent", 40),
}

# World Bank names that are awkward in charts
SHORT_NAMES = {"Congo, Dem. Rep.": "DR Congo", "Congo, Rep.": "Congo", "Egypt, Arab Rep.": "Egypt"}

# sub-region (UN geoscheme, M49) and ISO 2-letter code for each country in the extract
COUNTRY_LOOKUP = {
    "DZA": ("DZ", "Northern Africa"), "EGY": ("EG", "Northern Africa"), "MAR": ("MA", "Northern Africa"),
    "SDN": ("SD", "Northern Africa"), "TUN": ("TN", "Northern Africa"),
    "BDI": ("BI", "Eastern Africa"), "DJI": ("DJ", "Eastern Africa"), "ERI": ("ER", "Eastern Africa"),
    "ETH": ("ET", "Eastern Africa"), "KEN": ("KE", "Eastern Africa"), "MWI": ("MW", "Eastern Africa"),
    "RWA": ("RW", "Eastern Africa"), "SSD": ("SS", "Eastern Africa"), "TZA": ("TZ", "Eastern Africa"),
    "UGA": ("UG", "Eastern Africa"), "ZMB": ("ZM", "Eastern Africa"),
    "AGO": ("AO", "Middle Africa"), "CMR": ("CM", "Middle Africa"), "TCD": ("TD", "Middle Africa"),
    "COD": ("CD", "Middle Africa"), "COG": ("CG", "Middle Africa"), "GAB": ("GA", "Middle Africa"),
    "BWA": ("BW", "Southern Africa"), "ZAF": ("ZA", "Southern Africa"),
    "BFA": ("BF", "Western Africa"), "GHA": ("GH", "Western Africa"), "LBR": ("LR", "Western Africa"),
    "NGA": ("NG", "Western Africa"), "SEN": ("SN", "Western Africa"), "TGO": ("TG", "Western Africa"),
}


def clean_wdi(raw):
    """Clean the World Bank extract and split it into three related tables.

    The raw data is never changed. The function works on a copy and applies
    these rules in order:
      1. drop the blank and footer rows at the bottom of the file
      2. turn the wide year columns into one row per country, indicator and year
      3. convert the ".." placeholders to real missing values (not filled in)
      4. remove repeated country, indicator and year rows
      5. tidy country names and attach the sub-region lookup
      6. set impossible values to missing (outside the valid range)
      7. flag, but keep, suspiciously large year-on-year jumps
      8. report how up to date each indicator is

    Returns (tables, log). tables is a dict with the DataFrames
    countries, indicators and observations. log is a list of plain-English messages.
    """
    log = []
    df = raw.copy()
    log.append(f"Start: {len(df)} rows, {df.shape[1]} columns")

    # -- 1. Footer and blank rows --
    before = len(df)
    df = df[df["Country Code"].notna() & df["Series Code"].notna()].copy()
    log.append(f"Dropped {before - len(df)} blank or footer rows")

    # -- 2. Wide to long --
    year_cols = [c for c in df.columns if "[YR" in c]
    long = df.melt(id_vars=["Country Name", "Country Code", "Series Name", "Series Code"],
                   value_vars=year_cols, var_name="year_label", value_name="value")
    long["year"] = long["year_label"].str[:4].astype(int)
    log.append(f"Reshaped to long format: {len(long)} rows ({len(year_cols)} years)")

    # -- 3. Placeholders to real missing values --
    text = long["value"].astype(str).str.strip()
    long["value"] = pd.to_numeric(text.replace({"..": np.nan, "": np.nan, "nan": np.nan}), errors="coerce")
    n_missing = int(long["value"].isna().sum())
    log.append(f"Missing values: {n_missing} of {len(long)} ({n_missing / len(long):.1%}), left missing and not filled in")

    # -- 4. Uniqueness --
    before = len(long)
    long = long.drop_duplicates(subset=["Country Code", "Series Code", "year"]).copy()
    log.append(f"Removed {before - len(long)} repeated country-indicator-year rows")

    # -- 5. Consistency: names, codes and lookup --
    long["Country Code"] = long["Country Code"].str.strip().str.upper()
    unknown = sorted(set(long["Country Code"]) - set(COUNTRY_LOOKUP))
    log.append(f"Country codes missing from the sub-region lookup: {unknown if unknown else 'none'}")
    unknown_series = sorted(set(long["Series Code"]) - set(INDICATORS))
    log.append(f"Indicator codes not recognised: {unknown_series if unknown_series else 'none'}")

    countries = (long[["Country Code", "Country Name"]].drop_duplicates()
                 .rename(columns={"Country Code": "country_code", "Country Name": "wb_name"}))
    countries["country_name"] = countries["wb_name"].replace(SHORT_NAMES)
    countries["iso2"] = countries["country_code"].map(lambda c: COUNTRY_LOOKUP.get(c, (None, None))[0])
    countries["sub_region"] = countries["country_code"].map(lambda c: COUNTRY_LOOKUP.get(c, (None, None))[1])
    countries = countries.drop(columns="wb_name").sort_values("country_name").reset_index(drop=True)

    indicators = pd.DataFrame(
        [(code, v[0], v[1], v[2]) for code, v in INDICATORS.items()],
        columns=["indicator_code", "short_name", "indicator_name", "unit"])

    obs = long.rename(columns={"Country Code": "country_code", "Series Code": "indicator_code"})
    obs = obs[["country_code", "indicator_code", "year", "value"]].sort_values(
        ["country_code", "indicator_code", "year"]).reset_index(drop=True)
    obs["short"] = obs["indicator_code"].map(SHORT)

    # -- 6. Validity: impossible values become missing --
    bad_total = 0
    for short, (low, high) in VALID_RANGE.items():
        mask = (obs["short"] == short) & obs["value"].notna() & ~obs["value"].between(low, high)
        bad_total += int(mask.sum())
        obs.loc[mask, "value"] = np.nan
    log.append(f"Values outside the valid range set to missing: {bad_total}")

    # -- 7. Accuracy: flag big year-on-year jumps (kept in the data) --
    obs["jump_flag"] = False
    for short, (kind, limit) in JUMP_RULE.items():
        part = obs[obs["short"] == short].sort_values(["country_code", "year"])
        prev = part.groupby("country_code")["value"].shift(1)
        gap_ok = part.groupby("country_code")["year"].diff() == 1
        change = (part["value"] / prev - 1) * 100 if kind == "percent" else part["value"] - prev
        flagged = gap_ok & (change.abs() > limit)
        obs.loc[part.index[flagged], "jump_flag"] = True
    log.append(f"Flagged {int(obs['jump_flag'].sum())} large year-on-year jumps (kept, never deleted)")

    # -- 8. Timeliness --
    latest = obs.dropna(subset=["value"]).groupby("short")["year"].max()
    stale = sorted(latest[latest < obs["year"].max()].index)
    log.append(f"Latest year in the data: {obs['year'].max()}; indicators with no value in that year: {stale if stale else 'none'}")

    obs = obs.drop(columns="short")
    log.append(f"Finish: {len(obs)} observations, {obs['country_code'].nunique()} countries, {obs['indicator_code'].nunique()} indicators")
    return {"countries": countries, "indicators": indicators, "observations": obs}, log


def to_panel(tables):
    """One row per country and year, one column per indicator (short names).

    A convenience view for charts and statistics. Missing values stay missing.
    """
    obs = tables["observations"].merge(tables["indicators"][["indicator_code", "short_name"]], on="indicator_code")
    panel = obs.pivot_table(index=["country_code", "year"], columns="short_name", values="value", aggfunc="first")
    panel.columns.name = None
    panel = panel.reset_index().merge(tables["countries"], on="country_code", how="left")
    cols = ["country_code", "country_name", "iso2", "sub_region", "year"] + [v[0] for v in INDICATORS.values()]
    # --- reindex so an indicator with no rows still shows up as an empty column ---
    return panel.reindex(columns=cols).sort_values(["country_name", "year"]).reset_index(drop=True)

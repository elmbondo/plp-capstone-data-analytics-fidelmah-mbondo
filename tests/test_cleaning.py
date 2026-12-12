"""Unit tests for src/cleaning.py, the riskiest step because every number depends on it."""
import numpy as np
import pandas as pd

from src.cleaning import clean_wdi, to_panel
from tests.conftest import make_raw


def value(tables, country, indicator, year):
    obs = tables["observations"]
    hit = obs[(obs["country_code"] == country) & (obs["indicator_code"] == indicator) & (obs["year"] == year)]
    return hit["value"].iloc[0]


def test_dotdot_placeholder_becomes_missing_and_is_not_filled(raw_small):
    tables, _ = clean_wdi(raw_small)
    assert np.isnan(value(tables, "KEN", "SH.IMM.IDPT", 2002))


def test_real_values_survive_the_reshape(raw_small):
    tables, _ = clean_wdi(raw_small)
    assert value(tables, "KEN", "SH.DYN.MORT", 2003) == 80.0
    assert value(tables, "NGA", "SH.IMM.IDPT", 2000) == 60.0


def test_footer_rows_are_dropped():
    raw = make_raw([("Kenya", "KEN", "SH.DYN.MORT", [95, 90, 85, 80])])
    footer = make_raw([("Data from database: WDI", None, None, [None] * 4)])
    footer["Series Code"] = None
    tables, log = clean_wdi(pd.concat([raw, footer], ignore_index=True))
    assert tables["countries"]["country_code"].tolist() == ["KEN"]
    assert any("Dropped 1 blank or footer rows" in line for line in log)


def test_repeated_rows_are_removed():
    row = ("Kenya", "KEN", "SH.DYN.MORT", [95, 90, 85, 80])
    tables, log = clean_wdi(make_raw([row, row]))
    assert len(tables["observations"]) == 4
    assert any("Removed 4 repeated" in line for line in log)


def test_impossible_values_are_set_to_missing():
    raw = make_raw([("Kenya", "KEN", "SH.IMM.IDPT", [150, 90, 91, 92]),
                    ("Kenya", "KEN", "SH.DYN.MORT", [-5, 90, 85, 80])])
    tables, _ = clean_wdi(raw)
    assert np.isnan(value(tables, "KEN", "SH.IMM.IDPT", 2000))
    assert np.isnan(value(tables, "KEN", "SH.DYN.MORT", 2000))
    assert value(tables, "KEN", "SH.IMM.IDPT", 2001) == 90


def test_big_jump_is_flagged_but_the_value_is_kept():
    raw = make_raw([("Kenya", "KEN", "SH.IMM.IDPT", [90, 88, 50, 52])])
    tables, _ = clean_wdi(raw)
    obs = tables["observations"].set_index("year")
    assert bool(obs.loc[2002, "jump_flag"]) is True
    assert obs.loc[2002, "value"] == 50
    assert not obs.loc[[2000, 2001, 2003], "jump_flag"].any()


def test_a_gap_in_the_years_does_not_create_a_false_jump():
    raw = make_raw([("Kenya", "KEN", "SH.IMM.IDPT", [90, "..", 40, 41])])
    tables, _ = clean_wdi(raw)
    assert not tables["observations"]["jump_flag"].any()


def test_the_raw_table_is_never_changed(raw_small):
    before = raw_small.copy(deep=True)
    clean_wdi(raw_small)
    pd.testing.assert_frame_equal(raw_small, before)


def test_unknown_country_code_is_reported_in_the_log():
    raw = make_raw([("Atlantis", "ZZZ", "SH.DYN.MORT", [10, 9, 8, 7])])
    _, log = clean_wdi(raw)
    assert any("ZZZ" in line for line in log)


def test_panel_has_one_row_per_country_and_year(raw_small):
    tables, _ = clean_wdi(raw_small)
    panel = to_panel(tables)
    assert len(panel) == 8
    assert panel.duplicated(["country_code", "year"]).sum() == 0
    assert {"u5mr", "dpt", "sub_region", "iso2"} <= set(panel.columns)


def test_subregion_is_attached(raw_small):
    tables, _ = clean_wdi(raw_small)
    regions = tables["countries"].set_index("country_code")["sub_region"]
    assert regions["KEN"] == "Eastern Africa"
    assert regions["NGA"] == "Western Africa"

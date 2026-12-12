"""End-to-end test of the data pipeline: raw CSV -> cleaning -> SQLite -> SQL answers."""
import sqlite3
from pathlib import Path

import pandas as pd
import pytest

from src.analysis import DEFAULT_RAW
from src.cleaning import clean_wdi, to_panel

ROOT = Path(__file__).resolve().parent.parent

DDL = """
PRAGMA foreign_keys = ON;
CREATE TABLE countries (country_code TEXT PRIMARY KEY, country_name TEXT NOT NULL, iso2 TEXT, sub_region TEXT);
CREATE TABLE indicators (indicator_code TEXT PRIMARY KEY, short_name TEXT NOT NULL, indicator_name TEXT, unit TEXT);
CREATE TABLE observations (
    country_code TEXT NOT NULL REFERENCES countries(country_code),
    indicator_code TEXT NOT NULL REFERENCES indicators(indicator_code),
    year INTEGER NOT NULL, value REAL, jump_flag INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (country_code, indicator_code, year));
"""


@pytest.fixture(scope="module")
def cleaned():
    raw = pd.read_csv(DEFAULT_RAW)
    return clean_wdi(raw)


@pytest.fixture(scope="module")
def conn(cleaned):
    tables, _ = cleaned
    c = sqlite3.connect(":memory:")
    c.executescript(DDL)
    for name in ["countries", "indicators"]:
        tables[name].to_sql(name, c, if_exists="append", index=False)
    obs = tables["observations"].copy()
    obs["jump_flag"] = obs["jump_flag"].astype(int)
    obs.to_sql("observations", c, if_exists="append", index=False)
    yield c
    c.close()


def test_cleaning_the_real_file_gives_the_documented_shape(cleaned):
    tables, log = cleaned
    assert len(tables["countries"]) == 30 and len(tables["indicators"]) == 10
    assert len(tables["observations"]) == 7200
    assert any("1005 of 7200" in line for line in log)


def test_no_orphan_rows_after_loading(conn):
    assert conn.execute("PRAGMA foreign_key_check").fetchall() == []


def test_missing_values_are_stored_as_null(conn):
    nulls = conn.execute("SELECT COUNT(*) FROM observations WHERE value IS NULL").fetchone()[0]
    assert nulls == 1005


def test_primary_key_blocks_duplicates(conn):
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO observations (country_code, indicator_code, year, value) VALUES ('NGA', 'SH.DYN.MORT', 2023, 1)")


def test_sql_priority_query_agrees_with_pandas(conn, cleaned):
    blocks = [b.strip() for b in (ROOT / "sql" / "queries.sql").read_text().split(";\n") if b.strip()]
    conn.execute("DROP VIEW IF EXISTS panel")
    conn.execute(next(b for b in blocks if b.lstrip().startswith("CREATE VIEW panel")))
    q6 = next(b for b in blocks if "Q6." in b)
    sql_names = set(pd.read_sql(q6, conn)["country_name"])
    panel = to_panel(cleaned[0])
    now = panel[panel["year"] == 2023]
    pandas_names = set(now.loc[(now["u5mr"] > 50) & (now["dpt"] < 90), "country_name"])
    assert sql_names == pandas_names and len(sql_names) == 10

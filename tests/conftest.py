import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

YEARS = [2000, 2001, 2002, 2003]


def make_raw(rows):
    """Build a tiny table in the same shape as the World Bank download.

    Each row is (country name, country code, series code, [four yearly values]).
    """
    data = []
    for name, code, series, values in rows:
        row = {"Country Name": name, "Country Code": code, "Series Name": series, "Series Code": series}
        for year, value in zip(YEARS, values):
            row[f"{year} [YR{year}]"] = value
        data.append(row)
    return pd.DataFrame(data)


@pytest.fixture
def raw_small():
    return make_raw([
        ("Kenya", "KEN", "SH.IMM.IDPT", [80, 82, "..", 85]),
        ("Kenya", "KEN", "SH.DYN.MORT", [95.0, 90.0, 85.0, 80.0]),
        ("Nigeria", "NGA", "SH.IMM.IDPT", [60, 61, 62, 63]),
    ])


@pytest.fixture(scope="session")
def real_panel():
    from src.analysis import load_panel
    panel, _ = load_panel()
    return panel


@pytest.fixture(scope="session")
def real_snap(real_panel):
    from src.analysis import snapshot
    return snapshot(real_panel)

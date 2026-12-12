"""Streamlit frontend for the child survival project.

Run it locally with:  streamlit run app/dashboard.py
It talks to the backend API. Set API_URL (an environment variable or a
Streamlit secret) to use a deployed backend. With no API_URL it runs the same
API inside this process, so it still works on a laptop with nothing else running.
"""
import os
import sys
from pathlib import Path

import altair as alt
import pandas as pd
import requests
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

RED, GREY, DARK = "#8E0000", "#C7C9D1", "#333333"
SOURCE = "Source: World Bank, World Development Indicators (CC BY-4.0), accessed 7 Dec 2026"

st.set_page_config(page_title="Child Survival in Africa", layout="wide")


def api_url():
    # --- a deployed backend wins; otherwise fall back to running the API in-process ---
    url = os.environ.get("API_URL", "")
    if not url:
        try:
            url = st.secrets.get("API_URL", "")
        except Exception:
            url = ""
    return url.rstrip("/")


@st.cache_resource
def local_client():
    from fastapi.testclient import TestClient
    from app.api import app
    return TestClient(app)


@st.cache_data(ttl=600, show_spinner=False)
def call_api(path, params=None):
    url = api_url()
    if url:
        r = requests.get(f"{url}{path}", params=params, timeout=30)
    else:
        r = local_client().get(path, params=params)
    if r.status_code != 200:
        return {"error": r.json().get("detail", "Request failed"), "status": r.status_code}
    return r.json()


def fail_if_error(data):
    if isinstance(data, dict) and "error" in data:
        st.error(data["error"])
        st.stop()
    return data


st.title("Child survival in Africa: where to act first")
st.caption("30 African countries, 2000 to 2023. Under-5 mortality is deaths before age 5 per 1,000 live births. "
           "DPT is the share of children aged 12 to 23 months who received the vaccine.")

with st.sidebar:
    st.header("About")
    st.write("Built for the PLP Data Analytics capstone by Fidelmah Mbondo.")
    st.write("Findings are associations across countries, not proof of cause.")
    st.caption("Backend: " + (api_url() or "built-in (same process)"))
    st.caption(SOURCE)

summary = fail_if_error(call_api("/summary"))
countries = pd.DataFrame(fail_if_error(call_api("/countries")))

tab_overview, tab_priority, tab_whatif, tab_country = st.tabs(
    ["Overview", "Priority countries", "What-if tool", "Country explorer"])

# --- tab 1: the headline numbers and the worst-off countries ---
with tab_overview:
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Median under-5 mortality, 2023", f"{summary['median_u5mr']}")
    c2.metric("Change since 2000", f"{summary['median_change_since_2000_pct']:.0f}%")
    c3.metric("Median DPT coverage", f"{summary['median_dpt']}%")
    c4.metric("Countries at or above 90% DPT", f"{summary['countries_dpt_at_least_90']} of {summary['countries']}")

    regions = ["All"] + sorted(countries["sub_region"].dropna().unique())
    chosen = st.selectbox("Sub-region", regions)
    view = countries if chosen == "All" else countries[countries["sub_region"] == chosen]
    top = view.sort_values("u5mr", ascending=False).head(10)
    chart = (alt.Chart(top).mark_bar(color=RED)
             .encode(x=alt.X("u5mr:Q", title="Deaths under 5 per 1,000 live births, 2023"),
                     y=alt.Y("country_name:N", sort="-x", title=None),
                     tooltip=["country_name", "u5mr", "dpt", "tier"])
             .properties(title="Countries with the highest child mortality", height=320))
    st.altair_chart(chart, width="stretch")
    st.caption(SOURCE)

# --- tab 2: the countries to act on first ---
with tab_priority:
    st.write("Priority means mortality above 50 and DPT coverage below 90%. Tier 1 means mortality above 75.")
    pri = pd.DataFrame(fail_if_error(call_api("/priority")))
    show = pri[["country_name", "sub_region", "u5mr", "dpt", "population", "tier"]].rename(columns={
        "country_name": "Country", "sub_region": "Sub-region", "u5mr": "Under-5 mortality",
        "dpt": "DPT %", "population": "Population", "tier": "Group"})
    st.dataframe(show, hide_index=True, width="stretch")
    st.download_button("Download this table as CSV", show.to_csv(index=False), "priority_countries.csv", "text/csv")

# --- tab 3: the advanced feature, a what-if tool ---
with tab_whatif:
    st.subheader("What if DPT coverage rose?")
    st.write("Pick a country and a target. The tool estimates how much lower mortality could be, using the "
             "regression behind this project. The cautious figure uses the end of the 95% interval closest to zero.")
    names = countries.sort_values("country_name")
    label = st.selectbox("Country", names["country_name"],
                         index=int(list(names["country_name"]).index("Nigeria")) if "Nigeria" in set(names["country_name"]) else 0)
    code = names.loc[names["country_name"] == label, "country_code"].iloc[0]
    target = st.slider("Target DPT coverage (%)", 0, 100, 90)
    result = call_api("/scenario", {"country": code, "target_dpt": target})
    if "error" in result:
        st.warning(result["error"])
    else:
        if result["points_to_target"] == 0:
            st.info(f"{label} is already at {result['dpt_now']:.0f}% DPT, so a target of {target}% changes nothing.")
        a, b, c = st.columns(3)
        a.metric("Mortality now", result["u5mr_now"])
        b.metric("Best estimate", result["u5mr_best"], f"-{result['lower_best_pct']}%", delta_color="inverse")
        c.metric("Cautious estimate", result["u5mr_cautious"], f"-{result['lower_cautious_pct']}%", delta_color="inverse")
        bars = pd.DataFrame({"Case": ["Now", "Cautious", "Best"],
                             "Deaths per 1,000": [result["u5mr_now"], result["u5mr_cautious"], result["u5mr_best"]]})
        st.altair_chart(alt.Chart(bars).mark_bar().encode(
            x=alt.X("Case:N", sort=["Now", "Cautious", "Best"], title=None),
            y=alt.Y("Deaths per 1,000:Q"),
            color=alt.Color("Case:N", scale=alt.Scale(domain=["Now", "Cautious", "Best"], range=[GREY, "#C77070", RED]), legend=None),
        ).properties(height=260), width="stretch")
        st.caption(result["caveat"])

# --- tab 4: one country over time ---
with tab_country:
    pick = st.selectbox("Country", names["country_name"], key="explore",
                        index=int(list(names["country_name"]).index("Kenya")) if "Kenya" in set(names["country_name"]) else 0)
    pick_code = names.loc[names["country_name"] == pick, "country_code"].iloc[0]
    hist = fail_if_error(call_api(f"/countries/{pick_code}"))
    h = pd.DataFrame(hist["history"])
    metric = st.radio("Indicator", ["u5mr", "dpt", "measles"], horizontal=True,
                      format_func=lambda m: {"u5mr": "Under-5 mortality", "dpt": "DPT coverage %", "measles": "Measles coverage %"}[m])
    line = alt.Chart(h.dropna(subset=[metric])).mark_line(color=RED, point=True).encode(
        x=alt.X("year:O", title="Year"), y=alt.Y(f"{metric}:Q", title=None), tooltip=["year", metric]
    ).properties(height=320)
    st.altair_chart(line, width="stretch")
    st.caption(SOURCE)

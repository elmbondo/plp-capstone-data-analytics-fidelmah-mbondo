# Where to Act First on Child Survival in Africa

PLP Data Analytics Capstone, solo project. An end-to-end analysis of World Bank data for 30 African countries (2000 to 2023), with a public API, a web app and a test suite on top of the analysis.

[![tests](https://github.com/elmbondo/plp-capstone-data-analytics-fidelmah-mbondo/actions/workflows/tests.yml/badge.svg)](https://github.com/elmbondo/plp-capstone-data-analytics-fidelmah-mbondo/actions)

## Live links

| What | Link |
|---|---|
| Web app (frontend) | **https://child-survival-africa.streamlit.app/** |
| API (backend) | **https://child-survival-africa-api.onrender.com** (interactive docs at `/docs`) |
| Looker Studio dashboard | https://datastudio.google.com/reporting/9f79e4a5-4f46-4e9f-9241-c26a40822ffd |

## Business problem

A health funder can back only a few countries in the next round. Child mortality has fallen but progress is uneven. **Which countries should come first, and is routine immunisation the right lever?**

## Key findings

- Median under-5 mortality fell 56% since 2000 (128.5 to 48.9 per 1,000), but only 4 of 30 countries meet the target of 25.
- Six countries are still above 75 (Nigeria, Chad, South Sudan, DR Congo, Liberia, Burkina Faso), holding 32% of the population.
- Median DPT coverage has been flat at 89.5% since 2019, and only 15 of 30 countries meet the 90% benchmark.
- Countries at or above 90% DPT have lower mortality (median 38.2 against 51.5, Mann-Whitney p = 0.006). With income and spending held fixed, +10 DPT points goes with about 17% lower mortality (95% CI 7% to 27%).
- **Recommendation:** lead with immunisation in Nigeria, Chad, South Sudan, DR Congo and Liberia (about 370 million people). Verify Sudan's 2023 figure first, and look beyond vaccines in Burkina Faso and Togo.
- These are associations across 30 countries, not proof of cause.

## Features

- **Data pipeline:** a reusable cleaning function (`src/cleaning.py`) that reshapes the World Bank file, keeps missing values missing, flags suspicious jumps and returns a plain-English cleaning log.
- **Analysis notebooks:** six-dimension data audit, exploratory analysis, SQL queries, a KPI scorecard and statistical tests.
- **REST API (backend):** country snapshots, yearly history, the priority list, model summary and the what-if endpoint, with interactive docs.
- **Web app (frontend):** overview with sub-region filter, priority table with CSV download, country explorer.
- **Advanced feature, the what-if tool:** pick a country and a target DPT coverage and get the estimated change in child mortality, with a best and a cautious estimate taken from the regression.
- **Reports:** executive summary, one-page visual report, slides and a filterable Excel workbook for stakeholders.
- **Test suite:** 57 unit and end-to-end tests that run automatically on every push.

## Screenshots

| Overview | What-if tool |
|---|---|
| ![Overview](docs/screenshots/01_overview.png) | ![What-if tool](docs/screenshots/03_what_if.png) |

| Priority countries | Country explorer |
|---|---|
| ![Priority countries](docs/screenshots/02_priority.png) | ![Country explorer](docs/screenshots/04_country_explorer.png) |

API response from the what-if endpoint:

![API response](docs/screenshots/05_api_scenario_response.png)

## Tech stack

| Layer | Tools |
|---|---|
| Data and analysis | Python, pandas, numpy, scipy, SQLite and SQL |
| Visuals | matplotlib, seaborn, altair, Looker Studio |
| Backend | FastAPI, uvicorn (deployed on Render) |
| Frontend | Streamlit (deployed on Streamlit Community Cloud) |
| Testing | pytest, FastAPI TestClient, Streamlit AppTest, GitHub Actions |
| Reporting | Jupyter, openpyxl, Playwright (slides) |

## Architecture

```
World Bank CSV (data/raw)
        |
        v
src/cleaning.py  ->  src/analysis.py        notebooks (SQLite + SQL, tests, charts)
                          |
                          v
                 app/api.py (FastAPI)  <----  app/dashboard.py (Streamlit)
                  public JSON endpoints        calls the API over HTTP
```

The frontend reads `API_URL`. With no `API_URL` set it runs the same API inside its own process, so the app also works on a laptop with nothing else running.

## API endpoints

| Endpoint | What it returns |
|---|---|
| `GET /health` | Service status |
| `GET /summary` | Headline numbers for 2023 |
| `GET /countries` | 2023 snapshot, worst first. Optional `sub_region` and `tier` filters |
| `GET /countries/{code}` | Yearly history for one country (three-letter code, for example `NGA`) |
| `GET /priority` | The 10 priority countries |
| `GET /model` | The regression behind the what-if tool |
| `GET /scenario?country=NGA&target_dpt=90` | What-if estimate (target between 0 and 100) |

## Setup

```bash
git clone https://github.com/elmbondo/plp-capstone-data-analytics-fidelmah-mbondo.git
cd plp-capstone-data-analytics-fidelmah-mbondo
python -m venv .venv
source .venv/bin/activate          # on Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

**Run the tests**

```bash
python -m pytest
```

**Run the backend**

```bash
uvicorn app.api:app --reload       # http://localhost:8000/docs
```

**Run the frontend**

```bash
streamlit run app/dashboard.py     # http://localhost:8501
```

To point the frontend at a running backend, set `API_URL` first, for example `API_URL=http://localhost:8000`.

**Re-run the notebooks, in order**

```bash
jupyter nbconvert --to notebook --execute --inplace notebooks/01_cleaning.ipynb
jupyter nbconvert --to notebook --execute --inplace notebooks/02_eda.ipynb
jupyter nbconvert --to notebook --execute --inplace notebooks/03_analysis.ipynb
```

Notebook 01 creates `data/health.db`, which 02 and 03 read.

## Testing

57 tests in `tests/`:

| File | Type | What it protects |
|---|---|---|
| `test_cleaning.py` | Unit | Placeholder handling, footer rows, duplicates, impossible values, jump flags, panel shape |
| `test_analysis.py` | Unit and data checks | Priority rule boundaries, the regression (recovers known coefficients), the what-if formula, agreement with the notebook numbers |
| `test_pipeline.py` | End to end | Raw CSV to SQLite, keys and foreign keys, and the SQL priority query against pandas |
| `test_api.py` | End to end | Every endpoint on the real data, 404 and 422 errors, null handling |
| `test_app.py` | End to end | The Streamlit app loads, shows the right numbers, and the what-if tool responds to the slider |

I also broke the code on purpose (changing a threshold, widening a valid range) and confirmed that the tests fail.

## Repository structure

```
app/                 FastAPI backend (api.py) and Streamlit frontend (dashboard.py)
data/                README.md (source, licence, ethics), raw/ (untouched download), processed/
docs/                contribution log, demo script, deployment guide, screenshots
figures/             charts used in the notebooks
notebooks/           01_cleaning, 02_eda, 03_analysis
reports/             executive summary, visual report, slides, demo slides, stakeholder workbook
sql/queries.sql      7 commented queries (JOIN, GROUP BY + HAVING, window functions, CTE)
src/                 cleaning.py and analysis.py (shared by the notebooks, API and app)
tests/               pytest suite
```

## Deployment

See `docs/DEPLOYMENT.md`. In short: the API runs on Render (`render.yaml`), and the app runs on Streamlit Community Cloud with `API_URL` set to the Render address.

## Limits

Country averages across 30 countries (not all of Africa), associations and not proof of cause, modelled estimates that get revised, and two indicators (skilled births and physicians) too incomplete to use. The what-if numbers are an upper-bound illustration, not a forecast. Details are in `reports/executive_summary.md`.

## Author

Fidelmah Nthambi Mbondo | PLP Data Analytics, 1 Million Devs Cohort | [GitHub: elmbondo](https://github.com/elmbondo)

Data: World Bank, World Development Indicators (CC BY-4.0), accessed 7 Dec 2026. See `data/README.md` for the ethics and privacy statement.

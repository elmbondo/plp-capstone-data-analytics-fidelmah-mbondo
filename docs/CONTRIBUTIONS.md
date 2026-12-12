# Individual Contribution Log

**Contributor:** Fidelmah Nthambi Mbondo (GitHub: elmbondo). This is a solo project, so every commit in the history is mine.

## What I did

| Area | My contribution | Where to see it |
|---|---|---|
| Idea and scope | Chose the public-health track and the question: where should a funder act first on child survival, and is immunisation the right lever? | `README.md`, `reports/executive_summary.md` |
| Data | Chose the World Bank indicators and 30 African countries, downloaded the extract, and recorded the source, licence and ethics statement | `data/raw/`, `data/README.md` |
| Data cleaning | Reusable cleaning function that keeps missing values missing and logs every change | `src/cleaning.py`, `notebooks/01_cleaning.ipynb` |
| Analysis | Six-dimension audit, EDA, seven SQL queries, KPI scorecard, Spearman, Mann-Whitney and regression with interpretation | `notebooks/02_eda.ipynb`, `notebooks/03_analysis.ipynb`, `sql/queries.sql` |
| Backend | FastAPI service with seven endpoints, input validation and error handling | `app/api.py` |
| Frontend | Streamlit app with four views and the what-if tool (the advanced feature) | `app/dashboard.py` |
| Shared logic | Priority rule, regression and what-if estimate in one module, used by the notebooks' results, the API and the app | `src/analysis.py` |
| Testing | 57 unit and end-to-end tests, a CI workflow, and a check that deliberately broken code fails the tests | `tests/`, `.github/workflows/tests.yml` |
| Dashboard | Built the Looker Studio dashboard (scorecards, trend, three breakdowns and filters) and shared it | Looker Studio link in `README.md` |
| Reports | Executive summary, one-page visual report, slides, stakeholder workbook, demo slides | `reports/` |
| Deployment | Deployed the API on Render and the app on Streamlit Community Cloud | `docs/DEPLOYMENT.md`, links in `README.md` |
| Repository | Created the repository, organised the folders and uploaded the files | commit history |

## How I used AI assistance

I used Claude, an AI assistant, to help write code, tests and documentation. I set the question, chose the data, reviewed the results, and built the dashboard and did the deployment myself. I can explain every part of the code in this repository, including the cleaning function, the priority rule, the regression and the what-if estimate.

## Decisions I made

- Left the 14% missing values missing instead of filling them, because a made-up value would look like real data.
- Flagged Sudan's 2023 DPT figure (84% to 51% in one year) for checking instead of deleting it.
- Reported the what-if numbers as an upper bound with a cautious estimate beside the best estimate, because the data shows association and not cause.
- Used the DPT coefficient from a model that also controls for income, so the app does not credit immunisation for what wealth explains.

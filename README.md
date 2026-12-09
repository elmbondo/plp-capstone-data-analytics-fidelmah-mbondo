# Where to Act First on Child Survival in Africa

PLP Data Analytics Capstone, Track C (Public Health). An end-to-end analysis of World Bank data for 30 African countries, 2000 to 2023.

## Business problem
A health funder can back only a few countries in the next round. Child mortality has fallen but progress is uneven. **Which countries should come first, and is routine immunisation the right lever?**

## Key findings
- Median under-5 mortality fell 56% since 2000 (128.5 to 48.9 per 1,000), but only 4 of 30 countries meet the target of 25.
- Six countries are still above 75 (Nigeria, Chad, South Sudan, DR Congo, Liberia, Burkina Faso), holding 32% of the population.
- Median DPT coverage has been flat at 89.5% since 2019, and only 15 of 30 countries meet the 90% benchmark.
- Countries at or above 90% DPT have lower mortality (median 38.2 against 51.5, Mann-Whitney p = 0.006). With income and spending held fixed, +10 DPT points goes with about 17% lower mortality (95% CI 7% to 27%).
- **Recommendation:** lead with immunisation in Nigeria, Chad, South Sudan, DR Congo and Liberia (about 370 million people). Verify Sudan's 2023 figure first, and look beyond vaccines in Burkina Faso and Togo.
- These are associations across 30 countries, not proof of cause.

## Tools
Python (pandas, numpy, scipy, matplotlib, seaborn), SQLite and SQL, Jupyter, openpyxl, Looker Studio.

## Repository structure
```
data/
  README.md                  source, licence, ethics statement
  raw/                       original World Bank download (untouched)
  processed/                 tidy file for the dashboard
src/cleaning.py              reusable cleaning function that returns clean tables and a log
notebooks/
  01_cleaning.ipynb          six-dimension audit, cleaning log, load into SQLite
  02_eda.ipynb               exploratory analysis and hypotheses
  03_analysis.ipynb          SQL, KPI scorecard, statistical tests, outputs for stakeholders
sql/queries.sql              7 commented queries (JOIN, GROUP BY + HAVING, window functions, CTE)
reports/
  executive_summary.md       one-page summary
  visual_report.pdf          one-page visual report (PNG preview alongside)
  slides.pdf                 presentation slides
  stakeholder_summary.xlsx   filterable country table
figures/                     charts used in the notebooks
requirements.txt
```

## How to run
```bash
git clone https://github.com/elmbondo/plp-capstone-data-analytics-fidelmah-mbondo.git
cd plp-capstone-data-analytics-fidelmah-mbondo
pip install -r requirements.txt
jupyter nbconvert --to notebook --execute --inplace notebooks/01_cleaning.ipynb
jupyter nbconvert --to notebook --execute --inplace notebooks/02_eda.ipynb
jupyter nbconvert --to notebook --execute --inplace notebooks/03_analysis.ipynb
```
Run the notebooks in order: notebook 01 creates `data/health.db`, which 02 and 03 read.

## Dashboard
Live Looker Studio dashboard: **[ADD LINK HERE](https://datastudio.google.com/reporting/9f79e4a5-4f46-4e9f-9241-c26a40822ffd)** (source: `data/processed/health_dashboard_data.csv`).

## Author
Fidelmah Nthambi Mbondo | PLP Data Analytics, 1 Million Devs Cohort | GitHub: [elmbondo](https://github.com/elmbondo)

Data: World Bank, World Development Indicators (CC BY-4.0), accessed 7 Dec 2026.

# Data README

## Source
- **Publisher:** The World Bank, World Development Indicators (WDI) database, https://databank.worldbank.org/source/world-development-indicators
- **Licence:** Creative Commons Attribution 4.0 (CC BY-4.0). Free to reuse with credit to the World Bank.
- **Date accessed:** 7 December 2026. The extract footer says the database was last updated 11/11/2026.
- **How it was obtained:** downloaded by hand from DataBank (30 African countries, 10 series, 2000 to 2023). This is a real published extract, not generated data.

## Files
| File | What it is |
|---|---|
| `raw/wdi_africa_health_2000_2023.csv` | Original download, untouched. Wide format (one column per year), `..` marks a missing value, and 5 footer rows of notes at the bottom. |
| `raw/wdi_series_metadata.csv` | Indicator definitions and licence text from the same download. Encoded as Windows-1252, so read it with `encoding="latin-1"`. |
| `health.db` | SQLite database built by `notebooks/01_cleaning.ipynb` (not committed, rebuilt in one run). |
| `processed/health_dashboard_data.csv` | Tidy country-year table built by `notebooks/03_analysis.ipynb`, used as the Looker Studio source. |

## Tables in `health.db`
| Table | Grain | Key |
|---|---|---|
| `countries` | one row per country (30) | `country_code` (ISO3) |
| `indicators` | one row per indicator (10) | `indicator_code` |
| `observations` | one row per country, indicator and year (7,200) | (`country_code`, `indicator_code`, `year`), with foreign keys to the two tables above |

`observations` has columns `country_code`, `indicator_code`, `year`, `value` (NULL when missing) and `jump_flag` (1 if the value moved by an unusual amount in a year, for review, never auto-corrected).

## Indicators
Under-5 mortality rate, DPT immunisation coverage, measles immunisation coverage, current health expenditure (% of GDP), domestic general government health expenditure (% of GDP), physicians per 1,000 people, births attended by skilled health staff (%), life expectancy at birth, GDP per capita (current US$), total population.

## Added by me
`iso2` code and UN geographic sub-region for each country (from the UN M49 scheme), written into `src/cleaning.py` as `COUNTRY_LOOKUP`. The sub-region is my addition and is not in the World Bank file.

## Known limits
- Missing values are kept as NULL and never filled in: 14% of all values, mostly skilled births (76%) and physicians (52%).
- Mortality, immunisation and spending are modelled estimates and recent years are revised.
- 30 countries, not all of Africa.

## Ethics and Privacy Statement
- **No personal data.** Every value is an aggregated national indicator. There are no individuals, households, names, locations below country level or identifiers, so no re-identification risk and no consent issue.
- **Legal.** Because nothing relates to an identifiable person, the Kenya Data Protection Act, 2019 and similar laws do not apply to this dataset. The licence (CC BY-4.0) permits reuse with attribution, which is given in every output.
- **Fairness and framing.** Country averages hide differences inside countries, and ranking countries can be read as blame. The analysis shows associations, says plainly that it cannot prove cause, and treats low immunisation as a service gap to fix, not a failing of the people living there.
- **Honest limits.** Missing data was left missing, a suspicious value (Sudan 2023) is flagged instead of removed, and the impact scenario is labelled as an upper bound.
- **Responsible use.** The results should guide where to look first, together with local knowledge, and should not be the only basis for cutting or allocating funding.

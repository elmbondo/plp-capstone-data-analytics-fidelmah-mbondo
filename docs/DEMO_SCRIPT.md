# Demo script (6 minutes)

Before you start: open `/health` on the API a few minutes earlier so the free server is awake. Have these tabs ready: the Streamlit app, the API `/docs` page, the GitHub repo, and a terminal in the project folder.

## 0:00 to 0:45  The problem

"A health funder can back only a few countries in the next round. Child mortality in Africa has fallen a lot, but unevenly. My question: which countries should come first, and is routine immunisation the right lever? I used real World Bank data for 30 African countries from 2000 to 2023."

## 0:45 to 1:45  What the data says

- "Median under-5 mortality fell 56%, from 128.5 to 48.9 per 1,000, but only 4 countries meet the global target of 25."
- "Immunisation has stalled: median DPT coverage is 89.5% in both 2019 and 2023."
- "Countries with higher DPT coverage have lower mortality, and that holds after allowing for income: 10 more points of DPT goes with about 17% lower mortality."
- "So my recommendation is five countries first: Nigeria, Chad, South Sudan, DR Congo and Liberia. This shows association, not proof of cause."

## 1:45 to 2:30  How it is built

"The raw file goes through one cleaning function that keeps a log. A shared analysis module holds the priority rule and the model. A FastAPI backend serves it as JSON, and a Streamlit frontend calls that API. They are deployed separately, so both are public."

## 2:30 to 4:30  Live demo (the advanced feature)

1. **Overview tab.** Show the four numbers and change the sub-region filter to Western Africa.
2. **Priority countries tab.** "Ten countries meet my rule: mortality above 50 and DPT below 90%." Click the CSV download.
3. **What-if tool, the advanced feature.** Select Nigeria and set the target to 90. "Nigeria is at 67% coverage. If it reached 90%, mortality could fall from 116.8 to about 75, or to about 99 on the cautious side." Move the slider to 100, then pick Algeria to show "already at target".
4. **The backend.** Switch to the API `/docs` page, open `/scenario`, try `NGA` and `90`, and show the same numbers. "The frontend is only showing what the API returns."

## 4:30 to 5:30  Tests and code

1. In the terminal run `python -m pytest`. "57 tests pass: unit tests on the cleaning function and the priority rule, and end-to-end tests from the raw CSV to the API to the app."
2. Open `src/analysis.py`. Show `assign_tier` and `what_if`. "The cautious estimate uses the end of the confidence interval closest to zero, so the tool never overstates the effect."
3. "I also broke the code on purpose, changing a threshold, and the tests failed, so they do protect the logic."

## 5:30 to 6:00  Limits and next steps

"These are country averages, they show association and not cause, and the numbers are modelled estimates. Next I would add district-level data, and use the tool with a funder to test it against what they know on the ground."

## Likely questions

- **Why did you not fill in the missing data?** A guess would look like real data. Skilled births was 76% missing, so I left it out of the tests.
- **Why a rank-based test?** Mortality is skewed and there are only 30 countries.
- **Is the what-if a forecast?** No. It is an upper-bound illustration from a cross-country model.
- **Why two deployments?** So the backend is a public service that any other tool could call, and the frontend is only one client of it.
- **What was hardest?** Choose your real answer. For example: making sure the app, the API and the notebooks all gave the same numbers, which is why the tests compare them.

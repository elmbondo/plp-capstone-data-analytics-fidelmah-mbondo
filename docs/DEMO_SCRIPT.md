# Demo script

Roughly 6 minutes.

Before recording, open these tabs in order: the slides PDF, the Streamlit app, the API docs page, the GitHub Actions page, and src/analysis.py. Open the API /health page a few minutes earlier so the free server is awake.

## Opening [slide 1]

Hello, I'm Fidelmah Mbondo. This is my capstone, Child Survival in Africa: where to act first. It's a data pipeline, an API and a web app, all built on World Bank data.

## The question and the answer [slide 2]

Here's the problem. A funder can only back a few countries. So which ones come first, and is immunisation the right thing to focus on?

I looked at 30 African countries from 2000 to 2023. Child mortality has dropped 56 percent, but only 4 countries have reached the global target. Immunisation has stalled. Median coverage was 89.5 percent in 2019 and it's still 89.5 percent in 2023. Countries with higher coverage tend to have lower mortality, even after accounting for income. That's an association, not proof of cause.

So my recommendation is to start with Nigeria, Chad, South Sudan, DR Congo and Liberia.

## How it works [slide 3]

The raw World Bank file goes through one cleaning step, then a shared analysis module. A FastAPI backend serves the results, and a Streamlit app calls that API. Both are deployed and public.

One thing about the data. The World Bank file uses two dots for missing values. I turned those into proper blanks and logged every change. I didn't fill the gaps with guesses, because made-up numbers would look like real data.

## The live app [Streamlit tab, Overview]

This is the live app. The Overview shows the headline numbers, and I can filter by sub-region. 

## Priority countries [Priority countries tab]

These ten countries meet my rule: mortality above 50 and immunisation coverage below 90 percent. The first five are Tier 1, where mortality is above 75. 

## What-if tool [What-if tool tab]

This is my advanced feature. Nigeria is at 67 percent coverage. If it reached 90, the best estimate brings mortality down from 116.8 to about 75. The cautious estimate, which uses the safer end of the confidence interval, gives about 99. 

If a country is already above the target, the tool says nothing would change. This is an upper-bound illustration, not a forecast.

## Country explorer [Country explorer tab]

The last tab is the country explorer. I pick a country, here Chad, and see its mortality and immunisation trend since 2000. A funder can check the story behind each number.

## The API [API docs tab]

The app is just one user of the API. Same numbers, returned as data. Any other tool could use this service.

## Tests [GitHub Actions tab, then src/analysis.py]

I wrote 57 tests that run on every push to GitHub. The green tick means they pass.

The priority rule and the what-if estimate are tested at the edges, for example that a mortality of exactly 75 is not above 75. I also checked the tests by breaking the code on purpose, and they failed, so they do protect the logic.

## Close [slide 7]

The hardest part was making sure the notebooks, the API and the app all gave the same numbers. That's why I wrote tests that compare them.

The limits: these are country averages, they show association and not cause, and Sudan's immunisation drop from 84 to 51 percent in 2023 needs checking. Next, I'd add district-level data and test the tool with a funder.

Thanks for watching. The code and documentation are in my repository.

## Questions that might come up

- Why not fill in the missing data? A guess would look like real data.
- Is the what-if a forecast? No, it's an upper-bound illustration.
- Why two deployments? Any other tool can call the API.

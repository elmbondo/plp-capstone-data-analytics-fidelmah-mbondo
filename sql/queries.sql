-- ------------------------------------------------------------
-- Run against data/health.db (built by notebooks/01_cleaning.ipynb).
-- Tables: countries, indicators, observations (one row per
-- country, indicator and year). Missing values are NULL.
-- ------------------------------------------------------------

-- ------------------------------------------------------------
-- Setup: a wide view with one row per country and year, so the
-- queries below can use plain column names like u5mr and dpt
-- ------------------------------------------------------------
DROP VIEW IF EXISTS panel;

CREATE VIEW panel AS
SELECT o.country_code, o.year,
       MAX(CASE WHEN i.short_name = 'u5mr' THEN o.value END) AS u5mr,
       MAX(CASE WHEN i.short_name = 'dpt' THEN o.value END) AS dpt,
       MAX(CASE WHEN i.short_name = 'measles' THEN o.value END) AS measles,
       MAX(CASE WHEN i.short_name = 'health_exp_gdp' THEN o.value END) AS health_exp_gdp,
       MAX(CASE WHEN i.short_name = 'govt_health_exp_gdp' THEN o.value END) AS govt_health_exp_gdp,
       MAX(CASE WHEN i.short_name = 'gdp_per_capita' THEN o.value END) AS gdp_per_capita,
       MAX(CASE WHEN i.short_name = 'population' THEN o.value END) AS population
FROM observations o
JOIN indicators i ON i.indicator_code = o.indicator_code
GROUP BY o.country_code, o.year;

-- ------------------------------------------------------------
-- Q1. How do the five sub-regions compare on child mortality and
-- immunisation in 2023? (JOIN and GROUP BY)
-- ------------------------------------------------------------
SELECT c.sub_region,
       COUNT(*) AS countries,
       ROUND(AVG(p.u5mr), 1) AS avg_u5mr,
       ROUND(MIN(p.u5mr), 1) AS lowest_u5mr,
       ROUND(MAX(p.u5mr), 1) AS highest_u5mr,
       ROUND(AVG(p.dpt), 1) AS avg_dpt
FROM panel p
JOIN countries c ON c.country_code = p.country_code
WHERE p.year = 2023
GROUP BY c.sub_region
ORDER BY avg_u5mr DESC;

-- ------------------------------------------------------------
-- Q2. Which countries have the highest under-5 mortality in 2023,
-- overall and within their own sub-region? (window function RANK)
-- ------------------------------------------------------------
SELECT c.country_name, c.sub_region, p.u5mr,
       RANK() OVER (ORDER BY p.u5mr DESC) AS rank_overall,
       RANK() OVER (PARTITION BY c.sub_region ORDER BY p.u5mr DESC) AS rank_in_region
FROM panel p
JOIN countries c ON c.country_code = p.country_code
WHERE p.year = 2023
ORDER BY rank_overall
LIMIT 10;

-- ------------------------------------------------------------
-- Q3. Which countries stayed below the 90 percent DPT benchmark in
-- at least three of the last five years (2019 to 2023)?
-- WHERE keeps the years below 90, HAVING keeps the countries
-- with three or more of those years
-- ------------------------------------------------------------
SELECT c.country_name,
       COUNT(*) AS years_below_90,
       ROUND(AVG(p.dpt), 1) AS avg_dpt_in_those_years
FROM panel p
JOIN countries c ON c.country_code = p.country_code
WHERE p.year BETWEEN 2019 AND 2023
  AND p.dpt < 90
GROUP BY c.country_name
HAVING COUNT(*) >= 3
ORDER BY years_below_90 DESC, avg_dpt_in_those_years;

-- ------------------------------------------------------------
-- Q4. Where did DPT coverage fall by 10 points or more in a single
-- year since 2019? (CTE and the window function LAG)
-- ------------------------------------------------------------
WITH changes AS (
    SELECT country_code, year, dpt,
           LAG(dpt) OVER (PARTITION BY country_code ORDER BY year) AS prev_dpt
    FROM panel
    WHERE year >= 2018
)
SELECT c.country_name, ch.year, ch.prev_dpt, ch.dpt,
       ch.dpt - ch.prev_dpt AS change_points
FROM changes ch
JOIN countries c ON c.country_code = ch.country_code
WHERE ch.year >= 2019
  AND ch.dpt - ch.prev_dpt <= -10
ORDER BY change_points;

-- ------------------------------------------------------------
-- Q5. How far has under-5 mortality fallen since 2000, and which
-- countries are making the slowest progress? (CTE and CASE WHEN)
-- ------------------------------------------------------------
WITH start_end AS (
    SELECT country_code,
           MAX(CASE WHEN year = 2000 THEN u5mr END) AS u5mr_2000,
           MAX(CASE WHEN year = 2023 THEN u5mr END) AS u5mr_2023
    FROM panel
    GROUP BY country_code
)
SELECT c.country_name, se.u5mr_2000, se.u5mr_2023,
       ROUND(100.0 * (se.u5mr_2023 - se.u5mr_2000) / se.u5mr_2000, 1) AS pct_change,
       CASE WHEN 100.0 * (se.u5mr_2023 - se.u5mr_2000) / se.u5mr_2000 <= -65 THEN 'Fast'
            WHEN 100.0 * (se.u5mr_2023 - se.u5mr_2000) / se.u5mr_2000 <= -50 THEN 'Steady'
            ELSE 'Slow' END AS pace
FROM start_end se
JOIN countries c ON c.country_code = se.country_code
ORDER BY pct_change DESC
LIMIT 8;

-- ------------------------------------------------------------
-- Q6. Which countries should a child-health programme look at first?
-- High mortality (over 50 per 1,000) and DPT below the 90 percent
-- benchmark, with a tier for the most severe cases (CASE WHEN)
-- ------------------------------------------------------------
SELECT c.country_name, c.sub_region, p.u5mr, p.dpt, p.measles,
       ROUND(p.population / 1000000.0, 1) AS population_millions,
       CASE WHEN p.u5mr > 75 THEN 'Tier 1: act first'
            ELSE 'Priority' END AS tier
FROM panel p
JOIN countries c ON c.country_code = p.country_code
WHERE p.year = 2023
  AND p.u5mr > 50
  AND p.dpt < 90
ORDER BY p.u5mr DESC;

-- ------------------------------------------------------------
-- Q7. How complete is each indicator? A LEFT JOIN keeps every
-- country-year slot, and NULL means the value is missing
-- ------------------------------------------------------------
SELECT i.indicator_name,
       COUNT(*) AS slots,
       COUNT(o.value) AS values_present,
       ROUND(100.0 * (COUNT(*) - COUNT(o.value)) / COUNT(*), 1) AS pct_missing
FROM indicators i
LEFT JOIN observations o ON o.indicator_code = i.indicator_code
GROUP BY i.indicator_name
ORDER BY pct_missing DESC;

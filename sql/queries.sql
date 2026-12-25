-- 1) Generation mix and shares by year
WITH totals AS (
    SELECT year, SUM(generation_twh) AS total_twh
    FROM generation_by_source GROUP BY year
)
SELECT g.year, g.source, g.generation_twh,
       ROUND(100.0 * g.generation_twh / t.total_twh, 1) AS share_pct
FROM generation_by_source g JOIN totals t USING (year)
ORDER BY g.year, share_pct DESC;

-- 2) Year-on-year growth by source
SELECT year, source, generation_twh,
       LAG(generation_twh) OVER (PARTITION BY source ORDER BY year) AS prev_twh,
       ROUND(100.0 * (generation_twh
             / NULLIF(LAG(generation_twh) OVER
                      (PARTITION BY source ORDER BY year), 0) - 1), 1)
           AS yoy_growth_pct
FROM generation_by_source
ORDER BY source, year;

-- 3) Renewables vs fossil aggregates
SELECT year,
       SUM(CASE WHEN source IN ('Solar','Wind','Hydro')
                THEN generation_twh ELSE 0 END) AS renewables_twh,
       SUM(CASE WHEN source IN ('Solar','Wind')
                THEN generation_twh ELSE 0 END) AS solar_wind_twh,
       SUM(CASE WHEN source IN ('Gas','Coal','Other fossil')
                THEN generation_twh ELSE 0 END) AS fossil_twh,
       ROUND(100.0 * SUM(CASE WHEN source IN ('Solar','Wind','Hydro')
                THEN generation_twh ELSE 0 END) / SUM(generation_twh), 1)
           AS renewables_share_pct
FROM generation_by_source
GROUP BY year ORDER BY year;

-- 4) Concentration (Herfindahl-Hirschman Index)
WITH shares AS (
    SELECT year, source,
           100.0 * generation_twh
             / SUM(generation_twh) OVER (PARTITION BY year) AS share_pct
    FROM generation_by_source
)
SELECT year, ROUND(SUM(share_pct * share_pct)) AS hhi,
       ROUND(MAX(share_pct), 1) AS largest_source_share_pct
FROM shares GROUP BY year ORDER BY year;

-- 5) Capacity factors 2025 (generation / capacity / 8760h)
SELECT source, generation_twh, capacity_gw,
       ROUND(100.0 * generation_twh / NULLIF(capacity_gw * 8.760, 0), 1)
           AS capacity_factor_pct
FROM generation_by_source
WHERE year = 2025 AND capacity_gw IS NOT NULL
ORDER BY capacity_factor_pct DESC;

-- 6) Gap to the 2030 target
WITH base AS (
    SELECT SUM(generation_twh) AS total_2025,
           SUM(CASE WHEN source IN ('Solar','Wind','Hydro')
                    THEN generation_twh ELSE 0 END) AS renew_2025
    FROM generation_by_source WHERE year = 2025
),
scenarios(demand_growth) AS (VALUES (0.03), (0.045), (0.06))
SELECT s.demand_growth,
       ROUND(b.total_2025 * POWER(1 + s.demand_growth, 5), 1) AS total_2030_twh,
       ROUND(0.25 * b.total_2025 * POWER(1 + s.demand_growth, 5), 1)
           AS required_renewables_twh,
       ROUND(0.25 * b.total_2025 * POWER(1 + s.demand_growth, 5)
             - b.renew_2025, 1) AS gap_twh,
       ROUND(100.0 * (POWER(
             (0.25 * b.total_2025 * POWER(1 + s.demand_growth, 5))
             / b.renew_2025, 1.0/5) - 1), 1) AS required_renewables_cagr_pct
FROM base b CROSS JOIN scenarios s;

-- 7) What solar+wind must deliver if hydro stays at its 2025 level
WITH base AS (
    SELECT SUM(generation_twh) AS total_2025,
           SUM(CASE WHEN source IN ('Solar','Wind')
                    THEN generation_twh ELSE 0 END) AS sw_2025,
           SUM(CASE WHEN source = 'Hydro'
                    THEN generation_twh ELSE 0 END) AS hydro_2025
    FROM generation_by_source WHERE year = 2025
),
scenarios(demand_growth) AS (VALUES (0.03), (0.045), (0.06))
SELECT s.demand_growth,
       ROUND(0.25 * b.total_2025 * POWER(1 + s.demand_growth, 5)
             - b.hydro_2025, 1) AS required_solar_wind_twh,
       ROUND(100.0 * (POWER(
             (0.25 * b.total_2025 * POWER(1 + s.demand_growth, 5)
              - b.hydro_2025) / b.sw_2025, 1.0/5) - 1), 1)
           AS required_solar_wind_cagr_pct
FROM base b CROSS JOIN scenarios s;

-- 8) History 2016-2025
SELECT year, ROUND(SUM(generation_twh), 1) AS total_twh,
       ROUND(100.0 * SUM(CASE WHEN source = 'Gas'
             THEN generation_twh ELSE 0 END) / SUM(generation_twh), 1)
           AS gas_share_pct,
       ROUND(100.0 * SUM(CASE WHEN source IN ('Solar','Wind','Hydro')
             THEN generation_twh ELSE 0 END) / SUM(generation_twh), 1)
           AS renewables_share_pct,
       ROUND(SUM(CASE WHEN source IN ('Solar','Wind')
             THEN generation_twh ELSE 0 END), 2) AS solar_wind_twh
FROM generation_by_source GROUP BY year ORDER BY year;

-- 9) Comparison 2025: Uzbekistan vs Kazakhstan, Germany, World
SELECT country, ROUND(SUM(generation_twh), 1) AS total_twh,
       ROUND(100.0 * SUM(CASE WHEN source IN
             ('Solar','Wind','Hydro','Bioenergy','Other renewables')
             THEN generation_twh ELSE 0 END) / SUM(generation_twh), 1)
           AS renewables_share_pct,
       ROUND(100.0 * SUM(CASE WHEN source IN ('Solar','Wind')
             THEN generation_twh ELSE 0 END) / SUM(generation_twh), 1)
           AS solar_wind_share_pct,
       ROUND(100.0 * SUM(CASE WHEN source IN ('Gas','Coal','Other fossil')
             THEN generation_twh ELSE 0 END) / SUM(generation_twh), 1)
           AS fossil_share_pct
FROM comparison_by_country WHERE year = 2025
GROUP BY country ORDER BY renewables_share_pct DESC;

-- 10) Renewables share by country and year
SELECT country, year,
       ROUND(100.0 * SUM(CASE WHEN source IN
             ('Solar','Wind','Hydro','Bioenergy','Other renewables')
             THEN generation_twh ELSE 0 END) / SUM(generation_twh), 1)
           AS renewables_share_pct
FROM comparison_by_country
GROUP BY country, year ORDER BY country, year;

-- 11) Investment needs to 2030 (central scenario, arithmetic in SQL)
WITH need(source, extra_twh, cf_low, cf_high, tic_low, tic_high) AS (
    VALUES ('Solar', 6.3, 0.15, 0.20, 388, 691),
           ('Wind',  3.7, 0.25, 0.35, 861, 1041))
SELECT source, extra_twh,
       ROUND(extra_twh / (cf_high * 8.76), 1) AS gw_low,
       ROUND(extra_twh / (cf_low * 8.76), 1)  AS gw_high,
       ROUND(extra_twh / (cf_high * 8.76) * tic_low / 1000, 1)
           AS capex_usd_bn_low,
       ROUND(extra_twh / (cf_low * 8.76) * tic_high / 1000, 1)
           AS capex_usd_bn_high
FROM need;

# Methodology

## Data
- Ember Yearly Electricity Data (CC BY 4.0), retrieved December 2026.
- Uzbekistan: generation by source (terawatt-hours) 2016–2025
  (November 2026 edition), installed capacity (gigawatts) for 2025.
  The history in this repository starts in 2016; earlier years are
  not included anywhere. Component sums differ from Ember's published totals
  by at most 0.1 terawatt-hours (rounding in the source table).
- Comparison extract: Uzbekistan, Kazakhstan, Germany and the World
  by source for every year from 2016 to 2025, retrieved from Ember
  Yearly Electricity Data on 25 December 2026. The extract is
  complete, so the full all-years comparison tables (countries in
  rows, every year from 2016 to 2025 in columns) are in
  docs/detailed-tables.md. The README leads with the comparison
  visually, as donut charts of the 2025 generation mix for the four
  countries, instead of a shortened table. Ember publishes no
  nuclear or other renewable sources rows for Kazakhstan; those
  values are recorded as zero in the comparison data file, which
  matches Kazakhstan having no nuclear generation in this period.
- Ember revises history between editions (e.g. Uzbekistan 2025 solar
  appears as 6.50 terawatt-hours in some extracts, 6.81 terawatt-hours in the November 2026
  edition used here). All figures in this repo come from one edition
  per country to keep shares internally consistent.

## Definitions
- **Renewables** (Uzbekistan) = solar + wind + hydro. In the country
  comparison, renewables additionally include bioenergy and other
  renewables (material for Germany and the World, ~0 for Uzbekistan
  and Kazakhstan), so comparison shares need not sum with fossil
  shares to 100% where nuclear is present. **Solar and wind** is always
  reported separately, because Uzbekistan's 25%-by-2030 ambition is
  cited both ways in policy discussion; the choice moves the 2025
  starting share between 19.7% (with hydro) and 12.4% (without).
- **Herfindahl-Hirschman Index** = sum of squared percentage shares (0–10,000). Thresholds
  borrowed from competition economics (>2,500 highly concentrated)
  are a reference scale, not an energy-sector standard.
  "Effective sources" = 10,000 divided by the Herfindahl-Hirschman Index.
- **Capacity factor** = generation / (capacity × 8,760 h).

## Scenario assumptions
- Total generation grows at a constant 3.0 / 4.5 / 6.0% per year
  2025→2030 (2024→2025 actual: +6.6%; central case below that).
- Target: renewables = 25% of 2030 generation.
- Hydro in 2030 is varied independently: 5.0 terawatt-hours (stress),
  6.3 terawatt-hours (2025 level), 8.2 terawatt-hours (2024 level). Solar and wind must cover
  the residual; required compound annual growth rate is computed from the 2025 base of
  10.81 terawatt-hours.
- No retirements, imports, storage losses or curtailment are modelled;
  generation shares are used throughout, not capacity shares.

## Limits
- Annual data cannot identify seasonality or weather-normalised hydro;
  2025 hydroelectric generation (6.3 terawatt-hours) sits inside the 2016–2025 range of 4.97–8.20 terawatt-hours
  and may be a dry year rather than a new level.
- Investment estimates are order-of-magnitude: International Renewable Energy Agency global average
  installed costs, not Uzbekistan project costs; capacity-factor
  ranges are assumptions bracketing observed fleet performance
  (2025: solar 13.1% on year-end capacity after a mid-year ramp,
  wind 27.7%) and International Renewable Energy Agency new-project averages (17% / 34%). Grid,
  storage, land, financing and curtailment are excluded, so true
  programme cost is higher. The solar/wind split follows 2025
  proportions; a wind-heavier split needs fewer gigawatts but more capital expenditure
  per gigawatt.
- Scenario paths are arithmetic requirements ("what must be true"),
  not forecasts. Meeting them depends on financing, grid integration
  and storage, which this project does not model.
- Ember figures are compiled from national sources and revised over
  time; re-running `analysis.py` on a newer extract updates all
  tables and figures.

## Table format
- All tables (README, docs/detailed-tables.md, output/ comma-separated values files) use one
  format: rows are sources, countries or indicator types; columns are
  years. Tables are complete: every year in the data (Uzbekistan
  2016-2025; comparison 2016-2025 for Uzbekistan, Kazakhstan,
  Germany and the World), exact values, no selected years, no
  shortened values and no abbreviated labels — units and indicator
  names are written out in full. Totals are exact sums of
  components (for example the 2016 total is 58.70 terawatt-hours),
  not rounded to one decimal.

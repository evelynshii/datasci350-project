# Member 4: data collection

Scope: differences in health outcomes across countries with different economic resources, 2000–2023. This commit contains data and checks only. It does not choose GDP groups, fit models, change the shared report, or change teammates' code.

## Saved table

`data/raw/member4/country_year.csv` has one row per economy and year, with keys `iso3` and `year`. It contains 5,208 rows for 217 economies over 24 years. Regional and income-group aggregates are excluded using the World Bank country metadata. Missing values remain empty; no country-years are removed for missing indicators, and no values are imputed.

| Column | World Bank indicator | Unit |
|---|---|---|
| `gdp_pc_ppp` | `NY.GDP.PCAP.PP.CD` | GDP per capita, PPP, current international dollars |
| `life_exp` | `SP.DYN.LE00.IN` | Life expectancy at birth, years |
| `health_exp_pc` | `SH.XPD.CHEX.PC.CD` | Current health expenditure per capita, current US dollars |
| `infant_mortality` | `SP.DYN.IMRT.IN` | Infant deaths per 1,000 live births |

GDP, life expectancy, and health spending reuse the team's existing raw JSON snapshots from commit `adcdf17edbcc57fd20b79d83537333699cda6623`. Their existing files and `health_wdi_2000_2023.csv` are unchanged. The units and column names match the shared data; the earlier local prototype used different GDP and spending measures and is not copied into this branch.

The additional infant-mortality response was downloaded with requests on December 5, 2026 (UTC). Country metadata was reused from the verified December 3, 2026 (UTC) snapshot. The original API response bytes are saved in this directory. `manifest.json` records their original download URLs, timestamps, and SHA-256 checksums, plus checksums for the three referenced team files. The team's original download times were not recorded, so their manifest entries leave `retrieved_utc` null and identify the source commit instead.

Infant mortality is not the same indicator as the team's `SH.DYN.MORT` under-five mortality series. Infant mortality is saved for the second health outcome in the group plan; the main life-expectancy question does not have to use it.

## Run

Use the repository's existing pinned `requirements.txt`. From the repository root:

```bash
python scripts/pull_member4_data.py
```

The script checks and reuses saved replies. It refuses to overwrite changed snapshots or different existing derived tables. DuckDB handles the join, pivot, coverage counts, and annual-change checks. It runs offline when all committed inputs are present. The shared report should read the saved CSV and must not call this collection script while rendering.

## Checks

- `member4/data_checks/coverage.csv`: available observations for every indicator in every year.
- `member4/data_checks/life_expectancy_review.csv`: 32 annual lifespan changes larger than five years in absolute value. These are review flags, not confirmed errors; original values are retained. Some Central African Republic values show particularly large jumps and need source review before interpretation.
- API pagination, returned indicator codes, years, source-file checksums, duplicate keys, and basic value ranges are checked by the script.

No complete-case sample or GDP groups have been selected. Health spending is in current US dollars and GDP is in current PPP dollars: neither is an inflation-adjusted trend measure, and the two dollar units should not be treated as interchangeable.

## Requirements reviewed

The project instructions and Lectures 21, 22, 23, 25, and 26 require saved raw replies plus tidy data, missing-data checks, meaningful Git commits, visible analysis code in Quarto, pinned dependencies, and a report reproducible from a clean Docker build/run without API access. This collection stage addresses the data requirements. Analysis, report integration, and the final clean-container test remain later stages. The course checkout has no separate Lecture 24 deck.

AI assistance: Codex helped collect and validate this snapshot and draft the script and this note. Include this assistance in the final shared AI-use statement.

Sources: [World Bank Indicators API](https://datahelpdesk.worldbank.org/knowledgebase/topics/125589), [GDP](https://data.worldbank.org/indicator/NY.GDP.PCAP.PP.CD), [life expectancy](https://data.worldbank.org/indicator/SP.DYN.LE00.IN), [health spending](https://data.worldbank.org/indicator/SH.XPD.CHEX.PC.CD), [infant mortality](https://data.worldbank.org/indicator/SP.DYN.IMRT.IN).

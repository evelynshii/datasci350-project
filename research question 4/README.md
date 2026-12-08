# Research question 4: data

Has the life expectancy gap between countries with lower and higher GDP per capita narrowed since 2000?

This folder prepares and analyzes data for 2000–2023. Infant mortality provides a second health outcome. Healthcare spending remains available in the input but is not used in the current comparisons. Report integration comes next.

## Run

Open `RQ4_analysis.ipynb` in VS Code, select your Python environment, and choose **Run All**. The notebook contains the analysis code, explanations, tables, two figures, and audit checks. Its saved outputs have been executed from the top.

The scripts remain available for terminal use:

Open this folder in VS Code. Use a Python environment installed from this folder’s pinned `requirements.txt`:

```bash
python pull_data.py
python analyze.py
```

The script uses `requests` to save missing additional API replies, then reuses saved replies on later runs. This standalone folder includes copies of the team's three existing JSON snapshots in `data/raw/`; the originals remain unchanged. With all five JSON inputs present, it runs offline. DuckDB joins the indicators to country metadata, builds the table, counts available values, and flags large annual changes.

## Data

`data/raw/country_year.csv` contains 5,208 rows: 217 economies × 24 years. Each row has a unique `iso3` and `year`. Regional aggregates are excluded. Missing values remain empty.

| Column | World Bank indicator | Unit |
|---|---|---|
| `gdp_pc_ppp` | `NY.GDP.PCAP.PP.CD` | Current international dollars per person, PPP |
| `life_exp` | `SP.DYN.LE00.IN` | Years at birth |
| `health_exp_pc` | `SH.XPD.CHEX.PC.CD` | Current US dollars per person |
| `infant_mortality` | `SP.DYN.IMRT.IN` | Infant deaths per 1,000 live births |

The first three indicators reuse the team snapshots from commit `adcdf17`; their original download times were not recorded. The additional raw responses are unchanged copies of the country metadata saved December 3, 2026 (UTC), and infant mortality saved December 5, 2026 (UTC). Their API endpoints are:

- `https://api.worldbank.org/v2/country?format=json&per_page=20000`
- `https://api.worldbank.org/v2/country/all/indicator/SP.DYN.IMRT.IN?format=json&per_page=20000&date=2000:2023`

`checks/coverage.csv` counts nonmissing observations by year. `checks/life_expectancy_review.csv` flags 32 annual lifespan changes exceeding five years in absolute value. These need review before analysis; the script keeps the reported values. Infant mortality differs from the team's under-five mortality indicator.

GDP and spending use different dollar units, and both are current-price measures. They should not be treated as interchangeable or inflation-adjusted trends.

## Analysis questions and outputs

`analyze.py` reads the saved CSV offline. It groups economies into thirds using GDP per capita in 2000 and keeps membership fixed. It gives each economy equal weight. The main comparison includes 194 economies with baseline GDP and complete life expectancy data. The infant mortality comparison includes 187 economies with complete infant mortality data.

All outputs go into `results/`. Rerunning the script replaces generated results, leaving raw inputs unchanged.

| Question | Output |
|---|---|
| Q1: Which economies enter the analysis, and which GDP group are they in? | `sample_audit.csv` |
| Q2: How did average life expectancy change in each group? | `group_trends.csv`, left panel of `life_expectancy.png` |
| Q3: Did the higher-minus-lower life expectancy gap narrow? | `annual_gaps.csv`, right panel of `life_expectancy.png` |
| Q4: Does the result change when economies with large annual lifespan changes are excluded? | `sensitivity.csv` |
| Q5: Did the lower-minus-higher infant mortality gap narrow? | Infant columns in `group_trends.csv` and `annual_gaps.csv`, `infant_mortality.png` |
| What choices, limitations, and checks underlie these results? | `AUDIT.txt` |

The main analysis retains reported values. Sensitivity checks exclude CAF, then all economies with lifespan changes larger than five years. These flags do not establish errors. The comparisons describe between-economy gaps and cannot identify what caused them. The groups are sample GDP thirds, not official World Bank income categories.

The shared Quarto report should read the saved CSV. Keep API calls outside report rendering. The final shared Docker build and offline report run still need testing after integration.

AI assistance: Codex helped revise this README. 
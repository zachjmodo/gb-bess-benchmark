---
name: build-charts
description: Build all 9 GB BESS benchmark charts from CSV data. Use when the user asks to generate, build, or rebuild the monthly benchmark charts.
argument-hint: "[--year YYYY --month MM] [--csv-dir PATH] [--output-dir PATH]"
allowed-tools: Bash, Read, Glob, Grep
---

# Build GB BESS Benchmark Charts

This skill generates all 9 monthly benchmark charts for the GB BESS report.

## Steps

1. **Determine the target month.** If the user provides `--year` and `--month`, use those. Otherwise default to last month:

```
YEAR=$( date -v-1m +%Y 2>/dev/null || date -d '1 month ago' +%Y )
MONTH=$( date -v-1m +%m 2>/dev/null || date -d '1 month ago' +%m )
```

2. **Locate CSV data.** Check for CSVs in this order:
   - User-specified `--csv-dir` argument
   - `monthly_csvs/YYYY-MM/` relative to the repo root
   - If no CSVs found, tell the user they need to run the pipeline first or provide a CSV directory

3. **Run the chart builder:**

```bash
cd "$(git rev-parse --show-toplevel)/chart_templates"
python build_charts.py --year $YEAR --month $MONTH $ARGUMENTS
```

4. **Report results.** After the script completes:
   - List all generated HTML files with their sizes
   - Note the output directory path
   - If there were any errors, show them and suggest fixes

## Charts Generated

| # | Chart | Description |
|---|-------|-------------|
| 1 | Revenue Stack | Stacked bar – 13 months of BESS revenues by market |
| 2 | Waterfall | Month-on-month revenue changes by market |
| 3 | Monthly Spreads | Grouped bar – day-ahead and intraday spread comparison |
| 4 | Wholesale Prices | Two-panel line chart – intraday and day-ahead prices |
| 5 | Residual Demand | Scatter – residual demand vs price, bubble size = wind |
| 6 | Dispatch Rates | Stacked bar + line – BM dispatch volumes and in-merit rate |
| 7 | Offer/Bid Prices | Scatter + rolling avg with Offers/Bids toggle |
| 8 | FR Prices | Multi-line – 6 frequency response services |
| 9 | Quick Reserve | Dual line – positive and negative QR clearing prices |

## Troubleshooting

- **Missing CSVs**: Run `python run_benchmark_pipeline.py` first, or point `--csv-dir` to a directory containing the required CSVs
- **Import errors**: Ensure `pip install gspread python-dateutil` is installed (only needed for Google Sheets mode; CSV mode has no extra dependencies)
- **Chart looks wrong**: Each chart reads specific CSV column names. Check the CSV headers match expectations in `chart_templates/build_charts.py`

## Required CSV Files

The following CSVs must exist in the data directory:

- `monthly_chart.csv` – Monthly revenue by market
- `waterfall.csv` – Revenue deltas between months
- `monthly_spreads.csv` – Day-ahead and intraday spreads
- `wholesale_prices_pivot.csv` – Half-hourly wholesale prices
- `residual_demand.csv` – Residual demand and wind data
- `updated_dispatch_rates.csv` – BM dispatch volumes and rates
- `offers_full.csv` – Accepted offer prices
- `bids_full.csv` – Accepted bid prices
- `fr_prices.csv` – Frequency response clearing prices
- `quick_reserve_prices.csv` – Quick Reserve clearing prices

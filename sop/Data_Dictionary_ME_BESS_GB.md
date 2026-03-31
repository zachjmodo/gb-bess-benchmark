# Data Dictionary — ME BESS GB (schema v1.0)

> Purpose: Define the required files, columns, units, and validation ranges for the monthly benchmark pipeline.  
> Source of truth: Google Drive ➜ **Benchmark automation/** ➜ **Monthly CSVs/YYYY-MM/**

**Updated:** 2025-09-16T12:54:48Z

---

## Files overview (required each month)

| File | Purpose | Key notes |
|---|---|---|
| `monthly_chart.csv` | Revenue stack by stream (annualised £/MW/yr) inc. Capacity, FR, Wholesale, BM, Reserve, Imbalance | Must contain **current & previous month** rows |
| `monthly_spreads.csv` | Monthly average daily spreads (GBP/MWh) for DA & ID | Month granularity; one row per month |
| `wholesale_prices_pivot.csv` | Half-hourly DA & ID prices | ~1488 rows for full months (DST exceptions) |
| `residual_demand.csv` | Half-hourly demand, wind, wholesale price, and computed residual demand | Used to explain price floors/volatility |
| `offers_full.csv` | BM accepted Offers (BESS vs CCGT) with prices & sizes | Used for competitiveness and volumes |
| `fr_prices.csv` | Frequency response clearing prices by product | Monthly granularity |
| `quick_reserve_prices.csv` | Positive/Negative Quick Reserve clearing prices | Monthly granularity |
| `waterfall.csv` | Stream-by-stream MoM change (diagnostic) | Optional for attribution chart |
| `manifest.json` | Presence & sanity metadata | Optional but recommended |

---

## 1) `monthly_chart.csv`

| Column | Type | Units | Allowed / Example | Notes |
|---|---|---|---|---|
| `Month` | string | label (e.g., `Aug-25`) | e.g., `Aug-25` | Keep consistent labelling across months |
| `Capacity Market` | float | £/MW/yr | 0–20,000 | Annualised contribution |
| `Frequency Response` | float | £/MW/yr | 0–100,000 | Sum across FR services |
| `Wholesale` | float | £/MW/yr | 0–200,000 | Arbitrage revenue |
| `Balancing Mechanism` | float | £/MW/yr | 0–200,000 | BM earnings |
| `Reserve` | float | £/MW/yr | 0–50,000 | Quick Reserve earnings |
| `Imbalance` | float | £/MW/yr | -10,000–50,000 | Can be slightly negative |

**Validation:** Sum of streams = headline revenue (used in the report).

---

## 2) `monthly_spreads.csv`

| Column | Type | Units | Allowed / Example | Notes |
|---|---|---|---|---|
| `Month` | string | label | `August-2025` or `Aug-25` | Be consistent with `monthly_chart.csv` |
| `Average Daily day-ahead Spread (GBP/MWh)` | float | £/MWh | 0–200 | Average of (daily max – min) |
| `Average Daily intraday Spread (GBP/MWh)` | float | £/MWh | 0–200 | Same method for intraday |

---

## 3) `wholesale_prices_pivot.csv`

| Column | Type | Units | Allowed / Example | Notes |
|---|---|---|---|---|
| `start_time` | datetime | ISO/local | `2025-08-31 23:00:00` | Start of HH |
| `date` | date | ISO | `2025-08-31` | Derived from `start_time` |
| `time` | time | HH:MM:SS | `23:00:00` | 30-min cadence |
| `month` | string | label | `August`/`Aug-25` | Any consistent scheme |
| `intraday` | float | £/MWh | -200–400 | Half-hourly price |
| `day_ahead` | float | £/MWh | -200–400 | Half-hourly price |

**Counts:** 1488 rows for 31-day months (non-DST). DST can be 1466/1508 (see Edge Cases).

---

## 4) `residual_demand.csv`

| Column | Type | Units | Allowed / Example | Notes |
|---|---|---|---|---|
| `date` | date | ISO | `2025-08-31` |  |
| `time` | time | HH:MM:SS | `12:00:00` |  |
| `system_demand` | int | MW | 10,000–50,000 |  |
| `wind_generation` | int | MW | 0–20,000 |  |
| `wholesale_price` | float | £/MWh | -200–400 | Any consistent wholesale benchmark |
| `residual_demand` | int | MW | 0–40,000 | demand – wind – solar (if included) |
| `month` | string | label | `August`/`Aug-25` | Consistent scheme |

---

## 5) `offers_full.csv`

| Column | Type | Units | Allowed / Example | Notes |
|---|---|---|---|---|
| `datetime` | datetime | ISO/local | `2025-08-01 01:00:00` | HH timestamp of acceptance |
| `Price` | float | £/MWh | 0–300 | Accepted Offer price |
| `fuel` | string | enum | `Battery`, `CCGT` | Filter to these for comparison |
| `Line` | string/null | id | n/a | Optional metadata |
| `Size` | float | MW | >0 | HH accepted MW (use ×0.5 for MWh) |
| `date` | date | ISO |  | convenience |
| `time` | time | HH:MM:SS |  | convenience |

**Derived:** `energy_mwh = Size * 0.5` per row. Aggregate by month for volumes.

---

## 6) `fr_prices.csv`

| Column | Type | Units | Allowed / Example | Notes |
|---|---|---|---|---|
| `month` | string | `YYYY-MM`/label | `2025-08` | |
| `DCH` | float | £/MW/h | -10–20 | Dynamic Containment High |
| `DCL` | float | £/MW/h | -10–20 | Dynamic Containment Low |
| `DMH` | float | £/MW/h | -10–20 | Dynamic Moderation High |
| `DML` | float | £/MW/h | -10–20 | Dynamic Moderation Low |
| `DRH` | float | £/MW/h | -10–20 | Dynamic Regulation High (can be negative) |
| `DRL` | float | £/MW/h | -10–20 | Dynamic Regulation Low |

---

## 7) `quick_reserve_prices.csv`

| Column | Type | Units | Allowed / Example | Notes |
|---|---|---|---|---|
| `deliveryStart` | string | label | `August 2025` |  |
| `Positive Quick Reserve - Clearing Price` | float | £/MW/h | 0–20 | |
| `Negative Quick Reserve - Clearing Price` | float | £/MW/h | 0–20 | |

---

## 8) `waterfall.csv`

| Column | Type | Units | Allowed / Example | Notes |
|---|---|---|---|---|
| `Market` | string | label | `Wholesale` |  |
| `Change` | float | £/MW/yr | -50,000–50,000 | MoM change attributed to stream |

---

## 9) `manifest.json`

Minimal example:
```json
{
  "schema_version": "1.0",
  "month": "YYYY-MM",
  "files": {
    "monthly_chart.csv": {"last_updated": "YYYY-MM-DDTHH:MM:SSZ", "row_count": 13},
    "wholesale_prices_pivot.csv": {"last_updated": "YYYY-MM-DDTHH:MM:SSZ", "row_count": 1488},
    "residual_demand.csv": {"last_updated": "YYYY-MM-DDTHH:MM:SSZ", "row_count": 1488}
  }
}
```

---

## General rules
- **Do not** change column headers without updating this document and the SOP.
- Use **UK time consistently** (document if UTC). Handle DST as per Edge Case Playbook.
- Currency is **GBP** throughout; prices to whole pounds in prose, raw precision in data.

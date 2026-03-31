# Benchmark automation — Folder README

**Owner:** Modo Energy Research  
**Location:** `/Users/zachjennings/Library/CloudStorage/GoogleDrive-zach@modoenergy.com/Shared drives/Modo Energy Shared Drive/01 - Product/10 - Research/02 - Research Projects/Benchmark automation`

This folder is the **single source of truth** for monthly BESS GB benchmark inputs (CSVs), SOP docs, and example reports. The structure and naming below are required so the report generator can fetch the latest files automatically.

---

## 1) Folder structure
```
Benchmark automation/
├── SOP files/                    # Writing guides and process SOPs
│   ├── BESS_GB_Benchmark_Report_SOP.md
│   ├── GB_Energy_Markets_Explained.md
│   └── Report_Generation_SOP.md  # (this repo’s process — see template)
├── Monthly CSVs/                 # One subfolder per month (YYYY-MM)
│   ├── 2025-09/
│   │   ├── monthly_chart.csv
│   │   ├── monthly_spreads.csv
│   │   ├── wholesale_prices_pivot.csv
│   │   ├── residual_demand.csv
│   │   ├── offers_full.csv
│   │   ├── fr_prices.csv
│   │   ├── quick_reserve_prices.csv
│   │   ├── waterfall.csv
│   │   └── manifest.json         # sanity checks & metadata (see §4)
│   └── 2025-10/
│       └── ...
└── Example reports/              # Prior published PDFs for tone/style
    ├── 2025-08 — ME BESS GB Revenues rise to £60k_MW_year.pdf
    └── 2025-07 — ME BESS GB Battery revenues hit an 8‑month low.pdf
```

**Rules**
- Monthly folder names **must** be `YYYY-MM` (e.g., `2025-10`).
- Filenames are **fixed**; do not rename headers or add extra columns without updating this README and the SOP.
- Keep all inputs for a month in its subfolder. Do **not** mix months.

---

## 2) Required files per month

| File | Purpose | Minimal columns (case-sensitive) |
|---|---|---|
| `monthly_chart.csv` | Revenue stack by stream (annualised £/MW/yr) | `Month`, `Capacity Market`, `Frequency Response`, `Wholesale`, `Balancing Mechanism`, `Reserve`, `Imbalance` |
| `monthly_spreads.csv` | Day-ahead & intraday spread summary | `Month`, `Average Daily day-ahead Spread (GBP/MWh)`, `Average Daily intraday Spread (GBP/MWh)` |
| `wholesale_prices_pivot.csv` | Half-hourly DA & ID prices | `start_time`, `date`, `time`, `month`, `intraday`, `day_ahead` |
| `residual_demand.csv` | Demand / wind / price for residual-demand analysis | `date`, `time`, `system_demand`, `wind_generation`, `wholesale_price`, `residual_demand`, `month` |
| `offers_full.csv` | BM accepted prices & sizes for BESS and CCGT | `datetime`, `Price`, `fuel`, `Size`, `date`, `time` (optional: `Line`) |
| `fr_prices.csv` | Monthly FR clearing prices by product | `month`, `DCH`, `DCL`, `DMH`, `DML`, `DRH`, `DRL` |
| `quick_reserve_prices.csv` | Monthly Positive/Negative QR clearing prices | `deliveryStart`, `Positive Quick Reserve - Clearing Price`, `Negative Quick Reserve - Clearing Price` |
| `waterfall.csv` | Stream-by-stream monthly change (diagnostic) | `Market`, `Change` |
| `manifest.json` | Metadata + presence checks | See §4 template |

> If any required file is missing or columns differ, the generator **must** mark the affected section as *“no data for this section”* and proceed without fabricating values.

---

## 3) Naming & units
- Currency is **GBP**. Use full precision in CSVs; rounding is applied at write-time.
- Price units: `£/MWh` for wholesale & BM; `£/MW/h` for FR & Quick Reserve.
- Revenue units: annualised `£/MW/year` (a.k.a. `£k/MW/yr` when plotted).
- Time: half-hourly timestamps in local UK time or UTC — be consistent within a month.

---

## 4) `manifest.json` template
Create/update this JSON in each `YYYY-MM/` folder. It is used for freshness checks and guardrails.

```json
{
  "month": "2025-10",
  "files": {
    "monthly_chart.csv": {"last_updated": "2025-10-03T18:05:00Z", "row_count": 13},
    "monthly_spreads.csv": {"last_updated": "2025-10-03T18:05:00Z", "row_count": 13},
    "wholesale_prices_pivot.csv": {"last_updated": "2025-10-03T18:05:00Z", "row_count": 1488},
    "residual_demand.csv": {"last_updated": "2025-10-03T18:05:00Z", "row_count": 1488},
    "offers_full.csv": {"last_updated": "2025-10-03T18:05:00Z", "row_count": 7000},
    "fr_prices.csv": {"last_updated": "2025-10-03T18:05:00Z", "row_count": 13},
    "quick_reserve_prices.csv": {"last_updated": "2025-10-03T18:05:00Z", "row_count": 10},
    "waterfall.csv": {"last_updated": "2025-10-03T18:05:00Z", "row_count": 8}
  },
  "notes": "Set month to folder name. Counts are approximate checks only."
}
```

---

## 5) Monthly checklist (for data owners)
1. Create new folder `YYYY-MM` under `Monthly CSVs/`.
2. Export/upload each required CSV **with exact column names**.
3. Update `manifest.json` with month, `last_updated`, and `row_count`.
4. Drop any new/updated SOP doc or example report in the relevant top-level folders.
5. Ping the analyst: “Generate the **YYYY‑MM** report.”

---

## 6) Quality gates (what the generator will validate)
- Presence of all required files; schema matches this README.
- `monthly_chart.csv` contains **both current and previous month** rows.
- No obvious NA/NaN in key columns; timestamp counts ≈ 1488 HHs for full months.
- Units sanity: spreads within plausible bounds; FR/QR non-extreme unless justified by notes.

If a gate fails, the resulting report will include explicit *“no data for this section”* notes, and the issue will be listed in an Appendix.

---

## 7) Outputs
- Draft report: `Monthly CSVs/YYYY-MM/ME_BESS_GB_YYYY-MM_Report.md`
- Optional chart tables for Flourish: `Monthly CSVs/YYYY-MM/Charts/…`
- QA log (if used): `Monthly CSVs/YYYY-MM/qa_checks.json`

---

## 8) Ownership & support
- **Data uploads:** Research team
- **SOP upkeep:** Research + Analytics
- **Automation & parsing:** Analyst running the generator

Change anything? Update this README and the SOP at the same time.

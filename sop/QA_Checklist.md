# QA Checklist — ME BESS GB

**Updated:** 2025-09-16T12:54:48Z

## A. Pre‑flight
- [ ] Drive connected and path accessible
- [ ] Target month confirmed (`YYYY-MM` or `Current/manifest.json`)
- [ ] SOPs opened: Benchmark_Report_SOP.md, GB_Energy_Markets_Explained.md
- [ ] Example report reviewed for tone

## B. Inputs present
- [ ] monthly_chart.csv
- [ ] monthly_spreads.csv
- [ ] wholesale_prices_pivot.csv
- [ ] residual_demand.csv
- [ ] offers_full.csv
- [ ] fr_prices.csv
- [ ] quick_reserve_prices.csv
- [ ] waterfall.csv
- [ ] manifest.json (if used)

## C. Schema & sanity
- [ ] Column headers match Data Dictionary
- [ ] HH counts plausible (DST-aware)
- [ ] No critical NaNs; datatypes parse
- [ ] Units consistent (GBP; £/MWh vs £/MW/h)

## D. Calculations
- [ ] Headline revenue = sum of streams (monthly_chart.csv)
- [ ] MoM change matches per-stream deltas
- [ ] DA & ID spreads quoted from monthly_spreads.csv
- [ ] Residual demand metrics from residual_demand.csv
- [ ] BM: avg Battery vs CCGT Offer prices computed; volumes in MWh derived
- [ ] FR simple average computed; QR values confirmed

## E. Narrative
- [ ] Headline paragraph states level, MoM, single biggest driver
- [ ] Wholesale links spreads ↔ residual demand behaviour
- [ ] BM paragraph avoids claims not in data (e.g., in‑merit if absent)
- [ ] Ancillaries reflect FR/QR direction accurately
- [ ] Capacity & imbalance correctly briefed
- [ ] Any missing data sections explicitly say “no data for this section”

## F. Output
- [ ] File saved to `Monthly CSVs/YYYY‑MM/ME_BESS_GB_YYYY‑MM_Report.md`
- [ ] (Optional) Charts/ tidy CSVs exported for Flourish
- [ ] Appendix lists data notes & any gaps

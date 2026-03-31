# Edge Case Playbook — ME BESS GB

**Updated:** 2025-09-16T12:54:48Z

## 1) Daylight Saving Time (DST)
- UK DST can yield **46** (spring forward) or **50** (fall back) HH days.
- Expected HH counts: 1466/1488/1508 depending on month.
- **Action:** Do not resample. Report actual counts; volatility and negative-hour counts should be interpreted with this context.
- **Phrase:** “Counts reflect DST-adjusted half-hour totals for the month.”

## 2) Partial month / late data
- If a file covers only a subset of days, **state it** and mark sections relying on missing days as *“no data for this section”* if materially impacted.
- Do not extrapolate or annualise beyond what `monthly_chart.csv` already annualises.

## 3) Missing file or column mismatch
- List the missing artifact in Appendix → Data notes.
- Generate the report; in affected sections write: *“no data for this section”*.
- Do not guess values from other months.

## 4) Negative or extreme prices
- FR/QR can be negative (especially `DRH`). Wholesale can be <£0 during high renewables.
- **Action:** Keep values, but flag extremes >±3σ as notes; do not cap.

## 5) BM dataset scope
- If `offers_full.csv` lacks Bid/flag detail, limit to **Offer** prices/volumes for Battery & CCGT.
- **Phrase:** “We report accepted Offer prices and indicative volumes; full in‑merit rates not available in this dataset.”

## 6) Timezone alignment
- Ensure `wholesale_prices_pivot` and `residual_demand` timestamps align. If not, state the basis and avoid hour-by-hour joins in the prose.

## 7) Bank holidays & events
- If outliers coincide with bank holidays or system events and are visible in the CSVs, mention them factually. Do not infer causes not present in the data.

## 8) Units & rounding
- Prose: round to nearest £/MWh and one decimal for £k/MW/yr.
- Charts/tables for Flourish: keep full precision.

## 9) Validation thresholds (soft)
- DA/ID spreads: 0–200 £/MWh.
- FR/QR clearing: 0–15 £/MW/h (can be negative for DRH).
- BM offer prices: 0–300 £/MWh.
- Residual demand: 0–40 GW.

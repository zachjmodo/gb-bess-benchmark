# Report Generation SOP — ME BESS GB (Monthly)

> **Goal:** Produce a publish-ready monthly benchmark report **only** from the inputs in `Benchmark automation/` (Google Drive). If any source is missing or malformed, clearly write *“no data for this section”* — never fabricate data.

---

## 0) Pre-flight
1. **Access**: Ensure Google Drive is connected to the workspace and the top-level folder path is accessible. If not, stop and notify.
2. **Scope**: Confirm the target month `YYYY‑MM` (from the request). If absent, pick the most recent subfolder under `Monthly CSVs/` (lexicographic max) and record the choice.
3. **Read SOPs & style**: Open the latest:
   - `SOP files/BESS_GB_Benchmark_Report_SOP.md` (writing rules)
   - `SOP files/GB_Energy_Markets_Explained.md` (market concepts)
   - A recent PDF from `Example reports/` for tone/structure.

Document any version or date on these files to cite in the draft.

---

## 1) Locate & validate inputs
1. Navigate to `Monthly CSVs/YYYY‑MM/`.
2. **Required files** (exact names):
   - `monthly_chart.csv`
   - `monthly_spreads.csv`
   - `wholesale_prices_pivot.csv`
   - `residual_demand.csv`
   - `offers_full.csv`
   - `fr_prices.csv`
   - `quick_reserve_prices.csv`
   - `waterfall.csv`
   - `manifest.json` (optional but recommended)
3. **Schema checks** (halt-on-fail for each section, not entire report):
   - Column names match the README table.
   - Row counts plausible: HH series ≈ 1488 per full month; monthly tables ≥ 12 rows.
   - No critical columns entirely null; datatypes parse (timestamps, numerics).
4. **Manifest checks** (if present): month matches folder; timestamps within the last 7–10 days of month-end; record `row_count` comparisons.

If any check fails, log it to **Appendix → Data notes** and mark the relevant report section as *“no data for this section”*.

---

## 2) Core calculations
> Keep everything reproducible; prefer simple groupbys/means. Do not over-derive beyond what the CSVs support.

### 2.1 Headline revenue & drivers
- From `monthly_chart.csv`:
  - **Headline** = sum of streams for target month (annualised £/MW/yr).
  - **MoM** = (current month total – previous month total) / previous month total.
  - **Driver deltas** = per‑stream (current – previous) to attribute change.

### 2.2 Wholesale
- From `monthly_spreads.csv` (target month): day‑ahead and intraday average daily spreads (GBP/MWh).
- From `wholesale_prices_pivot.csv` (HH):
  - Optional: min/mean/max prices, count of **negative** hours, and a simple daily **volatility index** = `std(prices) / mean(prices)`.

### 2.3 Residual demand
- From `residual_demand.csv`:
  - Monthly mean residual demand (MW).
  - % of HH with residual demand **<10 GW** and **<12 GW**.
  - Qualitative: identify weeks with the lowest residual demand and link to price floors.

### 2.4 Balancing Mechanism
- From `offers_full.csv`:
  - Filter accepted **Offers** for `fuel in {"Battery","CCGT"}`.
  - Compute **volume (MWh)** = `Size (MW) * 0.5` per HH; sum per month.
  - Compute **avg accepted price** per fuel (simple mean unless a volume‑weighted field exists).
  - Report battery vs CCGT differential (CCGT – BESS). If volume is partial or metadata is unclear, state limitations and avoid extrapolation.

### 2.5 Frequency response
- From `fr_prices.csv` (target month row): list `DCH, DCL, DMH, DML, DRH, DRL` and a simple average across services.

### 2.6 Reserve (Quick Reserve)
- From `quick_reserve_prices.csv` (target month): Positive & Negative QR clearing prices. Note any known eligibility/requirement changes only if present in an attached SOP — do not infer.

### 2.7 Capacity Market & imbalance
- From `monthly_chart.csv`: pick out the capacity and imbalance bars for the month. No further derivation.

---

## 3) Drafting the report (narrative-first)
Follow the tone of the latest PDF in `Example reports/`. Use the SOP phrasing patterns where applicable. Sections:

1. **Headline paragraph** — revenue level, MoM change, and the single biggest driver.
2. **Wholesale markets** — spreads vs last month; whether extremes returned; link to residual demand behaviour.
3. **Balancing Mechanism** — dispatch activity & price competitiveness vs CCGT; mention constraint‑driven days **only** if visible in the data you have.
4. **Ancillary services** — FR stability/changes; Quick Reserve trend.
5. **Capacity & imbalance** — brief noting of contribution.
6. **Summary/Outlook** — 3–5 sentences tying spreads → opportunity → revenue composition.

> Where data is missing for a section, write **exactly**: *“no data for this section”*.

---

## 4) Evidence & citations
- Cite **which CSV** each numeric statement comes from. For example: “(monthly_spreads.csv)”.
- When echoing phrasing from SOP docs or example PDFs, cite the doc name and date.
- Do **not** claim external context unless a linked SOP provides it.

---

## 5) QA before handoff
1. **Numbers cross-check**: Verify headline total equals sum of streams. Recompute MoM; ensure sign and magnitude align with per‑stream deltas.
2. **Rounding**: Prices to whole pounds where appropriate; revenues to one decimal (e.g., £59.5k/MW/yr). Keep raw precision in calculations, round only in prose.
3. **Consistency**: Unit labels present; month name consistent; no contradictory statements.
4. **Gaps**: Confirm every missing piece is explicitly marked *“no data for this section”*.
5. **File outputs**: Save to `Monthly CSVs/YYYY‑MM/ME_BESS_GB_YYYY‑MM_Report.md`.

---

## 6) Optional chart data (Flourish)
If requested, export tidy CSVs into `Monthly CSVs/YYYY‑MM/Charts/` with clear headers matching Flourish templates (e.g., revenue stack, spreads, FR by service, QR prices, BM price comparison).

---

## 7) Handoff note (template)
```
Report generated from: Monthly CSVs/YYYY‑MM
Inputs present: [list]
Sections marked "no data": [list]
Known limitations: [bullets]
Ready for editorial: Yes/No
```

---

## 8) Change control
- Update this SOP when schemas or phrasing rules change.
- Keep the README and SOP in sync with any new files or renamed columns.

**End of SOP**

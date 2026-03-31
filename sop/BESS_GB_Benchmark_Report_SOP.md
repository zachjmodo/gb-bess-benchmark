# Benchmark Report Writing SOP (BESS GB)

## 0) One-paragraph summary (write this last)
Start with the headline revenue (annualised £k/MW/year), the month-on-month change, and the single biggest driver. The summary should be one short paragraph, similar to the example reports.

## 1) Inputs to compute from CSVs (must-haves)
- Headline: ME BESS GB index (annualised £k/MW/yr), split by: Wholesale, Balancing Mechanism, Frequency Response, Reserve (Quick Reserve), Capacity Market, Imbalance.
- Wholesale: Day-ahead and Intraday price spreads; daily min/max; negative hours; residual demand (demand – wind – solar).
- Renewables & demand: Wind averages and peaks; solar peaks; peak/min demand; residual-demand distribution.
- BM: Dispatch volume by Bids/Offers (energy vs system-flagged), in-merit dispatch rate, accepted Offer prices for BESS vs CCGT.
- Ancillaries: Clearing prices for DC/DM/DR (High/Low), Quick Reserve (Positive/Negative).
- Capacity Market: Monthly payment equivalent.

## 2) Section order and what to say

### A) Revenues overview
Give the headline and month-on-month change. Note context vs recent range (lowest/highest in period, below or above average). Attribute the move to the main contributing markets. Keep this to a short paragraph.

### B) Wholesale markets
Present spreads (day-ahead and intraday) and whether they were near extremes. Explain the driver using residual demand and renewables. Keep the writing close to the example reports: short paragraphs, straightforward narrative, limited statistics.

### C) Balancing Mechanism
Report dispatch volume and in-merit dispatch rate if available. Compare accepted Offer prices for BESS vs CCGT. Mention when batteries were cheaper and how that affected competitiveness. Focus on describing changes clearly without over-explaining.

### D) Frequency response (DC/DM/DR)
State the level and direction of clearing prices. Highlight any changes in specific services and link to changes in wholesale market conditions if evident.

### E) Reserve (Quick Reserve)
Note the price levels and trends. Mention eligibility or requirement changes only if directly supported by the data or provided notes. Keep language factual and concise.

### F) Capacity Market
Mention when Capacity Market payments are unusually low or high versus history. Keep this short.

### G) Close / What changed vs last month
Summarise the main drivers in one short paragraph. Connect residual demand to spreads, to revenue changes across markets. Match the length and tone of the example reports.

## 3) Writing rules
- Do not use bold text in the report body.
- Do not include citations or source references.
- Each section should be one to three short paragraphs, in line with the example reports.
- Use clear, direct sentences. Avoid filler or speculation.
- When data is missing, write exactly: “no data for this section”.

## 4) Length guidance
Each section should be similar in length to the corresponding section in the example reports: a few paragraphs with enough detail to explain the numbers but not extended analysis. The full report should be roughly one to two pages of text when compiled.

## 5) QA before handoff
- Verify headline total equals sum of streams.
- Recompute MoM; ensure sign and magnitude align with per-stream deltas.
- Rounding: Prices to whole pounds, revenues to one decimal (£59.5k/MW/yr). Keep raw precision in calculations, round only in prose.
- Confirm every missing piece is explicitly marked “no data for this section”.
- Save final draft to the Monthly CSVs folder for that month.

End of SOP.

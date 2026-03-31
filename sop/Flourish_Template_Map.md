# Flourish Template Map — ME BESS GB

**Updated:** 2025-09-16T12:54:48Z

> Replace `TEMPLATE_ID_*` with your actual Flourish template IDs when ready.

## 1) Revenue stack by stream
- **Template:** Stacked column (TEMPLATE_ID_REVENUE_STACK)
- **Schema (wide):** Month, Capacity Market, Frequency Response, Wholesale, Balancing Mechanism, Reserve, Imbalance  
- **Alt schema (tidy):** Month, Stream, Value
- **Source:** monthly_chart.csv

## 2) Wholesale spreads (DA & ID)
- **Template:** Multi-line (TEMPLATE_ID_SPREADS)
- **Schema:** Month, DayAheadSpreadGBPperMWh, IntradaySpreadGBPperMWh
- **Source:** monthly_spreads.csv

## 3) FR clearing prices by service
- **Template:** Multi-line or grouped column (TEMPLATE_ID_FR)
- **Schema (tidy):** Month, Service (DCH/DCL/DMH/DML/DRH/DRL), PriceGBPperMWhh
- **Source:** fr_prices.csv

## 4) Quick Reserve prices
- **Template:** Dual-line (TEMPLATE_ID_QR)
- **Schema:** Month, PositiveQR, NegativeQR
- **Source:** quick_reserve_prices.csv

## 5) BM price comparison (Battery vs CCGT)
- **Template:** Line (rolling avg) or scatter (TEMPLATE_ID_BM_PRICES)
- **Schema (tidy):** Date, Fuel (Battery/CCGT), AcceptedOfferPriceGBPperMWh
- **Source:** offers_full.csv (derived tidy table)

## 6) Residual demand vs intraday price (context)
- **Template:** Scatter with size (TEMPLATE_ID_RESIDUAL)
- **Schema:** DateTime, ResidualDemandMW, IntradayPriceGBPperMWh, (optional) WindMW
- **Source:** residual_demand.csv + wholesale_prices_pivot.csv (join on HH if aligned)

## Notes
- Keep headers stable month-to-month.
- Export tidy CSVs to `Monthly CSVs/YYYY‑MM/Charts/` alongside the report MD.

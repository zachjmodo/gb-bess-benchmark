# GB Energy Markets — Explained (Quick Ref)

**Day-ahead (N2EX)** – Daily auction for physical delivery D+1. Widely used benchmark for **price spreads** used in your reports.

**Intraday (EPEX SPOT)** – Continuous and auction trading to rebalance positions closer to real time. GB intraday is highly liquid and provides the **RPD index** reference.

**Balancing Mechanism (BM)** – NESO’s primary real-time tool to balance supply and demand in 30-min periods, via **Bid/Offer Acceptances (BOAs)**.  
• **Offers**: turn **up** (increase generation / reduce demand). **Bids**: turn **down** (reduce generation / increase demand).  
• **System-flagged vs energy-flagged**: actions for **non-energy/system** reasons (e.g., constraints) are flagged and treated differently in imbalance price formation.

**Imbalance price (System Price)** – Reflects the marginal cost of balancing actions when the system is **short** (NIV > 0) or **long** (NIV < 0).

**Dynamic frequency response (DC/DM/DR)** –  
- **DC**: post-fault.  
- **DM**: fast pre-fault for volatile periods.  
- **DR**: slower pre-fault.  
Clearing prices can go **negative** when the service is used to buy energy (e.g., DR-High during low wholesale prices).

**Reserve (Quick Reserve)** – New fast reserve services: **Positive QR** (turn-up headroom) and **Negative QR** (turn-down footroom). Prices and eligible providers evolve; Non-BM participation expands market depth.

**Capacity Market** – Ensures adequacy by paying assets for being available in stress events; monthly payments can be small vs merchant revenues and vary by auction clearing price.

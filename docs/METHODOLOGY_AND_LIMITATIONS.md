# Methodology, model boundaries, and open audit items

## Research question
How did the **conditional maximum affordable FOB Singapore diesel purchase threshold** implied by Sydney wholesale references change in 2023-2025 under a fixed, hypothetical importer cost structure?

## Workflow
1. Read AIP diesel TGP workbook (private analysis only; the workbook and results derived from it are not in this package); audit daily observations and calculate Friday-ending weekly means.
2. Align each weekly observation to the latest RBA AUD/USD fix **on or before** that Friday (maximum 3 calendar days).
3. Remove assumed 10% GST; convert A$/L to USD/MT using assumed 0.835 kg/L.
4. Attach a **provisional** duty schedule effective on the reference date (not actual customs-entry date).
5. Apply explicit FOB purchase, freight, insurance, losses, duty, port, terminal, wholesale discount and financing assumptions. Solve algebraically for FOB threshold at target contribution.
6. Reconcile threshold with the cargo contribution engine. Perform scenario sensitivity and descriptive Shapley allocation.

## Findings permitted
- Conditional threshold changes across time and scenarios.
- Arithmetic attribution of those changes to TGP, FX and provisional duty.
- Deterministic cost and downside sensitivity.

## Findings NOT permitted
- Historical executable arbitrage, observed FOB price, realized cargo P&L, trade signals, statistically estimated tail risk, or proof of tax eligibility.

## Open issues / priority
**BLOCKER for publishable commercial conclusions:** independently verify the historical statutory rates, tariff classification, customs-entry timing, dutiable litres and recoverable GST treatment.
**BLOCKER for historical arbitrage claims:** obtain licensed FOB Singapore and freight quotations aligned to cargo dates and specifications.
**Material model assumptions:** 0.835 kg/L density, 10% GST, freight and terminal costs, 0.15% losses, wholesale discount, 30 financing days, product-only financing.
**Timing:** weekly TGP and FX are contemporaneous references, not physical purchase/arrival/sale dates.
**Double counting:** terminal cost is an expense; wholesale discount is a price adjustment; duty is explicit cost. The legacy `net_revenue_usd_per_delivered_mt_scenario` field is *net-of-duty display*, not accounting revenue.
**Sensitivity:** repeated weekly deterministic perturbations do not constitute independently observed freight or financing changes.
**Attribution:** Shapley allocation is arithmetic, not causal, and pairs 52 ordinal weeks across years.
**Architecture:** `historical_research.py` currently duplicates the bridge algebra in float arithmetic. Both are regression-tested, but future refactoring should make the Decimal bridge the single calculation authority before modifying formulas.

## Customs duty timing limits (v1.2)
The duty rate is looked up from the customs entry date because Customs Act 1901 s132(1) fixes the rate at entry for home consumption (text verified verbatim). The model does not represent s132B declared-period quotas (which can move the applicable rate to the rate after a declared period), warehousing (s132(3)), or goods under s71 or s68(1)(e) (s132(4)-(5)). The entry date is a scenario input; it is not advice on when to enter goods.

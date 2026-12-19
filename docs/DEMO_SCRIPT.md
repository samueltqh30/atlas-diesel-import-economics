# Interview demo script (about 4 minutes)

**Framing (20 s).** "This is a hypothetical Singapore to Sydney gasoil cargo on public data. It screens whether a hypothetical contribution target is cleared. It is not a trade, a margin, or an arbitrage claim."

1. **Workbench (60 s).** Point to the amber banner and the units on every input. "Defaults are round illustrative numbers, not quotes. If I type a quote it becomes USER-ENTERED, UNVERIFIED." Read the KPI row: financing-adjusted contribution, then max FOB, max freight, min sale, required spread. "Each boundary is solved through the engine and substituted back; the residual is cents."
2. **Adjust freight (30 s).** Change freight from 20 to 60. Max FOB falls about USD 40 per MT; contribution falls by the same. "Freight is unsupported here; I only have a licensed-data gap, so I show it as the first quote to get."
3. **Adjust offtake (30 s).** Raise the discount to TGP from 8 to 25. "Sale price is a posted list price minus a discount; the ACCC notes few sales occur at TGP."
4. **Risk page (45 s).** Heatmap: current marker versus the amber target contour. Tornado: "FX swing dominates because sale is AUD-priced and cost is USD; no probabilities attached."
5. **GST funding (60 s).** Page 3: paid at entry versus deferred. Say: "GST is a liquidity item, closing cash is identical, deferral eligibility is assumed. Duty is the real, non-recoverable cost." Quote peak-funding figures only from the dashboard you are running, not from this script.
6. **Limits (30 s).** "TGP is a list price, the benchmark is a quarterly five-city proxy, freight and terminal are unsupported, customs entry timing and dutiable quantity need a broker. No result authorises capital."

Likely questions: why is the FX effect so large (AUD revenue, USD cost); what would you get first (executable FOB, offtake price, freight); what is not modelled (hedging, demurrage, credit limits, basis risk).

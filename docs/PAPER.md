---
title: "Project ATLAS: Import-Parity Bounds for a Singapore–Sydney Gasoil Cargo, 2023–2025"
subtitle: "What public data can and cannot say about a hypothetical 35,000 MT cargo"
author: "Independent student research, National University of Singapore (Chemical Engineering). Not peer reviewed. Not professional trading experience."
date: "December 2026 · portfolio release v1.4.0 · model version 0.3.0"
geometry: margin=2.2cm
fontsize: 10.5pt
colorlinks: true
linkcolor: black
urlcolor: blue
header-includes:
  - \usepackage{booktabs}
  - \usepackage{float}
  - \floatplacement{figure}{H}
  - \usepackage{etoolbox}
  - \AtBeginEnvironment{longtable}{\footnotesize}
---

# Abstract

I model a **hypothetical** 35,000 MT cargo of 10 ppm gasoil loaded in Singapore and sold in Sydney, 2023–2025, using public data only. The study compares two quantities that are easily confused. The *observed benchmark spread* is Sydney's terminal gate price (TGP, ex-GST, ex-duty) minus the ACCC's published Singapore Gasoil 10 ppm quarterly average; over twelve quarters it averaged 17.3 A cents per litre (cpl). The *required commercial spread* is what a stated cost stack, loss, financing and a target contribution demand between the benchmark and the Sydney price: 8.1 cpl at the base stack and 14.1 cpl under a coherent full-cost stress. The observed spread exceeds the required spread in every quarter under every named scenario, but the gap is *not* missing cost, not a margin and not evidence of arbitrage: freight, premium and offtake discount are unsupported placeholders, and TGP is a posted list price, not a realised sale price.

Three findings are robust enough to matter to a physical trader. (1) Duty is a fixed amount per litre (33% of ex-GST TGP in 2025), so the maximum affordable FOB is geared to TGP at about 1.63 times. This is an arithmetic property, not an empirical discovery, but it explains why the ceiling fell 18.3% while TGP in USD fell 11.3%. (2) GST is a liquidity item: paying it at entry raises peak funding by 9.8%, but changes financing cost by only \$10,156–\$16,503 (hypothetical timing); duty is 34% of peak funding. (3) Indexation steps in the duty rate create a *conditional* timing exposure of \$52,107–\$502,466 per cargo whose existence depends on customs-entry timing and dutiable quantity that I could not verify. I also set out what I could not establish and the data a trader would need to commit capital.

**Status of the conclusions.** Every conclusion below is conditional. The spread comparison depends on TGP being realisable (less a discount) and on a quarterly retail-component benchmark standing in for a Singapore cargo price. The cushion of observed over required spread, and the result under the full-cost stress, describe the gap between two stated constructions; they are not margins, not missing costs and not evidence that a cargo would clear. Duty gearing is conditional on the fixed per-litre duty design and the stated stack; the GST results on hypothetical timing and assumed deferral eligibility; the indexation exposure on unverified customs treatment.

*Versions.* This paper belongs to **portfolio release v1.4.0** (the packaged paper, memo, factsheet, deck, figures and repository). It reports results from **model version 0.3.0** (the cost-stack configuration and engines). The two numbers are independent: the portfolio release changes when documents change; the model version changes only when an assumption or engine calculation changes.

# 1. Question, scope and transaction

A physical trader weighing an import asks: *what can I pay at the load port, what freight can I bear, and what must I realise at the discharge port?* ATLAS answers these as **decision boundaries** (maximum FOB, maximum freight, minimum selling price) given a stated cost stack; they are screening thresholds, not forecasts or quotes. The framing this version adds is import parity: a cargo can only clear if the Australian realisable price exceeds the Singapore benchmark by at least the cost of moving, taxing, financing and delivering the product.

![Transaction and the two spreads. The observed spread bundles every stage plus margin and basis; the required spread is the transaction-specific sum of the costs and target.](figures/fig0_transaction_schematic.png){width=100%}

Four quantities are kept apart throughout:

| Quantity | Definition | Status |
|---|---|---|
| Observed benchmark spread | TGP ex-GST ex-duty minus ACCC Gasoil 10 ppm (cpl) | Observed (quarterly) |
| Required commercial spread | TGP ex-duty minus maximum FOB per delivered MT, from the cost stack, loss, financing and target contribution | Model, stack-dependent |
| Indicative spread cushion | Observed minus required | Descriptive only; **not** profit, **not** missing cost |
| Executable transaction margin | Needs executed FOB with premium, actual freight and realised offtake price | **Not computable** |

*Not claimed:* historical FOB quotes, realised profit, executable arbitrage, or trading experience. An earlier internal draft said the model "overstated purchasing capacity by about \$60/MT"; that claim is withdrawn, as the observed spread cannot be read as a measure of missing cost.

## 1.1 How ATLAS evolved

ATLAS began as an attempt at a *historical arbitrage analysis*: compute, week by week, the highest FOB Singapore price at which a Singapore-to-Sydney diesel cargo would have cleared against Sydney's wholesale price, and read the result as an opportunity. An independent review of that version found that this reading could not be defended: the Sydney price was a list price, freight, premium and discount were placeholders, a duty-exclusive sale-price placeholder produced a misleading contribution, no Singapore benchmark was used, and the results contained an unsupported claim about overstated purchasing capacity. The project was therefore reframed. It now treats the model as a conditional import-parity and risk framework: it compares an observed benchmark spread with a transaction-specific required spread, grades every input by evidence, shows what is observed, derived or assumed, and reports structural risks (duty gearing, GST and duty liquidity, indexation timing) that do not depend on the unsupported inputs. The maximum-FOB, maximum-freight and minimum-sale-price calculations are retained as screening boundaries. Each change is recorded in `DECISIONS.md`.

# 2. Data and evidence

Each input is graded: **A** primary statutory or official source; **B** official data series; **C** licensed third-party; **D** industry-supported hypothesis; **E** unsupported placeholder.

* **Sydney TGP.** AIP terminal gate price data [6], converted ex-GST ($\div 1.10$). The ACCC notes that few wholesale transactions occur at TGP [1], so it is a reference list price. Whether it overstates the realisable price is the largest unresolved pricing-basis question (Section 5).
* **FX.** RBA AUD/USD [7], weekly (Friday) matching.
* **Duty.** Seven A\$/L steps (0.460 from 29 Sep 2022 to 0.516 from 4 Aug 2025), each checked against the corresponding Australian Border Force notice [2] and the ATO historical rates workbook [3].
* **Singapore benchmark.** The ACCC's quarterly "Gasoil 10 ppm" figure [1] (CC BY 4.0): twelve consecutive quarters. **9 are read directly from the ACCC report for that quarter; 3 are derived** (2024Q2, 2024Q3, 2024Q4), by subtraction from a published change or by a financial-year mean constraint, with a rounding uncertainty of up to about 0.2–0.4 cpl (Appendix A). I looked for direct figures for the derived quarters: the September-2024 report's chart implies about 86.6 cpl for 2024Q3 (my derivation: 86.3), but the text does not state the value, so it remains derived. The series is the ACCC's *five-city retail-diesel component*, an Argus-derived quarterly average. It is not a Sydney-specific nor an executable price.
* **Costs.** Freight, terminal, quality premium, offtake discount and similar items are not observed. No TC7 series, offtake price or premium quote was obtainable without payment, and none was bought. They are Level D/E ranges (Appendix B). No balancing item is added to force a match. Port and terminal costs enter as a combined USD 16 per delivered MT (port 4, terminal and wharfage 12), an **unverified composite commercial assumption**. Published marine dues reconstructed from one 2025 Port Authority of NSW schedule come to roughly USD 0.6 to 0.8 per MT, and indicative wharfage to about USD 2 to 2.4; agency, tugs, mooring, terminal throughput and storage have no public tariff, so the gap is not evidence that the allowance is excessive.

# 3. Method

**Reverse-FOB bridge.** With loaded volume $V_l$ = 35,000 MT, delivered volume $V_d = V_l(1-\ell)$ ($\ell$ = 0.15% loss), density 0.835 kg/L at 15°C, AUD/USD $x$, TGP $P$ (USD per delivered MT, ex-GST), wholesale discount $D_w$, duty $T$ (USD per delivered MT), non-FOB costs $C$, target contribution $\pi$ per loaded MT, funding rate $r$ and $d$ financed days:

$$F_{\max}=\frac{V_d\,(P-D_w-T)-C-\pi V_l}{V_l\,(1+r\,d/365)}\qquad\text{(USD per loaded MT)}$$

Duty is charged on delivered volume in the base scenario (an assumption; the dutiable-quantity basis is unresolved, Section 5). A reconciliation step recomputes contribution from $F_{\max}$ and must return $\pi$.

**Spread conversion.** The required spread is $P - T - F_{\max}V_l/V_d$ converted to A cpl at the quarter's mean exchange rate, so it is directly comparable with the observed spread.

**Pricing-window alignment (primary: contemporaneous).** The primary specification compares the quarterly ACCC average with the mean Sydney TGP over the *same* calendar quarter. I report windows shifted by 7 and 11 days as sensitivities. The ACCC applies an 11-day lag when comparing gasoil with *retail* prices [1]; that is a retail-pass-through convention and is not evidence for any lag between Singapore and Sydney TGP. I did not pre-specify a TGP lag, so I do not choose one: selecting the lag that minimises dispersion over twelve quarters would be in-sample fitting.

**GST.** A tax ledger values the importation as customs value plus duty plus international freight and insurance [4,5], applies 10% GST, and compares payment at entry with an eligible deferral. Credit and remittance days are hypothetical; eligibility for deferral is assumed, not confirmed. Closing cash must equal operating contribution in every scenario, so GST cannot create or destroy value.

**Named scenarios.** The earlier low/high envelope set every item to its extreme at once. Those corners are not coherent commercial states (for example, the maximum discount to list together with the maximum premium over the benchmark). I replaced them with four named scenarios whose values lie inside the documented ranges (Appendix B): base; tight freight and port delay (freight \$40/MT, terminal \$18/MT, \$30,000 delay allowance); off-list offtake (discount \$25/MT); and full-cost stress (the first plus a \$8/MT quality premium and a \$20/MT discount). The deterministic all-low/all-high envelope remains in the data files for reference, but it is a range of assumptions, not a confidence interval.

# 4. Results

## 4.1 Observed against required spread

![Observed spread (blue, same-quarter) against the spread required by three named stacks. Open markers: ACCC value derived. Dotted/dashed: Sydney window shifted 7/11 days. Units: A cpl, ex-GST, ex-duty.](figures/fig1_observed_vs_required_spread.png){width=96%}

Same-quarter, the observed spread averages 17.3 cpl (sample s.d. 1.8; range 14.3–20.1). The base required spread is 7.9–8.5 cpl. The cushion of observed over required is therefore 9.1 cpl on average at the base stack (s.d. 1.9; 6.2 to 12.2). Under the named scenarios:

| Scenario | Mean required (cpl) | Mean cushion (cpl) | Cushion range (cpl) |
|---|---|---|---|
| Base stack | 8.1 | 9.1 | 6.2 to 12.2 |
| Tight freight and port delay | 11.5 | 5.7 | 2.8 to 8.9 |
| Off-list offtake | 10.3 | 7.0 | 4.1 to 10.1 |
| Full-cost stress | 14.1 | 3.2 | 0.2 to 6.5 |

*Observed minus required spread, same-quarter alignment, by named scenario. The cushion is descriptive.*

**How to read it (conditionally).** Provided TGP is a fair proxy for the realisable price and the ACCC series for the cargo benchmark, a coherent full-cost stress still leaves a positive cushion on average (lowest 0.2 cpl, in a quarter whose ACCC value is derived). That does not demonstrate arbitrage, and the stress case is itself a hypothetical built from unsupported inputs, not an estimate of actual costs. It says only that, if costs were as high as the stress case, the benchmark spread is still wider than the model needs; the remainder could be an unmodelled premium, a larger realised discount to the TGP list price, higher freight than any named scenario, margin earned by the market, or timing and basis effects between a quarterly retail-component average and a Sydney list price. These explanations cannot be separated with the data available. The all-corners envelope (3.5–24.7 cpl) contains the observed value in 12 of 12 quarters, but its width makes it uninformative as a test.

![Required spread at 2025Q3 when each item moves alone to its low and high bound. Labels give low / base / high and units.](figures/fig2_required_spread_range_by_item.png){width=96%}

Each \$10 per MT of added cost is worth about 1.27 cpl, and one cpl corresponds to about \$7.9 per delivered MT. The largest swings come from freight and the offtake discount, and the discount is a Level E input. Of the evidence a trader would buy first, a freight and offtake-price series would reduce the required-spread uncertainty most.

**Lag sensitivity.** Same-quarter is the headline because it needs no assumption. For reference:

| Sydney window | Mean (cpl) | Sample s.d. | Corr. with quarterly change in benchmark |
|---|---|---|---|
| Same quarter | 17.3 | 1.8 | -0.51 |
| Shifted 7 days | 17.1 | 1.4 | +0.16 |
| Shifted 11 days | 16.9 | 1.7 | +0.37 |

The mean is insensitive to the window (16.9–17.3 cpl). The same-quarter spread is negatively related to the quarter's change in the benchmark, which is what slow pass-through of benchmark moves into Sydney prices would produce, but twelve quarterly points cannot establish that, nor identify weekly transmission, and I do not rely on it. Restricting to the 9 directly observed quarters gives 17.4 cpl against 16.9 for the derived ones.

## 4.2 Duty gearing: an identity with a commercial implication

Because duty $T$ is a fixed amount per litre, a given percentage move in TGP moves the part of the price left after duty by more. Two elasticities should be distinguished:

* The **ex-duty residual elasticity**, $P/(P-T)$, depends only on the duty share.
* The **full financed maximum-FOB elasticity**, from the bridge, also reflects freight, losses, the discount, financing and the target contribution, all of which are subtracted before FOB. Computed by raising TGP 1% in the engine with everything else fixed, it is slightly larger.

| Year | TGP (USD/MT) | Duty share of ex-GST TGP | Residual elasticity | Full max-FOB elasticity | Mean max FOB (USD/MT) |
|---|---|---|---|---|---|
| 2023 | 1,330 | 28.7% | 1.40 | 1.50 | 882 |
| 2024 | 1,256 | 31.4% | 1.46 | 1.57 | 796 |
| 2025 | 1,180 | 33.4% | 1.50 | 1.63 | 721 |

*Annual means of weekly values, base stack. Elasticities rise as TGP falls because the fixed deductions become a larger share.*

Between 2023 and 2025 mean TGP in USD per MT fell 11.3% while the mean maximum FOB fell 18.3% (a ratio of 1.62), a fall of \$162/MT. The relation is exactly linear in $P$ and $T$, so the ratio is a consequence of the formula, not a finding; about \$12/MT of the fall comes from duty rising in USD terms (+12.2/MT, as indexation outpaced the weaker Australian dollar) and the rest from lower TGP. The commercial implication is the useful part: **a cargo priced against a fixed per-litre tax is a geared position on the destination price.** A 1% fall in Sydney TGP removes about 1.6% of the affordable FOB, so a buyer who fixes an FOB-linked price before selling is exposed more than one-for-one, and the exposure rises when prices are low. It argues for pricing the sale and the purchase on a common window, or hedging the destination price, rather than treating duty as a pass-through.

## 4.3 GST is liquidity; duty is the cost

![Left: peak funding by component in the reference week (illustrative FOB of \$700/MT, a placeholder, not a quote). Right: the financing cost of each case under hypothetical timing.](figures/fig3_peak_funding.png){width=88%}

In the reference week (2025-02-07) the value of taxable importation is \$38,613,210 and import GST \$3,861,321. Paying GST at entry lifts peak funding from \$39,327,370 to \$43,188,690 (+9.8%). The financing-cost difference is only \$10,156–\$16,503 (credit period 30 to 45 days or more; hypothetical), and recoverable GST is not an economic cost. Duty (\$13,360,710, 34% of peak funding) is the large non-product item and is not recoverable. Deferral requires importer eligibility that I have assumed but not confirmed. For a trader the decision that matters is therefore the credit line needed to carry duty and tax before the sale is collected, not the GST financing saving.

## 4.4 Duty-indexation timing (conditional scenario)

![Extra duty per cargo if the rate in force at entry applies after a price was fixed up to seven days earlier. A conditional scenario, not an observed opportunity.](figures/fig4_duty_indexation_exposure.png){width=92%}

All 6 indexation steps in the period raised duty, by 0.2–1.7 cpl (\$1.5–\$14.4 per delivered MT, or \$52,107–\$502,466 per cargo). Only 6 of 155 weekly windows at a seven-day gap, and 12 of 154 at fourteen days, straddle a step. The exposure arises only if duty is levied at the rate in force at entry rather than at pricing; the notices indicate rate-at-entry [2], and I have read section 132 of the Customs Act 1901 in the official compilations [9], but I have not established the entry timing for a real cargo or the dutiable quantity (loaded or discharged volume, 15°C basis). It is a risk to price against and a question for a licensed customs broker. It is not a basis for choosing entry dates, and the model does not suggest manipulating them.

# 5. Limits, and what a trader would need

* **TGP is a list price.** Realisable offtake may be below it, which lowers every threshold and widens the required spread. The wholesale discount is the placeholder for this.
* **Benchmark.** The ACCC figure is a quarterly five-city retail-component average, so weekly or executable spreads cannot be inferred, and any narrower spread in a short window is invisible.
* **Needed for execution:** an actual FOB quote with premium over the benchmark and cargo specification; charter terms, laytime and demurrage; realisable Sydney offtake and credit terms; terminal and wharfage tariffs; hedge basis; port and terminal access; and a customs broker's view on rate timing and dutiable quantity.
* **Data not obtained.** Platts/Argus Singapore quotes and Baltic TC7 series are licensed; no institutional access was available and no purchase was made. I did not search for Singapore port or terminal tariffs beyond the sources cited.
* **Interpretation.** Ranges are bounds, not confidence intervals; nothing here is tax or legal advice.

# 6. Reproducibility

All published numbers are computed by `src/headline_numbers.py` from outputs of `python -m src.rebuild_all`, under one configuration (`config/assumptions.json`), one pricing basis (TGP ex-GST, USD per delivered MT), one quantity convention (35,000 MT loaded, delivered after 0.15% loss), and are inserted into this document by `tools/render_docs.py`. An independent script (`tools/audit/recheck_m2.py`, not importing the engine) reproduces the 156 weekly maximum-FOB values and the GST totals. The public repository withholds the licensed AIP and RBA files; the weekly pipeline needs them, and a clearly labelled synthetic demonstration (`python -m demo.run_demo`) exercises the engine without them and reproduces nothing historical. Test counts are recorded in `release/test_summary.json` rather than quoted here. The repository keeps validated stage-coded modules (for example `e36_consistency`, `f0_release_audit`); `docs/WORKFLOW.md` maps them to the public workflow.

# References {-}

[1] Australian Competition and Consumer Commission. *Report on the Australian petroleum market*, quarterly reports, March 2023 to December 2025 (URLs in Appendix A). Licence CC BY 4.0.

[2] Australian Border Force. Australian Customs Notices 2022/41, 2023/03, 2023/33, 2024/02, 2024/29, 2025/02 and 2025/19 (excise-equivalent goods rate changes).

[3] Australian Taxation Office. *Historical excise rates* workbook (excise-equivalent rates for diesel).

[4] *A New Tax System (Goods and Services Tax) Act 1999* (Cth), s 13-20 (value of taxable importation).

[5] Australian Border Force. Australian Customs Notice 2005/23 (value of taxable importations).

[6] Australian Institute of Petroleum. Terminal gate price data, downloaded 11 December 2026. Reuse terms not confirmed (the AIP site states all rights reserved and gives no reuse licence); not redistributed.

[7] Reserve Bank of Australia. Exchange rates: AUD/USD daily. Not redistributed.

[8] Baltic Exchange. *Index specifications* (TC7 route), January 2026 edition. Referenced for route definition only; no series used.

[9] *Customs Act 1901* (Cth), s 132 (time for working out the rate of duty). Text of s 132(1)-(5), s 132AA and s 132B read verbatim from the Federal Register of Legislation compilations in force 2023-2025 (v1.2); applicability to this cargo is not legal advice and remains for a customs broker.

\newpage

# Appendix A: ACCC Gasoil 10 ppm, quarter by quarter

| Quarter | cpl | Type | Source and location | Confidence |
|----|---|-----|------------------------------|----------|
| 2023Q1 | 99.6 | direct | ACCC Report on the Australian petroleum market, March quarter 2023, p4 (text after Chart 3) and p44 (section 7.1, Cha... | High: read from the quarter's own report |
| 2023Q2 | 87.6 | direct | ACCC Report ... June quarter 2023, section 7.1 text and chart 7.2 (p44); AUDUSD 66.8c (p25) | High: read from the quarter's own report |
| 2023Q3 | 111.0 | direct | ACCC media release 'International factors drove retail fuel prices higher' (Gasoil 10 ppm 111.0 Australian cpl, +23.4... | High: read from the quarter's own report |
| 2023Q4 | 104.8 | direct | ACCC Report ... December quarter 2023, chart 7.1 (p46); AUDUSD 65.0c (p28) | High: read from the quarter's own report |
| 2024Q1 | 99.8 | direct | ACCC Report ... March quarter 2024, section 7.2 text and chart 7.1 (p46); AUDUSD 65.8c (p27) | High: read from the quarter's own report |
| 2024Q2 | 95.6 | derived fy constraint | FY2023-24 mean = FY2024-25 mean 86.1 + published change 16.7 (ACCC Jun-qtr 2025 report p4); Q3-23, Q4-23, Q1-24 direct | Lower: FY-mean constraint; rounding ±0.2–0.4 |
| 2024Q3 | 86.3 | derived fy constraint | FY2024-25 mean 86.1 cpl (ACCC Jun-qtr 2025 report p4) with direct Q1, Q2 and derived Q4 | Lower: FY-mean constraint; rounding ±0.2–0.4 |
| 2024Q4 | 85.4 | derived | ACCC March-qtr 2025 report Fig 2.2: Gasoil 10 ppm up 6.0 cpl on previous quarter; AUDUSD 65.4c (Fig 1.2 text p5) | Medium: subtraction from a published change |
| 2025Q1 | 91.4 | direct | ACCC Report ... March quarter 2025, Fig 2.2 (p18); AUDUSD key messages p2 (62.7c) | High: read from the quarter's own report |
| 2025Q2 | 81.3 | direct | ACCC Report ... June quarter 2025, Fig 2.2 (p21); AUDUSD from fig 1.3 text (p8) | High: read from the quarter's own report |
| 2025Q3 | 85.4 | direct | ACCC Report ... September quarter 2025, Fig 2.2 (p18); fn17 p18; fig 1.2 p5 | High: read from the quarter's own report |
| 2025Q4 | 84.4 | direct | ACCC Report on the Australian petroleum market, Dec quarter 2025, Fig 2.2 (p21); fn21 p21; fig 1.2 p5 (AUDUSD) | High: read from the quarter's own report |

*Derived values.* 2024Q4 = 2025Q1 (91.4) − 6.0, the published quarterly change (±0.1 from rounding). 2024Q3 = 4×86.1 − (91.4 + 81.3 + 85.4) = 86.3. 2024Q2 = 4×(86.1+16.7) − (111.0 + 104.8 + 99.8) = 95.6. The last two assume that the ACCC's financial-year figure is the simple mean of the four quarters and carry rounding uncertainty of about ±0.2 (2024Q3) and ±0.4 (2024Q2), plus the 2024Q4 uncertainty. Chain checks of published quarterly changes against neighbouring direct readings agreed in every case tested.

\newpage

# Appendix B: Cost stack and named-scenario values

Level E entries are placeholders ("not yet estimated"). Named-scenario overrides: tight freight and port delay (freight 40, terminal 18, delay allowance 30,000); off-list offtake (discount 25); full-cost stress (freight 40, terminal 18, delay allowance 30,000, quality premium 8, discount 20).

| Item | Unit | Base | Range | Level | Class |
|----------------------|--------|---|-----|--|------|
| Clean-product freight, Singapore-Sydney | USD/loaded MT | 20 | 15–60 | D | hypothetical |
| Marine cargo insurance | USD/loaded MT | 1.5 | 0.75–3.0 | D | hypothetical |
| Port dues and agency | USD/delivered MT | 4 | 2–8 | D | hypothetical |
| Terminal throughput and wharfage (combined) | USD/delivered MT | 12 | 6–25 | D | hypothetical |
| Premium for Australian fuel standards vs Singapore 10ppm gasoil benchmark | USD/loaded MT | 0 | 0–15 | E | unsupported |
| Other costs, legacy v0.1 unallocated item | USD/loaded MT | 3 | 0–6 | E | unsupported |
| Fixed voyage and inspection costs | USD | 50000 | 25000–100000 | D | hypothetical |
| Delay/demurrage allowance | USD | 0 | 0–80000 | D | hypothetical |
| Sale price discount to posted TGP (transacted vs list) | USD/delivered MT | 8 | 0–40 | E | unsupported |
| Required contribution target | USD/loaded MT | 10 | 0–20 | D | hypothetical |
| Cargo loss, loaded to discharged | fraction of loaded MT | 0.0015 | 0.001–0.005 | D | hypothetical |

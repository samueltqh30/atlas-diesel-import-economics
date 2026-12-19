# ATLAS Transaction Map - hypothetical 35,000 MT Singapore→Sydney diesel cargo

Purpose: find omitted costs, timings and risks. **Nothing here is an executed or quoted transaction.** "Practice" entries are general industry convention (Level D, not verified from a primary source in this project) unless a source is given. "Modelled?" refers to the current engines (v0.3.0).

| # | Stage | Responsible | Cash timing (model) | Pricing / quantity basis | Principal risks | Documents | Modelled? / missing information |
|---|---|---|---|---|---|---|---|
| 1 | Product specification | Buyer/seller | - | Australian diesel standard (density 820–850 kg/m³ at 15 °C; F2019L00456 item 7); Singapore 10 ppm gasoil benchmark differs in some parameters | Off-spec cargo; premium for Australian spec | Spec sheet, COA | Density yes; **quality premium explicit but unquantified (Level E)** |
| 2 | Supplier quotation | Seller | - | FOB Singapore; typically benchmark (e.g. MOPS/Platts) ± premium | Premium unknown; no executable quote in project | Offer, term sheet | **No Singapore FOB series** (licensed data); premium not modelled |
| 3 | Benchmark pricing and window | Both | - | Average over an agreed window around B/L (practice); AIP says TGP follows a rolling average of Singapore prices with a 1–2 week lag | Window mismatch between purchase and destination sale = timing basis risk | Sale & purchase agreement | **Not modelled**; lag tested only on quarterly spread (up to +4 cpl in a rising quarter) |
| 4 | Purchase contract | Both | - | Quantity: B/L quantity (loaded) | Quantity/quality disputes | SPA | Loaded qty basis: yes |
| 5 | Credit arrangements | Buyer's bank | Product paid day 0 (model) | Typically LC or open credit (practice) | LC fees, collateral, limits | LC application | **LC fees/credit spread not modelled**; one flat 6% rate (Level D) |
| 6 | Vessel nomination / chartering | Buyer | Freight day 3 (model) | TC7-type MR, 35kt CPP (Baltic spec); freight quoted USD/mt | Rate, laycan, vessel vetting | Charter party | Freight scenario only (Level D); **no TC7 data** |
| 7 | Loading and inspection | Seller / inspector | included in fixed voyage | B/L quantity at 15 °C | Measurement disputes | B/L, quality & quantity certificates | Inspection in "fixed voyage" lump (D) |
| 8 | Voyage | Owner | - | - | Delay, weather, route | Notice of readiness | **Delay/demurrage allowance explicit, base 0 (D)** |
| 9 | Freight and insurance | Buyer | day 3 / included | Per loaded MT | Rate volatility; cargo insurance terms | Policy | Modelled, unsupported values |
| 10 | Australian customs entry | Importer/broker | Duty day 14 (model) | Rate in force at entry for home consumption (ACN 2022/41 wording; s 132 text **not** verified here); quantity assumed discharged litres at 15 °C (**legal basis unresolved**) | Rate step between pricing and entry; quantity basis; classification | Import declaration | Duty yes; entry-lag option **not yet built** (12/156 weeks affected; up to $14/MT); warehouse option not modelled |
| 11 | Duty and GST | Importer | Duty day 14; import GST day 14 or deferred | VOTI = customs value + duty + intl transport & insurance (GST Act s 13-20); 10% | Eligibility for deferral; BAS timing | BAS, import GST evidence | **Now modelled** (`gst_scenarios`): paid-at-entry vs deferred; timing days are Level D |
| 12 | Discharge and quantity reconciliation | Terminal / inspector | - | Discharged quantity; loss 0.15% assumed | Losses, ullage, shore-tank vs B/L | Discharge report | Loss modelled (D); ±density sensitivity separate |
| 13 | Domestic offtake | Buyer's customer | Receipt day 40 (model) | Sale at TGP less discount ($8, Level E); quantity delivered | Counterparty; price realisable vs list (ACCC: few trades at TGP); terminal access for an independent importer | Sales contract | Price proxy only; **independent-importer terminal/storage access not modelled** |
| 14 | Customer payment | Customer | day 40 (+ sales GST collected) | Price + 10% GST | Credit/late payment | Invoice | Receipt day fixed; sales GST **now** in tax ledger |
| 15 | Financing repayment | Importer | negative balances financed to day 40 | Simple interest on deficit | Facility limits | Facility letter | Ledger yes; bridge FOB-only 30d (do not combine) |
| 16 | Final reconciliation | Both | - | Closing cash = operating contribution (invariant tested) | Disputes, claims | Final statement | Reconciliation invariant tested in code |

## Omitted-cost / risk register derived from the map
1. Quality premium vs Singapore benchmark (stage 1–2) - named by ACCC/AIP, no figure, base 0.
2. Pricing-window basis between purchase and destination sale (stage 3) - AIP lag; unmodelled.
3. Terminal access/storage and offtaker for an independent importer (stage 13) - assumed available.
4. LC fees, credit spreads, collateral (stage 5) - flat 6% only.
5. Demurrage/delay (stage 8) - base 0.
6. Duty-rate step between pricing and entry (stage 10) - 7.7% of weeks.
7. FX: AUD sale vs USD purchase - **unhedged exposure not modelled** (the model converts at one reference-week rate).
8. Hedging and residual basis (derivatives vs physical) - not modelled; no data.

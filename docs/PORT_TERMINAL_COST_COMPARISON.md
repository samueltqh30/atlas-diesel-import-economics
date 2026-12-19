# Port and terminal assumptions: bottom-up comparison (for owner decision)

**Status: documentation only. The base case is NOT changed.** Model 0.3.0 still uses port 4 + terminal/wharfage 12 = **USD 16 per delivered MT** (`config/assumptions.json`, evidence level D/E, "unsupported"). Reproduce the figures with `python tools/port_bottom_up.py` (writes `data/processed/port_terminal_bottom_up.json`).

## Decision (owner, 2026-12-15): Option A with enhanced disclosure
The base case is unchanged: port USD 4 + terminal/wharfage USD 12 = **USD 16 per delivered MT**. It is an **unverified composite commercial assumption**. The gap between it and the published charges I could identify is **not** evidence that the allowance is excessive: agency, tugs, mooring, terminal throughput and storage have no public tariff. The evidence register is `config/port_terminal_evidence.csv` (published charges and unsupported allowances separated, with verification status per row). Reproduce the arithmetic with `python tools/port_bottom_up.py`.

## Evidence quality, stated plainly
| Evidence | Status |
|---|---|
| Port Authority of NSW, Schedule of Port Charges **effective 1 July 2025** (Port Botany navigation, Environmental Services Charge, pilotage) | **PDF downloaded and read directly** (SHA-256 in the register; archived privately). This corrects my earlier figure: bulk-liquids navigation is **0.8208 AUD/GT** from 1 Jul 2025. The 0.8014 I quoted earlier belongs to the schedule effective 16 May 2026 and was mislabelled FY2025-26. |
| Port Authority of NSW schedules effective 2023 and 2024 | **Not obtainable**: the Authority's site now lists only the 2025 and 2026 schedules and no archive was reachable. The 2023-2024 part of the model window is not covered by a read tariff. |
| NSW Ports wharfage (3.18 AUD per revenue tonne, bulk liquids berths) and site occupation (456.89 AUD/hour), schedule effective 1 Jul 2024 | **Not confirmed against the PDF.** nswports.com.au returns 403 to the build shell; figures came from a summarising fetch tool. Treat as indicative. |
| Terminal throughput, storage, agency, tugs, mooring | no public tariff; unquantified |

Tariff dates matter: Port Botany bulk-liquids navigation went 0.8208 (1 Jul 2025) to 0.8014 (16 May 2026) to 0.8513 AUD/GT (1 Jul 2026), so a single set of rates cannot represent 2023-2025.

## Component table (AUD, ex-GST, unless stated)
| Component | Published figure | Schedule and effective date | Unit | Evidence |
|---|---|---|---|---|
| Navigation service charge, bulk liquids and gas | 0.8208 per GT per entry | PA NSW schedule effective 1 July 2025 | per gross tonne | **PDF read** |
| Environmental service charge | 0.2850 per GT per entry | PA NSW, effective 1 July 2025 | per gross tonne | **PDF read** |
| Pilotage boarding fee | 1,430.61 per movement, two movements per call (schedule methodology) | PA NSW, effective 1 July 2025 | per movement | **PDF read** |
| Pilotage variable charge | 0.1682 per GT (4,001-30,000 GT tier) | PA NSW, effective 1 July 2025; the phrase 'on a tier basis' is not defined, so marginal and whole-vessel readings are bracketed | per gross tonne | **PDF read** |
| Wharfage, bulk liquids berths 1 and 2, Port Botany | 3.18 per revenue tonne | NSW Ports schedule effective 1 July 2024 | per revenue tonne | tool summary, **not PDF-confirmed** |
| Site occupation | 456.89 per hour, 1 h minimum | NSW Ports, effective 1 July 2024 | per hour | tool summary, **not PDF-confirmed** |
| Port agency, tugs, mooring/linesmen, launch, biosecurity and other statutory fees | **no public tariff found** | none | n/a | **not quantified** |
| Terminal throughput, storage, tank access | **no public tariff** (commercial) | none | n/a | **not quantified** |
| Historical anchor: wharfage 0.2-0.3% of import parity price | MMA for ACCC, Oct 2009, Brisbane, estimates | 2009 | share of IPP | secondary, dated |


## Vessel assumptions (assumed, not sourced)
Cargo 35,000 MT is an MR-class parcel. Gross tonnage is not published for a generic ship, so the calculation brackets 20,000, 25,000 and 30,000 GT. Berth time brackets 24 h and 36 h. Wharfage basis brackets 1.0 and 1.198 revenue tonnes per tonne (the second treats the revenue tonne as 1 m3 at 0.835 kg/L; the tariff's basis should be read from the schedule). Delivered quantity 34,947.5 MT; FX 0.63 USD/AUD.

## Result (USD per delivered MT, across the brackets)
| Item | Range |
|---|---|
| Navigation, environmental and pilotage (2025 PDF rates) | 0.57 - 0.83 |
| Berth site occupation | 0.20 - 0.30 |
| Wharfage | 2.00 - 2.40 |
| **Documented subtotal** | **2.77 - 3.53** |
| Model port line + terminal/wharfage line | 16.00 |
| Unsupported remainder in the model | 12.5 - 13.2 |

Conversion used throughout the project: USD 1 per delivered MT = 0.127 cpl (`headline_numbers.json`, `sens.usd_per_dmt_per_cpl`).

## What this means
1. The model's USD 4 port line is about 5 to 7 times the marine dues reconstructed from the 2025 schedule (0.57-0.83), but that line must also cover agency and ancillary services that have no public tariff.
2. The USD 12 terminal/wharfage line is about 5 to 6 times published wharfage alone (2.0-2.4). The remaining ~USD 10 would have to be terminal throughput, storage, tank access, agency and surveying. None of those is publicly tariffed, so the model cannot be checked against evidence for that portion. It is a plausible-looking placeholder, not a verified cost.
3. If the entire unsupported remainder were removed, the required commercial spread would fall by about 1.6-1.7 cpl (12.5-13.2 x 0.127). That would widen any cushion against the observed spread by the same amount and would flatter the case, because terminal costs are real; the direction of the error from keeping USD 16 is conservative.

## What this does and does not show
The documented components sum to roughly USD 2.8-3.5 per delivered MT; the model carries USD 16. The difference is an *unevidenced residual*, not an overcharge: terminal throughput, storage, agency, tugs and mooring are real costs with no public tariff, and the allowance was deliberately conservative. Removing it would flatter the case and is not recommended. A lower figure should come from a counterparty quotation, not from public marine dues. Option C (a labelled low-case sensitivity) remains available on request; no model change is made.

## What would close the evidence gap
PA NSW FY2023/24 and FY2024/25 PDFs; the NSW Ports schedules in force on the entry dates; a vessel particulars sheet (GT, DWT, LOA); an agency fee quote or a terminal throughput tariff from a counterparty (commercial, may need to be requested rather than found).

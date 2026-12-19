# Milestone 3 pre-dashboard validation report

_This page is a snapshot from an earlier stage of the project. Test counts and file counts here are historical; the current ones are in `release/test_summary.json`, `MANIFEST.sha256` and the README._

Status: bounded validation done 2026-12-14. Not legal or tax advice. **Method caveat:** the legislation and guidance pages below were read through a page-fetch tool that returns an AI-written summary, not the verbatim text. Short quotations are from those summaries. Every legal point is therefore "read, not independently verified against the verbatim provision"; a customs broker must confirm before any reliance. Nothing here changes model 0.3.0.

## 1. What was re-run (baseline, from the pristine v1.0 private archive)
| Check | Result |
|---|---|
| `python3 tools/run_checks.py` (private) | 229 run, 1 skipped, 0 warnings, ok |
| `python3 -m src.rebuild_all` | completed |
| `tools/cross_check.py`, `tools/release_gate.py` | passed |
| `python3 -m demo.run_demo` | wrote synthetic outputs |
| Public tree (v1.0 build): `run_checks`, clean venv install, demo, `release_gate --public` | 187 run, 42 skipped (data withheld), ok. Run in the previous stage, on the v1.0 build |

Archive checksum, private v1.0: `5c27d8f8…093a4b`; public v1.0 zip: `b3c52de3…0cfe5`.

## 2. Customs duty
| Question | Finding | Evidence status |
|---|---|---|
| Rate applicable | Customs Act 1901 s132(1): the rate is the one in force when goods are entered for home consumption, subject to s132 exceptions and ss105C, 132B. Source: legislation.gov.au compilation of 2024-12-11 (https://www.legislation.gov.au/C1901A00006/2024-12-11/2024-12-11/text/original/epub/OEBPS/document_2/document_2.html). | Read via summary; verbatim not captured |
| Exceptions | s132(2): if goods are entered more than once before duty is paid, the rate at first entry applies. s132(3): a withdrawn home-consumption entry (s71F) is disregarded for later warehouse entry. s132(4)-(5): for goods needing s71 information, or paragraph 68(1)(e) goods, the rate is tied to later of information/arrival or arrival. | Same. Which exception applies to a bulk liquid cargo is a **broker question** |
| Rate time within a tariff change | Customs Tariff Act 1995 s11(2) (AustLII): a rate with effect from a specified day applies to goods entered on or after that day. | Read via summary of an unlabelled page; confirm |
| Schedule sources in this repo | `config/diesel_duty_2023_2025.csv`: the four rows from 2023-01-01 to 2024-08-04 cite **ATO fuel-tax-credit rate pages**; the rows from 2024-08-05 cite ABF Customs Notices (2024/29, 2025/02) and a 2025 gazette. Fuel-tax-credit rates equal the excise-equivalent rates in practice, but the legal source for an **import** duty is the Customs Tariff Act schedule as indexed (ABF ACN 2025/02, indexation 3 Feb 2025, existence confirmed via https://ftalliance.com.au/newsdetails/35192; the notice PDF was not retrievable in this stage, so the 0.506/0.508/0.516 values were not re-read). | **Gap: P1** (citation, not number) |
| ABF/ATO 2025/02 values | Not independently re-read in this stage. The Notice of Substituted Rates of Excise Duty No.1 (2025), Treasury, dated 3 Feb 2025, exists (legislation.gov.au C2025G00050) but its operative text could not be read. | Unverified |
| 2026 rates | The ATO excise-rates page (https://ato.gov.au/Business/Excise-on-fuel-and-petroleum-products/Excise-duty-rates-for-fuel-and-petroleum-products) shows diesel (item 10.10) at 0.206 $/L from 1 Apr 2026, 0.366 from 1 Jul 2026 and 0.537 from 3 Aug 2026. These are outside the model window. **The dashboard rejects entry dates outside 2023-01-01..2025-12-31** unless the user supplies an unverified override. | Read via summary |
| Do not apply excise instruments to imports | Followed: ATLAS applies an **excise-equivalent customs duty**; nothing here relies on the Excise Act for an import. | Design rule |
| Loaded vs discharged quantity, 15 C | Unchanged: dutiable litres = discharged mass / density at 15 C, whole litres, rounded half-up. This is an assumption ("HYPOTHETICAL_DISCHARGED_MASS"), not an ABF assessment. A loaded-quantity basis changes duty by about the 0.15% loss (about USD 20k on the base cargo). | Open: broker |
| Entry dates | The tool takes an entry date as an input to look up the rate in force. It does not recommend choosing a date. | Policy |

## 3. GST
ATO guidance (https://www.ato.gov.au/Business/GST/In-detail/Rules-for-specific-transactions/International-transactions/GST-and-imported-goods/; deferral page https://www.ato.gov.au/businesses-and-organisations/gst-excise-and-indirect-taxes/gst/in-detail/rules-for-specific-transactions/international-transactions/deferred-gst) and GST Act 1999 s13-20 are consistent with the engine: GST 10% of value of taxable importation (customs value + duty + international freight/insurance). Deferred GST (per the ATO page, read via summary): ABN, GST registration, monthly BAS lodgement, online lodgement and electronic payment, goods for home consumption; deferred GST is paid through the monthly BAS (label 7A) and claimed as a credit (label 1B). Not eligible if lodgements or payments are behind, or specified convictions in the past 3 years.
- **Engine reconciliation (independent):** `tests/test_dashboard_service.py::test_06` re-derives VoTI and import GST from first principles; closing cash equals operating contribution in all three ledgers.
- **Eligibility is never assumed by default.** The dashboard default is "GST paid at entry"; choosing deferred requires an explicit "eligibility assumed" statement.
- Input tax credit timing (credit day 45), sales GST collection and remittance (day 60) remain hypothetical Level D timings.

## 4. Pricing and basis audit
No double count found in the cost stack. Basis conventions the interface enforces: FOB only (CFR/delivered rejected with a message), FX is USD per 1 AUD (inverted entries such as 1.58 are rejected with an explanation), sale price is duty-paid, ex-GST, per delivered MT; density default 0.835 kg/L; loss on loaded MT; interest simple ACT/365 on negative balances. The legacy `$745` duty-exclusive placeholder is not used; a test asserts the default is neither 745 nor derived from `cargo_assumptions.json`.
**Calibration of the defaults:** my first dashboard defaults (TGP AUD 1.90/L) produced an implausible contribution; they were corrected to AUD 1.60/L and FX 0.63, round numbers of a plausible magnitude. They are illustrative and **not copied from AIP or any other dataset**.

## 5. Bounded evidence search
| Item | Source | Finding | Grade / licence |
|---|---|---|---|
| Port Botany navigation charge | Port Authority of NSW, schedule of port charges effective 16 May 2026 (unchanged charges as at 1 Jul 2025): https://www.portauthoritynsw.com.au/sites/default/files/2026-04/FY%202025-26%20Schedule%20of%20Port%20Charges%20for%20Port%20Authority%20of%20New%20South%20Wales.pdf, s2.2.1 p12 | Bulk liquids: AUD 0.8014/GT/entry + Environmental Services Charge 0.2850/GT (ex-GST) | B (public price list); not a 2023-25 series |
| Pilotage | same, s2.2.2 p13 | Boarding fee AUD 1,430.61/movement; variable charge per GT in tiers (4,001-30,000 GT: 0.1682/GT); two movements per call | B |
| Wharfage / terminal | same, s4 p4 | Not in this schedule: wharfage at Port Botany sits with NSW Ports/terminal operators; Sydney Harbour wharfage is "price on application" | Gap |
| Freight (TC7 or MR Singapore-Sydney) | Baltic Exchange and Argus publish licensed series; no rate obtained | Not used | Licensed; no purchase |
**Implication (indicative, not applied):** with an assumed ~22,000 GT for a 35 kt MR product tanker (my assumption, not sourced) navigation plus environmental charge is about AUD 24k and pilotage about AUD 9k, so marine charges are of the order of AUD 33k (about USD 21k at 0.63), or roughly USD 0.6/delivered MT, versus the model's USD 4/MT port line. The model line therefore looks conservative for marine dues (by roughly a factor of six on these assumptions; the port line may also cover agency and other costs); terminal wharfage and throughput (USD 12/MT) remain unsupported. **Changing either would be a material commercial-assumption change and needs your approval; nothing was changed.**

## 6. Issue register (new, M3)
| ID | Priority | Issue | Disposition |
|---|---|---|---|
| M3-01 | P1 | Duty-schedule citations (earlier rows cited ATO pages; later rows' ABF notices not re-read) | **Resolved in release v1.2 for rates and citations**: all seven ABF notices (2022/41 to 2025/19) were read from archived PDF text (hash-matched to the evidence register); values and effective dates match; every row now cites its notice. **Update:** s132, GST Act ss13-5/13-15/13-20/33-15 and GST Regulations Div 33-15 were later read verbatim from the Federal Register (see `LEGAL_EVIDENCE_STATUS.md`); model logic matches | Resolved |
| M3-02 | P1 | s132 exceptions applicability to bulk-liquid cargo | Open: broker; flagged in the app |
| M3-03 | P1 | Dutiable quantity basis (discharged vs loaded; 15 C correction) | Open: broker; assumption labelled |
| M3-04 | P2 | Port marine dues look several times conservative; wharfage unsupported | Open: owner approval to revise |
| M3-05 | P2 | 2026 duty rates differ materially; model schedule ends 2025-12-31 | Handled: out-of-range dates rejected |
| M3-06 | P1 (closed) | Unrealistic first dashboard defaults | Fixed, reasoned above |
| M3-07 | P0 watch | AIP/RBA licence unresolved | Public build keeps data withheld (gate-enforced) |
| M3-08 | P2 | Freight remains unsupported (licensed data only) | Open |

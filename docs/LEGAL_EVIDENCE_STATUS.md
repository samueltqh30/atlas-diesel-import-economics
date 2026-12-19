# Legal evidence status

Evidence grades: **Statutory** = text read verbatim from the Federal Register of Legislation (Word compilations via the Register's API, retrieved 2026-12-15; archived with SHA-256 in `evidence/legislation/primary_text`, re-checked by `python tools/verify_legal_text.py`). **Operational** = a modelling assumption that no statute fixes. **Not verified** = not read from a primary source. Nothing here is legal advice.

## A. Duty rates (verified from ABF Customs Notices, PDF text)
| Notice | Effective | AUD/L |
|---|---|---|
| ACN 2022/41 | 29 Sep 2022 | 0.460 |
| ACN 2023/03 | 1 Feb 2023 | 0.477 |
| ACN 2023/33 | 1 Aug 2023 | 0.488 |
| ACN 2024/02 | 5 Feb 2024 | 0.496 |
| ACN 2024/29 | 5 Aug 2024 | 0.506 |
| ACN 2025/02 | 3 Feb 2025 | 0.508 |
| ACN 2025/19 | 4 Aug 2025 | 0.516 |

All match `config/diesel_duty_2023_2025.csv` in value and effective date (Customs Tariff Act 1995 s19 indexation, as cited by the notices). Every row is cited to its notice.

## B. Statutory rules (what the law says)
| Provision | Rule | Relevance to the model |
|---|---|---|
| Customs Act 1901 **s132(1)** | Import duty rate = rate in force when the goods are entered for home consumption (subject to ss105C, 132B). | Basis for looking up the duty rate by entry date. |
| s132(2) | Entered more than once before duty is paid: rate at first entry. | Single entry assumed. |
| s132(3) | A home-consumption entry withdrawn under s71F and later warehoused is disregarded. | Not modelled. |
| s132(4), (5) | Rate for goods on which s71 information is required, or goods of the kind in s68(1)(e): later of information/arrival, or arrival. | **Not relevant to a bulk cargo.** s71 applies to "Subdivision AA goods" (s71AAAA: goods under s68(1)(d), i.e. passengers' and crew effects, plus prescribed goods) and s68(1)(e) is low-value postal consignments (not exceeding $1,000). A 35,000 MT diesel cargo is entered under s68(2). |
| s132AA, table item 1 | Duty on goods entered for home consumption is payable **at the time of entry**, unless regulations prescribe another time (item 2). | The statute does **not** say "day 14". |
| s132B | Declared-period quota orders can move the applicable rate to the rate after a declared period. | **Not modelled; limit stated.** |
| s105C, s105D | Concern excise-equivalent goods used in manufacture in a licensed warehouse (s105C returns; s105D deemed entry for GST). | **Not relevant** to a direct import for resale; they are the cross-references in s132(1) and the GST deferral scheme. |
| s71F(7) | If duty remains unpaid 30 days after the import entry advice (or after the regulation-set payment time), and the Comptroller-General gives a notice that is not complied with, the entry is taken to be withdrawn. | Shows that long unpaid periods have consequences; the dashboard's payment day is capped only by the user. |
| s68(2) | The owner may enter goods before the ship first arrives at an Australian port where goods are discharged. | Timing of entry is not fixed by arrival; the entry date remains a user scenario input, **not advice to choose a date**. |
| GST Act 1999 **s13-5, s13-15** | Importer makes a taxable importation when goods are imported and entered for home consumption; the importer must pay the GST. | Matches the model. |
| **s13-20** | GST = 10% of (customs value + international transport and insurance to place of consignment + customs duty [+ wine tax]). | Model GST base matches. |
| **s33-15** | Assessed import GST is paid at the same time and place as customs duty, or as the regulations specify. | Default mode `GST_PAID_AT_ENTRY`. |
| GST Regulations 2019 **Div 33-15** | Deferral only for an **approved entity** (Commissioner approval; GST-registered, ABN, **monthly** tax period); payment due on or before the **21st day after the end of the month** in which liability arose. | `GST_DEFERRED` stays behind an explicit "eligibility assumed" tick. |
| GST Act **s17-1 note, s17-5** | GST on taxable importations is **not** part of the net amount; the net amount is GST on taxable supplies minus input tax credits (including for creditable importations). | Import GST and the BAS are separate payment channels. |
| **s29-15** | The input tax credit for a creditable importation is attributed to the tax period in which the assessed GST is **paid**; where deferral applies (para 33-15(1)(b)), to the tax period in which the **liability arose**. | Under deferral the credit and the liability fall in the same period; the model's "no net cash cost" is the economic result, a simplification. |
| s29-5, s29-10 | Sales GST is attributed to the period consideration is received, or earlier if an invoice is issued first (cash-basis rules differ). | The remittance date depends on tax period and basis. |
| s15-5, s15-10 | A creditable importation requires GST registration (or requirement to register) and a creditable purpose. | Eligibility to claim credits is an assumption, never verified. |

Compilation coverage: s132 identical in all 24 compilations in force from 29 Dec 2022 to 27 Oct 2026 except one drafting repair; the GST provisions identical in six compilations 2023-07-01 to 2025-11-01; Division 33-15 regulations read in F2023C00564.

## C. Operational assumptions (not legally established)
| Input | Default | Status |
|---|---|---|
| Duty and port payment day | 14 days after product payment | Scenario input only. The statute's default is payment at entry; the day count has no statutory source. |
| Customs entry date | 2025-02-11 | Scenario input; **not advice on when to enter goods**. |
| Import GST credit day (refund or offset received) | 45 | Operational; the statute fixes only the tax period of the credit, not when cash is received. |
| Sales GST remittance day | 60 | Operational; due dates depend on tax period and accounting basis. |
| Deferral eligibility | off by default | Assumed only when the user ticks the box. Approval by the Commissioner is required in fact. |
| Importer is GST-registered and claims full credits | assumed in ledgers | Assumption. |

## D. Not verified
ATO guidance pages (ato.gov.au returns 403); ABF notices on GST valuation (ACN 2005/23); Customs Regulation 2015 provisions that might prescribe different duty payment times (s132AA item 2); whether any importer is in fact eligible, or how s132B would apply to diesel (a legal question). A customs broker should confirm before any real transaction.

# ATLAS Decision Log

Format: ID | date | issue | alternatives | decision | rationale/evidence | impact | validation | status.
Dates are UTC. Only decisions affecting scope, pricing method, tax treatment, assumptions, data sources or findings are logged.

## D-001 - Import-parity spread framework as the central direction (2026-12-14) - **APPROVED by user with refinements**
- **Issue:** Max-FOB is a residual of a non-executable list price (TGP) minus an unsupported cost bundle. Almost all of its 2023→2025 change comes from the observed Sydney price move (audit A-03, A-04; the share is a private AIP-derived result and is not given here).
- **Alternatives:** (a) keep reverse-FOB; (b) import-parity spread framing: required spread of Sydney TGP (ex-tax) over Singapore Gasoil 10 ppm to cover landed cost, duty/GST funding and target contribution, compared with the observed spread; (c) working-capital-only study; (d) different route/market.
- **Selected (proposed):** (b). Same route, cargo, objective; the unknown (Singapore FOB) becomes the comparison variable instead of an input.
- **Rationale/evidence:** AIP and ACCC both describe TGP as import parity plus shipping, quality premium, insurance/loss, wharfage, terminal and marketing margin; the observed spread is much larger than the modelled cost bundle (private, AIP-derived anchors; D-003).
- **Impact:** changes headline outputs and the paper's central question; calculation engine unchanged.
- **User refinements (binding):** (1) keep max FOB, max freight and min sale as supporting decision outputs; (2) never read the observed spread as a direct measure of missing costs or arbitrage; separate observed benchmark spread, required commercial spread, indicative spread cushion and executable transaction margin; (3) extend the ACCC series with matched periods, consistent definitions and tested lag conventions; (4) GST-paid vs deferred scenarios separating liquidity from recoverable tax; (5) explicit cost stack, every item classified, **no balancing item**; (6) one assumptions config, one pricing basis; (7) continue public data search, **no paid purchase without asking**.
- **Validation:** see D-007..D-011. **Status:** approved 2026-12-14; implemented in milestone 2.

## D-002 - Corrected defects from the independent audit (2026-12-14) - IMPLEMENTED
A-01 entry-date guard, A-05 single-source defaults, A-09 date-driven duty lookup, A-17/A-18 housekeeping. Regression tests in `tests/test_audit_regressions.py`. Numeric CSV outputs byte-identical to the pre-audit archive.

## D-003 - Add observed-spread calibration anchors (2026-12-14) - IMPLEMENTED
- **Issue:** cost bundle between FOB and TGP unsupported.
- **Selected:** `config/observed_spread_anchors.csv` + `src/spread_anchor.py`; two Level-B anchors (one ACCC figure and one AIP-derived anchor; the anchor file is withheld from the public package).
- **Result:** the observed spread (private, AIP-derived) was well above the model's cost bundle before loss and interest.
- **Limits:** n=2; gasoil lag treatment unknown; 5-city vs Sydney/national bases; spread includes margin as well as cost; FX 0.654 used for both.
- **Validation:** 6 tests; manual recomputation. **Status:** implemented; extend to 12 quarters pending (D-006).

## D-004 - Public data only; no paywall circumvention (2026-12-14) - IMPLEMENTED
Singapore Gasoil 10 ppm daily series, TC7/TC7$, ICE/CME Singapore gasoil are licensed products. Only ACCC (CC BY 4.0) data files are included in this package. AIP published averages were used in the analysis, but AIP's files and series are not redistributed (permission for reuse has not been obtained; see D-029 and D-035); no series redistribution of Argus/Platts/Baltic data.

## D-005 - Treat SOFR refinement, TC7 calibration and PDF-extraction experiments as removal candidates (2026-12-14) - PENDING
Quantified: SOFR-linked financing moves thresholds only slightly; no TC7 data exist; extraction modules off main path. Consolidation proposed for the next milestone; nothing deleted (private archive retains all).

## D-006 - Extend anchors to quarterly ACCC series 2023Q1–2025Q4 (2026-12-14) - PENDING (no cost, routine)

## D-006 update (2026-12-14) - PARTIAL
6 quarters in `config/acc_quarterly_gasoil.csv`: 2025Q4, 2025Q3, 2025Q2, 2023Q3 direct; 2025Q1 and 2023Q2 derived by subtraction from published quarter-on-quarter changes (flagged). Chaining method validated once: Jun-2025 report states 81.3 cpl, equal to Sep-2025 85.4 minus the published 4.1 change. **Missing (need report fetch):** 2023Q1, 2023Q4, 2024Q1-Q4. FY2024-25 mean 86.1 cpl recorded as a consistency constraint. Pending.

## D-007 - Pricing-basis guard and reference-week CLIs (2026-12-14) - IMPLEMENTED
- **Issue (A-21, High):** the example transaction config and `cargo_economics` carried a legacy placeholder sale price of $745/MT on a duty-exclusive basis; the shipped D4.4E output showed a large negative operating contribution. All other ATLAS prices are duty-paid and TGP-linked, so the placeholder was far below them.
- **Decision:** add `PRICING_BASIS_WARNING` when sale < (FOB+duty)/delivered; `integrated_transaction` and `gst_scenarios` now derive sale price, FX and duty from `--week` (default 2025-02-07). The placeholder remains only as a test fixture.
- **Impact:** D4.4E output corrected (contribution became positive; the private figures are not repeated here); no CSV changes. **Validation:** 3 tests incl. regression of the original trap.

## D-008 - `config/assumptions.json` is the authoritative cost stack (2026-12-14) - IMPLEMENTED
Itemised stack, evidence level A-E, classification, low/base/high, source, note. Includes explicit quality premium (Level E, base 0 = not yet estimated), terminal/wharfage, delay allowance. Base values unchanged from v0.2 so no model output changed. Drift tests against `BridgeScenario` and `Transaction` defaults. **No item was tuned to the observed spread.** Low/high stacks are a deterministic envelope.

## D-009 - GST scenarios: paid-at-entry vs deferred, with a full tax ledger (2026-12-14) - IMPLEMENTED
Import GST derived from VOTI (customs value + duty + international freight/insurance; GST Act s 13-20), sales GST collection and remittance added. Timing days (credit 45, remit 60) are Level D. Result at the reference week: paying import GST at entry raises peak liquidity by the amount of the GST, while the funding-cost difference against deferral is small (private figures not repeated here). GST is a pass-through (closing cash = operating contribution, tested). **Eligibility for deferral is an assumption, not verified.** Validation: 10 tests + 5 killed mutants.

## D-010 - Spread framework definitions; withdrawal of an earlier claim (2026-12-14) - IMPLEMENTED
Four separate quantities (observed benchmark spread / required commercial spread / indicative spread cushion / executable margin = not computable). **Withdrawn:** the milestone-1 statement that the model "overstates purchasing capacity" by a fixed dollar amount. Per user instruction and the evidence, the observed spread lies inside the required-spread envelope, so the data cannot separate higher costs from wholesale margin or quality premium. Lag test: an 11-day lag moves the observed spread noticeably in a rising quarter and very little in stable quarters. Validation: 15 tests + killed mutants (sign flip, lag ignored, loss ratio).

## D-011 - Single rebuild command (2026-12-14) - IMPLEMENTED
`python -m src.rebuild_all` runs 12 steps (pipeline + all secondary CLIs). Resolves audit A-06 structurally. All original numeric CSVs remain byte-identical.

## D-006 final (2026-12-14) - COMPLETE WITH CAVEATS
`config/acc_quarterly_gasoil.csv` now holds 12 consecutive quarters 2023Q1–2025Q4. 8 are read directly from ACCC reports; 2023Q1 is cited from the next report (not read from its own); 2024Q4 is derived (2025Q1 − 6.0); 2024Q2 and 2024Q3 are derived from FY-mean constraints (assumes FY mean = simple mean of quarters). The Mar-2023, Jun-2024 and Sep-2024 reports should be read directly when possible. Component is the ACCC 5-city retail-diesel Gasoil 10ppm series, not Sydney TGP.

## D-012 - Lag convention for the observed spread (2026-12-14) - FINDING, INDICATIVE (n=12)
Lag 0 gives a negative spread/ΔGasoil correlation, which is a timing artefact. A 7-day lag minimises dispersion and removes the dependence (statistics are private, derived from AIP data). ACCC itself lags gasoil 11 days against retail. 7 days is the headline convention; 0 and 11 are reported alongside. This is not a causal result.

## D-013 - Duty entry-lag exposure (2026-12-14) - IMPLEMENTED, HYPOTHESIS
`src/duty_entry_lag.py`. If duty is charged at the rate in force at entry rather than at pricing, steps could shift the per-cargo duty by up to about $0.5m. All steps are increases. This is not a verified opportunity: entry timing, warehousing and the Customs Act s132 reading need broker confirmation. Rates after 2025-12-31 are flagged and not guessed.

## D-014 - Same-quarter alignment is the primary specification (2026-12-14) - IMPLEMENTED
Alternatives: 7-day lag (previous headline), 11-day lag, same quarter. Evidence: the 7-day choice minimised in-sample dispersion over 12 points; ACCC's 11-day lag concerns retail pass-through, not TGP transmission. Chosen: same quarter, 7/11 d as sensitivity. Effect: the observed mean, its dispersion and the base cushion moved slightly (private figures not repeated here). Validation: `headline_numbers.json`.

## D-015 - Named scenarios replace envelope corners as the interpretive device (2026-12-14) - IMPLEMENTED
Config `named_scenarios.json`; four scenarios inside documented ranges; no balancing item (tested). The full-cost stress requires a much larger spread than the base case, and the cushion shrinks accordingly (private figures not repeated here). Envelope retained in data files only.

## D-016 - Duty gearing reframed as identity with two defined elasticities (2026-12-14) - IMPLEMENTED
The residual and full max-FOB elasticities differ, and the independent re-derivation reproduced the decomposition (the values are private, derived from AIP data).

## D-017 - 2023Q1 reclassified as direct (2026-12-14) - IMPLEMENTED
Read from the March-2023 report (pp 4, 44). Counts: 9 direct, 3 derived. Derived quarters could not be made direct.

## D-018 - Documents generated from one numbers file; release gate (2026-12-14) - IMPLEMENTED
`headline_numbers.json` -> `tools/render_docs.py`; `tools/release_gate.py` fails on stale docs, missing files, version mismatch, failed tests, and (public mode) withheld data or manifest mismatch.

## D-019 - Synthetic demo (2026-12-14) - IMPLEMENTED
`demo/run_demo.py`: invented TGP/FX through the real engine; labelled SYNTHETIC in code, console and chart. Does not reproduce historical results.

## D-020 - Mutation-test claim withdrawn (2026-12-14) - IMPLEMENTED
Harnesses were not shipped; the claim is no longer made. Known-answer, invariant and regression tests remain.

## D-021 Portfolio release vs model version (2026-12-14)
`config/release.json` carries the portfolio release ("1.0"); `config/assumptions.json` carries the model version (0.3.0). Both v0.5 and v1.0 use model 0.3.0; no assumption or engine output changed. Stated in README, paper, memo, factsheet and deck. Note: the owner wrote "v0.5"; v1.0 was chosen for the final package and flagged for confirmation.

## D-022 Screening outcomes are necessary conditions only (2026-12-14)
Memo/deck outcomes renamed to "Advance to quotation and due diligence / Renegotiate or defer / Do not pursue". No outcome authorises committing capital.

## D-023 Workflow simplification without removal (2026-12-14)
`docs/WORKFLOW.md` and `src/cli.py` (rebuild/demo/docs/checks/gate/crosscheck) give a core path. Legacy configs and stage-coded modules stay because tests and CLIs reference them; no renames.

## D-024 Eight-slide deck (2026-12-14)
`tools/build_deck.js` builds `docs/ATLAS_Deck.pptx` from the validated JSON files; PDF via LibreOffice. `tools/cross_check.py` ties deck, paper, memo, factsheet and README to `headline_numbers.json`. Dashboard deliberately not built.

## D-025 Dashboard and portfolio release 1.1 (2026-12-15)
Streamlit workbench (`app/streamlit_app.py`) plus `src/dashboard_service.py`. UI and docs only: portfolio release 1.1, model 0.3.0 unchanged. Engine refactors were behaviour-preserving (`pricing_reconciliation.tgp_to_usd_per_mt`, `cargo_decision.boundary(outcome_fn=)`, `gst_scenarios.mode_ledger`); the full prior suite still passes.
Defaults: GST paid at entry (deferral never assumed by default); sale from TGP minus discount; TGP 1.60 AUD/L and FX 0.63 (round hypothetical numbers of a plausible magnitude; not copied from any dataset). Earlier defaults gave an implausible result and were corrected before release.
Boundaries are solved under the selected GST ledger and substituted back to verify (residual below USD 0.0001/MT in tests).
No public deployment; no model assumption changed (port dues look conservative, M3-04, awaits owner approval).

## D-026 Release hardening, portfolio release 1.2 (2026-12-15)
Model 0.3.0 and every headline number unchanged. Changes: content-based public scan (names are not enough; a weekly AIP/RBA-derived file shipped in v1.0/v1.1 under a name the old gate did not list); `e33_financing_thresholds.csv` withheld; private path removed from `tools/audit/independent_recon.py`; ABF duty notices re-read and cited; browser end-to-end test; data-rights and licence documents.
Not decided (owner): port/terminal option A/B/C (default A, no change); AIP/RBA permission; code licence; access to legislation text. No LICENSE file, no deployment, no publication.

## D-027 Legal text verified (2026-12-15, within release 1.2)
After the owner allowed legislation.gov.au, s132/s132AA/s132B of the Customs Act 1901, the GST Act ss13-5/13-15/13-20/33-15 and GST Regulations 2019 Division 33-15 were read verbatim from the Federal Register API and archived with SHA-256 (`evidence/legislation/primary_text`, `tools/verify_legal_text.py`). Model logic (rate at entry date; GST base = customs value + freight/insurance + duty; deferral only for an approved entity, paid by the 21st day after month end) matches; no code or number changed. Deferral eligibility stays an explicit user assumption; s132B declared-period quotas are not modelled and are now stated as a limit.

## D-028 Packaging patch, portfolio release 1.2.1 (2026-12-15)
Independent inspection of the v1.2 public ZIP found packaging defects the scanner had exempted: 81 compiled `.pyc` files embedding a private build path, `.pytest_cache`, `demo_output`, and internal drafts under `docs/history` (including the AIP letter and data-request emails). Fixes: `build_public.py` runs tests without bytecode, purges generated files and no longer publishes `docs/history`; `public_scan.py` rejects generated artefacts, scans binaries for private paths, withholds request drafts, and no longer exempts any file from the manifest; negative tests added. v1.2 archives are kept unchanged; the v1.2 public ZIP is marked superseded. No code, assumption or number changed.

## D-029 Owner decisions on rights, 2026-12-15
Owner reports that AIP has not granted reuse rights. No written reply or refusal from AIP is on file, so this is recorded as **permission not obtained**, not as a documented refusal (treated as covering raw, weekly-derived AND aggregate/derived outputs until AIP says otherwise). RBA reuse is treated as allowed on the basis of the RBA copyright notice (CC BY 4.0 for most material); the WM/Reuters-sourced AUD/USD series remains excluded from public data, and no RBA written reply is on file. Owner confirms no IP or institutional restriction on publication (B2). Copyright holder named in NOTICE: Samuel Tan Qing Hui (B1). Chosen public scope: **code-only public release** (code, tests, framework, ACCC data, methodology), with AIP-based results kept private. The v1.2.1 public ZIP contains AIP-derived aggregates and is therefore NOT approved for publication. Implementation of the code-only profile is a separate workstream (v1.3) needing a data-lineage audit and rewritten public documents; not yet done.

## D-030 Code-only public profile, portfolio release 1.3 (2026-12-15)
Following D-029 (AIP permission not obtained), the public build withholds all AIP-derived outputs. A perturbation test (all Diesel TGP values scaled by 5% in a scratch copy, pipeline re-run, outputs diffed) showed which outputs depend on AIP values; unchanged outputs were then read individually. Only five processed files are published (duty indexation exposure, hypothetical cash-flow ledger, SOFR audit, RBA source audit, port/terminal bottom-up). Everything else in data/processed, the observed-spread anchor file, the paper, memo, factsheet, deck, figures 1-4 and headline numbers are private-only. The scanner enforces this by path allowlist and by rejecting quoted headline results; lines quoting AIP-derived results are redacted from remaining public text. The full results remain in the private archive for interviews.

## D-031 Workflow and wording hardening, portfolio release 1.3.2 (2026-12-15)
Owner review of v1.3.1 found no model or rights defect, only reproducibility and wording issues. Changes: (1) test skips are classified (39 "data withheld by design" in the public tree; +5 `test_app.py` skips if Streamlit's AppTest is unavailable, giving 44) and `run_checks.py --require-deps` fails on the latter; the public package records its own public-tree test summary; (2) the release gate and the scripts do not write bytecode, and the gate removes regenerable cache and scratch folders through a tested helper before scanning; (3) demo and synthetic-example scripts write to git-ignored `build_output/`, and `docs/examples/` changes only with `--update-docs`; (4) `tools/verify_synthetic_example.py` re-derives every displayed number of the synthetic example without importing the engine and is part of the public gate; (5) the example now says its commercial inputs are illustrative round numbers and that the customs duty rate is the authentic statutory rate (ABF notice 2025/02); (6) README adds how to read max-FOB/max-freight/min-sale (single-variable, conditional), GST eligibility and financing assumptions; (7) remaining qualitative AIP references were reviewed and carry no numbers. No commercial assumption, engine arithmetic or model output changed (model 0.3.0).

D-031 addendum (owner request, same day): the employer-facing document is renamed "Illustrative Cargo Demonstration" because the commercial inputs are invented but the customs duty rate is authentic ("fully synthetic" was inaccurate). Labels, chart watermark, screenshot banner and README follow; the PDF is rebuilt as three pages with controlled page breaks (`tools/render_example_pdf.py`; replaces `render_synthetic_pdf.py`). The separate 52-week `demo/run_demo.py` remains fully synthetic. File names `synthetic_cargo_example.*` are unchanged so links stay stable. No model change.

## D-032: Wording pass, portfolio release 1.3.3 (2026-12-18)
Owner asked for the public material to read less like generated text. The README, data-rights note and example text were rewritten in plain first-person prose, the remaining "synthetic" labels on the cargo example became "illustrative", and dashes were removed from the public documents. The ZIP hash changes, so the version moves to 1.3.3 to avoid two different v1.3.2 packages. No code, model assumption or number changed (model 0.3.0).

## D-033: Removal of AIP-derived figures from public prose, portfolio release 1.3.4 (2026-12-19)
A review of the public v1.3.3 text found rounded AIP-derived results written into prose in DECISIONS.md, docs/QA_REPORT_M2.md and docs/ISSUE_REGISTER_M2.md (observed-spread averages and dispersion, lag statistics, cushion values, elasticity values, reference-week price and GST figures). The earlier scan only matched a list of phrases and long numbers, so it missed them. Those figures are removed or described in words, the decision substance is unchanged, and D-004 now says AIP data are used in the private analysis only. The private marker list is extended with the missed patterns, and a private numeric audit (`tools/private/public_numeric_audit.py`) compares every number in the withheld outputs with the public text. Version 1.3.4 replaces 1.3.3, which should not be published. No code, model assumption or number changed (model 0.3.0).

## D-034: Release stamp on the employer PDF, README "what this shows" section, portfolio release 1.3.5 (2026-12-19)
A full re-read of the public package found that `docs/examples/ATLAS_Illustrative_Cargo_Demonstration.pdf` still said "portfolio release 1.3.3" inside the 1.3.4 package, because earlier version bumps re-stamped the text files but did not re-render the PDF. The PDF is now regenerated for 1.3.5 and `tools/release_gate.py` fails when the PDF's stamped release differs from `config/release.json` (it needs `pdftotext`; without it the gate prints a note). Older QA and validation pages carry a note that their counts are historical. The README gained a short section on what the project shows about how I work. v1.3.4 is superseded; no code, model or number changed (model 0.3.0).

## D-035: Results edition, portfolio release 1.4.0 (2026-12-19)
Owner decision: publish the results computed from AIP data (paper, memo, factsheet, slides, figures 1 to 4 and `data/processed/headline_numbers.json`), with AIP credited as the source, knowing that AIP's permission has not been obtained (no written reply or refusal on file; the AIP site says all rights reserved). The data are published by AIP for public download, but its site gives no reuse licence, so the remaining risk is a takedown request. Mitigations built in: no AIP files, no raw, daily or weekly series, no Argus-derived series, no observed-spread anchor file; the rights note, README and notices say plainly that permission has not been obtained and that anything will be removed on request; the scanner's results profile (`release/PROFILE`) allows exactly the files listed in `RESULTS_ALLOWED` and still blocks everything else; the code-only profile remains available and is the default of `tools/build_public.py`. The paper's wording on section 132 of the Customs Act is corrected: the text was read in the official compilations; entry timing and dutiable quantity for a real cargo remain unverified. No code, model or number changed (model 0.3.0).

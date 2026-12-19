# ATLAS Milestone-2 release QA report (2026-12-14)

_This page is a snapshot from an earlier stage of the project. Test counts and file counts here are historical; the current ones are in `release/test_summary.json`, `MANIFEST.sha256` and the README._

## Verified (executed in this session)
| Check | Result |
|---|---|
| Full rebuild `python -m src.rebuild_all` (private tree, with AIP/RBA data) | rc 0 |
| Private test suite | 227 run, 1 skipped (missing reference PDF), 0 warnings (`release/test_summary.json`) |
| Public test suite, clean venv from `requirements.lock.txt` | 185 run, 42 skipped (data-dependent, withheld AIP/RBA), 0 failures |
| Independent re-derivation (`tools/audit/recheck_m2.py`, no engine import) | every weekly max-FOB value matches to <\$0.01; duty share, both elasticities, 2023→25 decomposition, GST totals match |
| Engine-based elasticity vs independent | agree to within the mean-of-ratios vs ratio-of-means difference (values are private) |
| Documents generated from `headline_numbers.json`; stale-document gate | passes; fails when a document is edited (tested) |
| Public gate (no `data/raw`, no xlsx, no weekly AIP/RBA-derived series, manifest hashes) | passes; fails when `data/raw` is added (tested) |
| Synthetic demo in clean venv | runs; labelled SYNTHETIC; reproduces no historical result |
| Rendered pages inspected | paper (11 pp), memo (2 pp), factsheet (1 p), figures 0–4 |
| ACCC 2023Q1 | read directly from March-2023 report (p 4, p 44) |

## Numerical differences from the v0.3 release
| Quantity | v0.3 | This release | Reason |
|---|---|---|---|
| Observed spread, mean and s.d. | lag 7 headline | same-quarter headline (values private) | D-014 |
| Base cushion | slightly lower | slightly higher (values private) | D-014 |
| Direct / derived ACCC quarters | 8 / 3 (+1 cited) | 9 / 3 | D-017 |
| "Inside envelope" headline | 12/12 | demoted; named scenarios used | D-015 |
| Duty elasticity | one elasticity | residual and full elasticities defined separately (private values) | D-016 |
| Mutation-test claim | 10/10, 5/5 | withdrawn | D-020 |
All engine outputs (thresholds, GST ledger, indexation) are unchanged.

## Open limitations
- TGP is a list price; realisable offtake price unknown (largest pricing-basis uncertainty).
- Freight, terminal, premium, discount, GST timing are unsupported hypotheses (levels D/E).
- ACCC series is a quarterly five-city retail-component average; 3 of 12 quarters derived; weekly transmission cannot be assessed.
- Not obtained: Platts/Argus, TC7, offtake prices, port tariffs (not searched this milestone).
- Legal, unresolved: Customs Act s 132 text, rate-at-entry timing, dutiable quantity basis, deferred-GST eligibility.
- `config/cargo_assumptions.json` ($745 placeholder), `bridge_scenarios.json`, stage-coded modules and `sofr_e32`/`e33_financing` remain (used by validated stages and regression tests).
- Paper is 11 pages incl. appendices; no external peer review.

## Blocked claims (do not make)
Realised or expected profit; executable arbitrage; that the cushion is missing cost or margin; that the 7-day lag is a real transmission lag; that indexation exposure is capturable; that the synthetic demo reproduces results; that deferred GST eligibility is confirmed.

## Publication blockers (user action)
1. Confirm AIP and RBA terms before publishing the aggregate headline numbers and the weekly-derived outputs (resolved: no AIP files or weekly series are shipped; D-029, D-030 and D-035 record what each edition publishes).
2. Choose a code licence.
3. Optional: a customs-broker opinion.

## Interview deck and dashboard: recommendation
- **Deck (8 slides): worth doing next**, derived from memo (problem; cargo schematic; two spreads; fig 1; duty gearing; GST vs duty liquidity; limits; what data would change the answer). About 2 hours; done when every number is rendered from `headline_numbers.json` and one rehearsal fits 6 minutes.
- **Streamlit dashboard: defer.** It would add little beyond the memo's decision table unless a trader can enter live quotes. If built: inputs FOB, premium, freight, offtake price, discount; output the clearing spread against the named scenarios by calling `wholesale_bridge.compute`. About 1 day; done when outputs equal the engine for 3 regression cases and no formula is duplicated.

# ATLAS Milestone-2 issue register (adversarial review of v0.3 release)

Severity: P0 = changes a published conclusion or number; P1 = materially weak or misleading; P2 = quality. Class: BUG, INTERP (weak interpretation), LEGAL (unresolved), ENH (optional).

| ID | Sev | Class | Where | Evidence found | Consequence | Fix / status | Verification |
|---|---|---|---|---|---|---|---|
| M2-01 | P0 | INTERP | Paper/memo headline lag 7 d | Chosen because it minimised dispersion over n=12 (sample s.d. lower than at lag 0 or 11); ACCC's 11-day lag is a *retail* convention | In-sample selection presented as a headline; overstated precision | Same-quarter is primary; 7/11 d shown as sensitivity (D-014) | Paper sec 3, 4.1; `headline_numbers.json` |
| M2-02 | P0 | INTERP | Paper 4.1 "all 12 inside envelope" | Envelope sets every item to its extreme simultaneously (incoherent corners; a very wide range) | Uninformative test presented as support | Four named coherent scenarios (D-015); envelope kept but demoted | `named_scenarios.json`, tests (6) |
| M2-03 | P0 | INTERP | Paper "duty gearing finding" | Elasticity is an identity of the bridge; two different elasticities conflated (residual vs full) | Mathematical identity read as discovery; definitions blurred | Both defined and tabulated; framed as structural implication (D-016) | `tools/audit/recheck_m2.py` reproduces every weekly value and the decomposition (private data needed); the engine-based elasticity agrees to within the mean-of-ratios vs ratio-of-means difference |
| M2-04 | P1 | BUG (labelling) | `acc_quarterly_gasoil.csv` 2023Q1 | Typed "cited from next report"; Mar-2023 report itself states 99.6 cpl (pp 4, 44) | Understated direct count | Now direct; 9 direct, 3 derived (D-017) | Report re-fetched; test updated |
| M2-05 | P1 | INTERP | Paper test count "218", status 219 | Different snapshots; one string hard-coded | Inconsistent claims | Counts removed from prose; recorded in `release/test_summary.json` by `tools/run_checks.py` | Release gate reads summary |
| M2-06 | P1 | INTERP | Paper "10/10 and 5/5 mutants killed" | Mutation harnesses were ad hoc scripts not shipped in the repo | Claim not reproducible by a reviewer | Claim withdrawn from paper; known-answer and invariant tests remain | grep paper: no mutation claim |
| M2-07 | P1 | BUG (process) | Numbers typed in paper/memo | Hand-typed values could drift from outputs | Stale-number risk | `headline_numbers.json` + `render_docs.py`; gate fails if docs stale (D-018) | `tools/release_gate.py` |
| M2-08 | P1 | INTERP | Memo layout | Oversized title/figure, half-empty page 2, tiny type | Poor employer-facing artifact | Rebuilt as designed 2-page note | Rendered and inspected |
| M2-09 | P1 | INTERP | Fig 2 tornado, fig 3, fig 4 | Cramped corners chart; cash and cost mixed; indexation looked like opportunity | Misleading | Redrawn: ranges with units; cash vs cost panel; hatched conditional scenario | Rendered and inspected |
| M2-10 | P2 | BUG (cosmetic) | Paper negative-number text | Sign formatting | Reads as errors | Positive-magnitude keys | Rendered |
| M2-11 | P2 | ENH | Public repo | No runnable demo without AIP/RBA; 42 tests skip | Reviewer cannot run anything | `demo/run_demo.py` on labelled synthetic inputs (D-019) | `tests/test_demo.py` |
| M2-12 | P2 | ENH | Legacy config | `config/cargo_assumptions.json` ($745 placeholder) and `bridge_scenarios.json` still present; stage-coded modules; `sofr_e32`/`e33_financing` | Possible confusion | Left in place (used by validated stages and regression tests); documented here, not removed to avoid breaking validated functionality | Open |
| L-01 | - | LEGAL | Duty timing | Rate-at-entry from ACN wording (s 132 text since verified verbatim in v1.2; applicability to this cargo not confirmed) | Indexation exposure conditional | Labelled conditional everywhere | Partly resolved (text verified); broker/legal confirmation of applicability open |
| L-02 | - | LEGAL | Dutiable quantity | Loaded vs discharged, 15°C basis unresolved | Duty cost ±0.15% | Scenario assumption (delivered) | Open |
| L-03 | - | LEGAL | Deferred GST eligibility | Assumed | Liquidity scenario only | Labelled hypothetical | Open |
| E-01 | P1 | DATA | TGP vs realisable price | ACCC: few transactions at TGP | Thresholds may be optimistic | Discount placeholder; stated as the main limit | Open: needs offtake data |
| E-02 | P1 | DATA | 2024Q2–Q4 derived | Jun/Sep-2024 reports do not state Gasoil in text; Sep-2024 chart implies ~86.6 for Q3 (derived 86.3) | ±0.2–0.4 cpl | Stay derived; flagged in all outputs | Open |

Items checked and found sound: every weekly max-FOB value re-derived independently; GST totals and peak funding re-derived (private figures); duty schedule agrees with ABF notices (earlier milestone); duty share and elasticity recomputed.

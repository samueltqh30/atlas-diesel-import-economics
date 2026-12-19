# QA report: portfolio release v1.1 (model 0.3.0)

_This page is a snapshot from an earlier stage of the project. Test counts and file counts here are historical; the current ones are in `release/test_summary.json`, `MANIFEST.sha256` and the README._

Date 2026-12-15. Only checks actually run are listed.

## Test and gate results
| Check | Result |
|---|---|
| Private tree, `python3 tools/run_checks.py` | 267 run, 1 skipped (missing reference PDF), 0 warnings, ok |
| Public tree (clean venv from `requirements.lock.txt`) | 225 run, 42 skipped (withheld data), 0 warnings, ok |
| Baseline on the pristine v1.0 archive before changes | 229 run, 1 skipped, ok; rebuild, cross-check, release gate, demo all passed |
| `python3 tools/release_gate.py` (private) and `--public` | PASSED |
| `tools/cross_check.py` (deck, paper, memo, factsheet, README vs `headline_numbers.json`) | passed |
| Synthetic demo (`python -m demo.run_demo`) | ran in private and in the clean public venv |
| New tests | `tests/test_dashboard_service.py` (33), `tests/test_app.py` (5, Streamlit AppTest) |

The third-party `ResourceWarning` from Streamlit's AppTest temporary directory is filtered in `tests/test_app.py`; it is not from ATLAS code.

## What the new tests cover
Known-answer cases against an independent first-principles derivation: base; high freight (exact delta); lower offtake (exact delta); FX shock; duty-date boundary (2025-02-02 vs 2025-02-03); paid vs deferred GST (VoTI, import GST, peak difference, closing cash reconciliation in all three ledgers); payment delay; break-even FOB; break-even freight; minimum sale; boundary substitution residuals in every GST mode; required spread vs max FOB; heatmap cell equals engine call. Invalid inputs: inverted FX, non-positive FX, density, loss, missing sale source, wrong pricing basis (CFR), out-of-schedule and malformed customs date, deferred GST without stated assumption, contradictory timing, NaN/text, discount above TGP, unreachable target (returns none, no negative price). Governance: default is not the legacy 745 placeholder; a typed quote stays USER_ENTERED_UNVERIFIED; JSON export round-trips to identical full-precision outputs; CSV carries inputs, outputs, warnings and versions; scenario IDs are deterministic.
A manual mutation check (changing the cpl conversion constant and doubling insurance) made 4 service tests fail; the code was restored. This is a sanity check, not a mutation-testing campaign.

## UI inspection (actually launched, Chromium via Playwright)
Desktop (1400 px) and narrow (420 px) screenshots of all four pages, in the private tree and in the public tree launched from the clean venv (public: all four pages; page 4 reviewed). Defects found and fixed: KPI card text overflow ("USD 1,143.3/delivered MT" wrapped past its card); scenario table with a truncated last column; mixed-format "peak day" row; evidence-chart legend wording; "quotes" label on FX in the tornado. Known limits: on a narrow screen the input block comes before results, so results need scrolling; wide tables scroll horizontally. No screen-reader or colour-blindness testing beyond using a blue/amber palette with text labels.

## Packaging findings
- The public build initially copied the working `.git` folder (history contains the private snapshot). Fixed: `.git`, `.venv` and `secrets.toml` are excluded and `release_gate.py --public` fails if `.git` or `.venv` is present. The public tree was inspected and has neither. **I did not run a negative test of the new gate rule** (a command that would plant a `.git` folder was blocked by the environment).
- Public manifest: 201 entries.

## Not verified / outstanding
- Legal and tax statements were read through a fetch tool that summarises pages; verbatim provisions were not captured, (correction in v1.2: the ABF notice values were later re-read from the archived PDFs and match; s132 and the GST Act remain unverified) (see `docs/M3_VALIDATION_REPORT.md`). Broker confirmation required.
- AIP and RBA redistribution licences are unconfirmed; the weekly series stay out of the public tree.
- Port dues look conservative and freight, terminal, offtake and premium remain unsupported (M3-04, M3-08). No assumption was changed.
- No public deployment was done or tested; none without owner approval.
- Browser interaction beyond page selection (typing into fields, downloads) was tested through AppTest, not by driving the real browser.

## v1.2 addendum: real-browser end-to-end test
`python tools/e2e_browser.py` starts the app and drives it in headless Chromium (Playwright). 35 of 35 checks passed on 2026-12-15 (`release/e2e_browser_summary.json`). It changes freight, offtake discount and FX; switches among excluding-GST, paid-at-entry and deferred modes; confirms deferred without the eligibility tick shows the explicit refusal and no KPIs, and with the tick gives a lower peak funding than paid-at-entry; enters a wrong-direction FX (1.58) and sees no crash; opens the risk page (heatmap and sensitivity charts rendered), working-capital and evidence pages; and downloads JSON and CSV in each configuration, comparing each exported money figure and every boundary exactly (Decimal equality) with `dashboard_service.evaluate` on the same inputs, and checking that each JSON export re-loads to the same scenario ID and reproduces its outputs. No browser page errors were raised. Not tested: Firefox/Safari, mobile devices beyond the earlier 420 px viewport inspection, concurrent users, or any hosted deployment.

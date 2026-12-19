# ATLAS workflow: core path, supporting modules, legacy

The repository grew in stages (C = cargo economics, D = data and bridge, E = calibration and sensitivity, F = release audit; later "audit milestone" modules). Stage codes are historical labels, kept because tests, manifests and decision-log entries cite them. This page maps them to the workflow a reader needs. Nothing listed as supporting or legacy was removed: each is used by a validated stage or a regression test.

## One-command entry points (`python -m src.cli ...`)
`rebuild` (needs private AIP/RBA data) · `demo` (synthetic) · `docs` (render paper, memo, factsheet, deck) · `checks` (run tests, record counts) · `gate [--public]` (release gate) · `crosscheck` (cross-deliverable consistency).

## Core path (what produces the published numbers)
| Step | Module (stage code) | Role |
|---|---|---|
| 1 | `market_data`, `market_integration` (D1) | Validated weekly Sydney TGP and FX |
| 2 | `diesel_duty` (D2.1) | Verified duty schedule lookup |
| 3 | `wholesale_bridge` (D2.2) | Maximum-FOB boundary (the central engine) |
| 4 | `model_config` + `config/assumptions.json` | Single authoritative cost stack |
| 5 | `spread_anchor`, `named_scenarios`, `spread_sensitivity` | Observed vs required spread, named scenarios |
| 6 | `integrated_transaction` (D4.4E), `working_capital` (D4.4D), `gst_scenarios` | Cash ledger, GST funded vs deferred |
| 7 | `duty_entry_lag` | Duty indexation timing (conditional) |
| 8 | `headline_numbers`, `figures`, `tools/render_docs.py`, `tools/build_deck.js` (private tree only) | Every published number and chart |

## Supporting (validated, kept)
`cargo_decision` (E3.5), `e36_consistency` (E3.6), `pricing_reconciliation` (D4.4F), `time_aware`, `historical_research` (D3), `customs_quantity`, `cargo_economics`, `pricing_normalization`, `evidence_integrity`, `rba_source`, `publication_audit`, `f0_release_audit` (F0), `robustness` (E1), `commercial_sensitivity` (D2.3), `scenario_analysis` (C2).

## Legacy (kept for compatibility, not part of the published results)
- `sofr_e32`, `e33_financing` (E3.2, E3.3): SOFR-linked financing sensitivity; still run by `rebuild_all` and cited by a regression test. The headline financing rate is the flat 6% in `assumptions.json`.
- `assumptions.py` (C3) and `config/cargo_assumptions.json` (contains the legacy duty-exclusive $745 FOB placeholder): audited by `tests/test_assumptions.py` only. **Do not use for results.**
- `config/bridge_scenarios.json`: older scenario file read by `wholesale_bridge` CLI and `historical_research`; `tests/test_model_config.py` fails if it drifts from `assumptions.json`. `config/integrated_transaction_example.json` is the example transaction input for the ledger modules.
- Removed from the public tree only (kept in the private archive): `atlas_*` PDF-extraction experiments, `sofr_calibration`, `tc7_calibration` (no licensed data), `gst_cashflow` (superseded by `gst_scenarios`).

## Why not delete more
Removing a stage-coded module changes which regression tests run and which decision-log entries remain checkable. Further consolidation (renaming `e36_consistency` to a descriptive name, merging the sensitivity modules) is safe only with the private data present to re-verify byte-identical outputs; it is listed as optional future work, not done in this release.

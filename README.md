# ATLAS: economics of a Singapore to Sydney diesel cargo

ATLAS is a Python engine, a Streamlit workbench and a short research paper that I wrote to work out what a 35,000 MT gasoil cargo from Singapore would have to achieve to make sense in Sydney. Give it a Sydney reference price and a cost stack and it solves for the most you could pay FOB, the most freight you could afford, and the lowest price you would have to sell at, after loss, port and terminal costs, customs duty, GST timing and financing.

It is an independent project from a Chemical Engineering student at NUS. The cargo is hypothetical. It is not a backtest, a trading signal, tax or legal advice, or professional trading experience, and nothing in it should be used to commit capital.

**Start here:** the [two-page desk memo](docs/MEMO.pdf), the [one-page factsheet](docs/FACTSHEET.pdf), or the full [research paper](docs/PAPER.pdf) (also as [Markdown](docs/PAPER.md)). The [slides](docs/ATLAS_Deck.pdf) summarise all three.

## What I found
These come from twelve quarters of 2023 to 2025 data, with the Sydney terminal gate price (AIP) set against the ACCC's Singapore Gasoil 10 ppm benchmark. Every result is conditional on the assumptions in the paper.

- **The observed spread is wider than the model needs, but that is not a margin.** Sydney's price over the Singapore benchmark averaged 17.3 A cents per litre. My base cost stack requires about 8.1 cpl, and a full-cost stress requires 14.1. The gap is not evidence of arbitrage: freight, premium and offtake discount are unsupported placeholders, and the Sydney price is a list price.
- **Duty makes the affordable FOB move more than the Sydney price.** Customs duty is a fixed amount per litre (33% of the ex-GST price in 2025), so the maximum FOB is geared to the Sydney price at about 1.6 times. From 2023 to 2025 the price in USD fell 11.3% and the ceiling fell 18.3%. This is arithmetic, not a discovery, but it is the part a buyer who fixes the purchase before the sale has to price.
- **GST is a liquidity item, duty is the cost.** Paying GST at entry raised peak funding by 9.8% in my reference week (USD 39.3m to 43.2m) but changed the financing cost by only USD 10,156 to 16,503. Duty was 34% of peak funding and cannot be recovered.
- **Duty indexation creates a timing exposure, conditionally.** The six increases in the period would have added USD 52,107 to 502,466 per cargo if duty is charged at the rate in force at entry after a price fixed up to a week earlier. This needs a customs broker's view and is not something to trade on.

## What is in the repository
- **Reverse-FOB bridge.** Solves for maximum FOB, maximum freight and minimum sale price, each put back through the full transaction as a check.
- **Cargo P&L, working-capital ledger and duty schedule.** Itemised costs, day-by-day cash with GST at entry or deferred, and the statutory duty rate by entry date.
- **Stress cases.** Freight spike, AUD move, funding cost, payment delay and voyage loss, with a tornado chart and a FOB-by-freight grid.
- **Evidence labels.** Every input says whether it is observed, source-supported, assumed or invented.
- **Research documents.** The paper, memo, factsheet, slides and four figures in `docs/`.

## A worked example you can run
The research uses market data that I cannot redistribute, so the repository also has a worked example that needs none. Its commercial inputs (FOB, freight, sale price, AUD/USD, discount, funding rate, port and terminal allowance) are round numbers I made up. The customs duty rate is the one real input: 0.508 AUD per litre, in force from 3 February 2025 (ABF Customs Notice 2025/02).

![Decision boundary for the illustrative cargo](docs/examples/fig_synthetic_decision_boundary.png)

With FOB at 700, freight at 20, a Sydney reference price of 1.60 AUD/L, AUD/USD at 0.63 and a USD 10/MT target, the engine gives a financing-adjusted contribution of about USD 66 per loaded MT, a maximum FOB of about 755, a maximum freight of about 75 and a minimum sale price of about USD 1,143 per delivered MT. A 10% fall in the AUD pushes the same cargo below target. The full inputs, outputs and a 3-page PDF are in [`docs/examples/`](docs/examples/).

![The workbench with the illustrative inputs](docs/examples/dashboard_synthetic_example.png)

## Data sources and rights
- **AIP terminal gate prices.** The Sydney price series comes from the Australian Institute of Petroleum (AIP) and is credited as the source. I have not obtained AIP's permission to reuse it, and there is no written reply or refusal on file. AIP's website states that all rights are reserved. This repository contains **no AIP data files and no weekly or daily series**. It does contain statistics, tables and figures that I computed from AIP's published prices, in the research documents and `data/processed/headline_numbers.json`. AIP has not reviewed or endorsed this work. If AIP or its members ask me to take any of it down, I will.
- **ACCC.** Quarterly Gasoil 10 ppm figures come from the ACCC's petroleum market reports under CC BY 4.0 (source: ACCC, Petroleum market reports). Three of the twelve quarters are derived, and the paper says how.
- **RBA.** AUD/USD rates are from the Reserve Bank of Australia (source: RBA). The series is not redistributed here.
- **Not used:** Argus, Platts and Baltic series. See [`docs/DATA_RIGHTS_AND_LIMITATIONS.md`](docs/DATA_RIGHTS_AND_LIMITATIONS.md) and [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).

## Limitations
- This is not an executable trade or a backtest and it has no realised margin. A real deal needs an executable FOB price, freight, an offtake price, advice from a customs broker and the firm's own limits.
- Freight, premium, offtake discount and the USD 16 per MT combined port and terminal allowance are assumptions, not published prices. Treat the allowance as an unverified composite.
- The Sydney price is a posted list price, and the Singapore benchmark is a quarterly retail-component average, not a cargo price.
- GST deferral and customs timing are scenarios. I read the statutory text in the official compilations, but how it applies to a real cargo is for a customs broker.
- The full pipeline needs the AIP and RBA files, which are not here. Tests that need them are skipped on purpose.

## Running it
```
pip install -r requirements.lock.txt
python tools/synthetic_example.py          # rebuilds the worked example in build_output/
python -m demo.run_demo                    # a small demonstration run on made-up weekly data
python tools/run_checks.py                 # unit tests, with exact counts (last recorded run: release/test_summary.json)
python tools/verify_synthetic_example.py   # re-derives the example's numbers independently
python tools/release_gate.py --public      # release checks; clears regenerable caches, then scans
streamlit run app/streamlit_app.py         # the workbench
```
Tests that need the withheld market data skip on purpose. If Streamlit is missing or too old, five app tests skip as well; `run_checks.py` prints a note and `--require-deps` turns it into a failure. Scripts write scratch output to `build_output/`, which git ignores. The files in `docs/examples/` are refreshed only with `python tools/synthetic_example.py --update-docs`.

## What this project shows about how I work
- **Modelling with checks built in.** Every solved boundary is substituted back into the full transaction, and a separate script re-derives the worked example's numbers.
- **Honest labelling.** Each input is graded by evidence. The paper separates the observed spread from the required spread and does not treat the gap as profit.
- **Cash and tax mechanics, not only price.** Fixed per-litre duty, GST timing and a funding ledger decide how much capital a physical cargo ties up.
- **Release discipline.** Automated tests, a release gate, a content scanner and a manifest of file hashes. `DECISIONS.md` records corrections as they happened.

## Layout
`src/` holds the engines, `app/` the Streamlit workbench, `config/` the assumptions, the duty schedule and the ACCC observations, `tests/` the tests, `tools/` the release gate and scanner, and `docs/` the research documents, methodology, evidence register, legal evidence status and data-rights note.

## Licence
The code is under the Apache License 2.0 (`LICENSE`, `NOTICE`). The documents are all rights reserved by the author unless stated otherwise. Third-party material is listed in `THIRD_PARTY_NOTICES.md` and is not relicensed. This is portfolio release v1.4.0 (results edition), model 0.3.0.

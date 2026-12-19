# Data rights and limitations (public summary)

## Data sources and treatment
| Source | Status | In this repository |
|---|---|---|
| ACCC *Report on the Australian petroleum market* | CC BY 4.0, attribution in `THIRD_PARTY_NOTICES.md` | Quarterly gasoil observations in `config/acc_quarterly_gasoil.csv` |
| Australian Institute of Petroleum (AIP) terminal gate prices | **Permission to reuse has not been obtained.** The AIP site states "All Rights Reserved" and gives no reuse licence; no written reply or refusal from AIP is on file. AIP weekly reports may also contain third-party (price-reporting) data | **No AIP data files and no raw, daily or weekly series.** The research documents and `data/processed/headline_numbers.json` do contain statistics, tables and figures that I computed from AIP's published prices; AIP is credited as the source |
| RBA AUD/USD | RBA notice makes most material CC BY 4.0; the daily series is sourced from a third party | Series not redistributed; results that use it appear in the research documents, credited "Source: RBA" |
| Customs duty schedule, ABF notices, legislation, port tariffs | Public documents | Rates and citations only, no copied document sets |
| Platts, Argus, Baltic, TC7 | Licensed | Not used |

The package is built and scanned so that it leaves out AIP's files and series and any weekly or daily data derived from them (`tools/public_scan.py` and the release gate). I decided to publish my computed results with AIP credited as the source, knowing that I have not obtained permission. AIP has not reviewed or endorsed this work, and I will remove anything it asks me to remove.

## What the results mean
- Outputs are conditional screening arithmetic for a hypothetical cargo. They are not quotes, forecasts, advice or an executable signal.
- Freight, premium, discount and the port-plus-terminal allowance are assumptions with stated evidence status.
- Customs timing, dutiable quantity and GST deferral eligibility are scenario inputs. A customs broker would need to confirm them.
- The worked example in `docs/examples/` uses round numbers I made up for the commercial inputs. Its one real input is the statutory customs duty rate. It contains no market data.

This is not legal advice. The rights statements reflect what I knew on 15 December 2026 and I will update them if permissions change.

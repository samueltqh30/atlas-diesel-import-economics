# Third-party notices and attributions

The Apache-2.0 licence in `LICENSE` covers only the original ATLAS source code. Everything below belongs to others and is used under its own terms.

## Data and documents
| Material | Owner | Terms | How it appears here |
|---|---|---|---|
| Quarterly petroleum-market report figures (Gasoil 10 ppm, AUD/USD, retail margins) in `config/acc_quarterly_*` | Australian Competition and Consumer Commission (ACCC) | Creative Commons Attribution 4.0 International (CC BY 4.0). Attribution: "Source: ACCC, Petroleum market reports" with the report name and quarter as given in the file; changes made by ATLAS (extraction, unit conversion) are indicated in the file notes. | Included, with attribution |
| Terminal gate price series | Australian Institute of Petroleum (AIP) | "Copyright ... All Rights Reserved"; no reuse licence found on aip.com.au as read on 2026-12-15. Permission to reuse has not been obtained (no written reply or refusal exists). | **Not included**: no AIP data files or series. Statistics, tables and figures computed from AIP's published prices appear in the research documents and `data/processed/headline_numbers.json`, with AIP credited as the source. AIP has not reviewed or endorsed them; removed on request. |
| AUD/USD exchange rates (RBA F11) | Reserve Bank of Australia, sourced from WM/Reuters (Thomson Reuters) | RBA places "Financial Data" under special terms (Notice section 5, attribution "Source: RBA [year]", no implied endorsement) and excludes third-party-sourced material from CC BY 4.0; see `docs/DATA_RIGHTS_REGISTER.md` | **Not included** (raw and weekly-derived series withheld) |
| Customs notices (ACN 2022/41 to 2025/19), customs and GST legislation | Australian Border Force; Commonwealth of Australia | Government publications; the Federal Register of Legislation licenses most content under CC BY 4.0 | Cited with identifiers; archived copies are not redistributed here |
| Port charges schedules (Port Authority of NSW, NSW Ports) | respective owners | all rights reserved by the owners | Cited; figures reproduced only as short factual rates with source and date |
| Argus, Platts, Baltic Exchange series | licensors | licensed, paid | None obtained or included |

## Software dependencies (not modified or redistributed by this repository; installed by the user)
| Package | Licence (from installed package metadata) |
|---|---|
| pandas | BSD-3-Clause |
| numpy | BSD-3-Clause and others (see package) |
| matplotlib | Matplotlib licence (PSF-based) |
| openpyxl | MIT |
| pdfplumber | MIT |
| requests | Apache-2.0 |
| streamlit | Apache-2.0 |
| plotly | MIT |
Development-only tools used to produce documents (not required to run the code): pptxgenjs, python-pptx, LibreOffice, Playwright/Chromium.

This file is an engineering summary, not legal advice. Check each licence text before relying on it.

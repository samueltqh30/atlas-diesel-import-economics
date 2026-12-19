# ATLAS source register and verification status

**Important:** a credible institution is not evidence that every numerical entry has been checked against the primary document. Statuses below distinguish those claims. Source links were carried forward from the original repository; this audit did not independently retrieve every linked government document.

| Input | Primary origin | Link / identification | Current evidence status |
|---|---|---|---|
| Sydney terminal gate diesel | Australian Institute of Petroleum, ORIMA Research | https://www.aip.com.au/pricing/terminal-gate-prices | Original workbook supplied and parsed; source methodology and redistribution conditions require review |
| AUD/USD | Reserve Bank of Australia, F11.1, FXRUSD | https://www.rba.gov.au/statistics/tables/ | Converted user-supplied series; cross-check against official original before release |
| Diesel excise-equivalent duty | Australian Taxation Office / Australian Border Force | See each row of `config/diesel_duty_2023_2025.csv` | **PROVISIONAL:** rates entered in prior stages; individual rates, start dates, tariff classification and import applicability NOT independently certified in this review |
| GST rules | ATO / ABF | https://www.ato.gov.au/ ; https://www.abf.gov.au/ | General accounting treatment only; eligibility for credits/deferral unverified |
| International gasoil prices | AIP reports derived from Argus | https://www.aip.com.au/ | Only sample PDF extraction verified; not used in core 2023-25 model |
| TC7 freight | Baltic Exchange | https://www.balticexchange.com/ | Route definition reference only; **no historical freight series**; scenario freight is hypothetical |
| Cargo density 0.835 kg/L | User-configured model assumption | N/A | HYPOTHETICAL; not a certified cargo assay |
| Freight, terminal costs, discounts, losses, finance | User-configured scenario | `config/bridge_scenarios.json` | HYPOTHETICAL; not observed market data |

## Citation protocol
1. Cite the **exact original source and date** for each historical observation or statutory rate. Keep PDF/page/table or workbook sheet/cell details in a private evidence ledger.
2. Distinguish OBSERVED, STATUTORY-PROVISIONAL, and HYPOTHETICAL in charts and captions.
3. Do not copy raw licensed Argus/Platts/Baltic observations into a public repository. Seek permission for any AIP-derived data redistribution.
4. Before publishing numeric duty tables, verify the actual official ATO/ABF instrument effective on each date. The CSV source URL alone is not sufficient.
5. Do not interpret wholesale reference prices as executable cargo sales quotes.

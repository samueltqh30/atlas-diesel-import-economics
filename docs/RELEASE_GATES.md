# ATLAS publication gates - 2026-12-13

## Current conclusion
The 2023–2025 study estimates **conditional FOB affordability thresholds** from Sydney terminal gate prices under explicitly hypothetical import costs. It does **not** estimate realised importer margins or identify historical arbitrage trades.

## Open gates (must resolve before publication of numerical claims)
1. **Fuel duty:** Verify every historical effective date and rate against an original ATO/ABF statutory source, the diesel tariff classification and dutiable quantity. Independent audit (2026-12-14) verified all seven rates and effective dates in `config/diesel_duty_2023_2025.csv` against ACN 2022/41, 2023/03, 2023/33, 2024/02, 2024/29, 2025/02, 2025/19 (tariff subheading 2710.19.28) and the ATO workbook. Classification of the specific cargo and the dutiable-quantity basis remain unresolved.
2. **GST:** Determine actual importer registration, recovery and deferral assumptions. GST funding is not integrated into historical thresholds.
3. **Quantity and density:** 0.835 kg/L is a scenario assumption. Dutiable litres are not automatically equal to delivered litres; customs measurement rules and temperature basis require confirmation.
4. **Timing:** TGP, FX and duty are indexed to the reference Friday. Actual FOB fixing, customs entry and ex-terminal sale dates differ. No executable historical trade is implied.
5. **Costs:** Freight $20/MT, terminal $12/MT, wholesale discount $8/MT and financing terms are not observed historical quotations. Present scenario ranges rather than factual market rates.
6. **Rights:** Confirm permission before distributing AIP source workbooks or processed wholesale observations. The public-source ZIP must not include raw proprietary series.
7. **Historical numbers:** Annual means and Shapley allocation are model outputs. Cite AIP, RBA and government duty instruments, separately from scenario assumptions.

## Exact sources and evidence standards
- AIP wholesale series: https://www.aip.com.au/pricing/terminal-gate-prices - retain original workbook, Notes tab, access date and hash.
- RBA FXRUSD: https://www.rba.gov.au/statistics/tables/ - retain F11 workbook and note fixing convention.
- ATO: https://www.ato.gov.au/businesses-and-organisations/gst-excise-and-indirect-taxes/excise-on-fuel-and-petroleum-products/excise-duty-rates-for-fuel-and-petroleum-products - match every rate to its effective interval.
- ABF: https://www.abf.gov.au/ - customs duty, import GST and measurement basis require primary documents and transaction-specific verification.

**Source status:** These URLs identify authoritative publishers, not independent confirmation of every claim. Do not promote an unverified number merely because its URL belongs to an official organisation.

## Calculation architecture
`src.wholesale_bridge.compute` is the single authority for the conditional threshold. `src.historical_research.threshold` constructs a counterfactual input and delegates to that bridge. The Shapley analysis remains a descriptive accounting decomposition, not causal inference.

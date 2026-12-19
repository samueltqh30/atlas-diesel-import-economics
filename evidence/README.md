# ATLAS primary-source evidence archive

This folder preserves **original documents** separately from the model inputs. `evidence_register.csv` identifies the source, exact relevant section, file hash, and evidence limitations. A checksum proves file identity, **not** legal applicability or permission to redistribute.

## Traceability
- AIP workbook: `evidence/aip/` -> `data/raw/AIP_TGP_Data_11-Dec-2026.xlsx` -> `src.market_data` -> processed TGP.
- RBA originals: `evidence/rba/` -> `data/raw/audusd_daily.csv` (cleaned derivative) -> `src.market_integration`. The original-to-CSV transformation still needs a separately reproducible conversion script and a row-by-row reconciliation.
- ATO workbook: `evidence/ato/` -> `config/diesel_duty_2023_2025.csv` (manually curated schedule) -> `src.diesel_duty`. Domestic excise versus customs equivalence is separately evidenced.
- ABF and legislation: legal and reporting support, **not** additional market time-series inputs.

## Open evidence gates
1. Archive and pin the six 2023-2025 ABF indexation notices to tariff item 2710.19.28 and exact pages.
2. Confirm applicable historical customs tariff versions and classification for specified product.
3. Establish whether 15 C correction and rounding are legally required for direct customs import, distinct from domestic excise.
4. Preserve verified GST valuation/credit/deferral sources; model still has simplified GST assumptions.
5. Review copyright and licensing before distributing raw AIP/RBA/ATO files.
6. Calibrate TC7 freight and commercial cost assumptions or retain as exploratory.

**Never treat missing evidence as verified.** Do not publish this private archive.

# Items to verify against official sources

**Highest priority: every entry in both rate files.** They were compiled from
memory of commonly used rates and the GST 2.0 press summary, and are marked
`"confidence": "low"`.

| # | Item | Where | Why unsure | Check against |
|---|------|-------|-----------|---------------|
| 1 | All rates in `gst_rates_2025-09-22.json` (e.g. cement 18%, ACs 18%, tyres 18%, soap/shampoo 5%, butter/ghee/cheese 5%, biscuits 5%, packaged water 5%, notebooks 0%, utensils 5%, bicycles/toys 5%, small cars/bikes ≤350cc 18%, apparel ≤ ₹2,500 5%, aerated drinks 40%, tobacco 28% + cess) | `data/rates/` | From GST Council 56th meeting summary | Notification 9/2025 & 10/2025-CT(Rate) dated 17-Sep-2025 |
| 2 | All rates in `gst_rates_2017-07-01.json` (pre GST 2.0) | `data/rates/` | Many amendments 2017–2025 | Notification 1/2017-CT(Rate) as amended |
| 3 | Effective date of GST 2.0 = 22-Sep-2025 | `rates/index.json` | | Notification 9/2025-CT(Rate) |
| 4 | Services rates (restaurants 5% no ITC, GTA 5%/18%, hotels ≤ ₹7,500 5%) | rate files | Services notification changed too | Notification 15/2025-CT(Rate) (number to verify) |
| 5 | HSN digit rule: 4 digits (AATO ≤ ₹5 Cr, B2C optional), 6 digits (> ₹5 Cr) | `data/config.json` | | Notification 78/2020-CT |
| 6 | Chapter and heading descriptions (abridged) | `data/hsn_sac.csv` | Shortened from memory of the HS nomenclature | Customs Tariff First Schedule / GST portal HSN master |
| 7 | SAC 6-digit codes (997212, 998221, 998222, 998231, 998232, 998311, 998313, 998314, 998315, 998361, 998513, 998713) | `data/hsn_sac.csv` | Recalled from the SAC scheme | Annexure to Notification 11/2017-CT(Rate) |
| 7a | Starter dataset size is 210 codes (README and `dataset_meta.json` → `code_count`, enforced by a test) | `data/dataset_meta.json` | Update the count if codes are added by hand | - |
| 8 | GST portal download location of the HSN master | `dataset_meta.json` | Link changes over time | gst.gov.in |
| 9 | Column names in the official master (`HSN_CD`, `HSN_Description`, `SAC_CD`, …) | `tools.py` (`CODE_HEADERS`, `DESC_HEADERS`) | Script also accepts several variants | The downloaded file |

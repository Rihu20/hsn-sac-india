# hsn-sac-india

> Find the right **HSN / SAC code** by typing a word ("laptop", "audit", "tyres" — typos are OK) or a code prefix, check the **HSN digit rule** for your turnover, and see the **GST rate** from versioned, date-aware rate files.

> ⚠️ **The bundled dataset is a starter set of 210 codes, not the full official list.**
> It covers all HS chapters 01–98, common 4-digit headings and common SAC codes.
> Codes not in it are reported as "not in the bundled dataset", and `search` /
> `lookup` print a one-line notice (to stderr, once per run; hide it with
> `HSN_SAC_QUIET=1`). To load the full official HSN/SAC master:
>
> 1. Download the HSN/SAC master Excel from the GST portal (Search HSN/SAC → download).
> 2. `pip install -e ".[excel]"` in a clone of this repo.
> 3. `python scripts/update_dataset.py HSN_SAC.xlsx --dry-run` to preview the changes.
> 4. `python scripts/update_dataset.py HSN_SAC.xlsx` to write `data/hsn_sac.csv` (this also
>    sets `starter: false` in `data/dataset_meta.json`, which turns the notice off).
> 5. `hsn-sac check-dataset` and `pytest`, then reinstall.

[![CI](https://github.com/Rihu20/hsn-sac-india/actions/workflows/ci.yml/badge.svg)](https://github.com/Rihu20/hsn-sac-india/actions)
![Python](https://img.shields.io/badge/python-3.9%2B-blue) ![License: MIT](https://img.shields.io/badge/license-MIT-green)

> ⚠️ **Rate disclaimer.** GST rates depend on the exact 8-digit tariff item,
> description, conditions, value thresholds and exemption notifications. The
> bundled rate files are a heading-level convenience summary, are **not legal
> advice**, and may be incomplete or out of date. Always confirm against the CBIC
> rate notifications before invoicing.

## Install

```bash
pip install hsn-sac-india
pip install "hsn-sac-india[excel]"   # to import the official Excel master
```

## Usage

### 1. Fuzzy keyword search

```python
from hsn_sac_india import search

for r in search("lapto"):           # typo-tolerant
    print(r.code.code, r.code.description, r.score)
# 8471 Automatic data processing machines and units thereof (computers) ...
search("audit", kind="SAC")[0].code.code     # '998221'
```

### 2. Code prefix search and lookup

```python
from hsn_sac_india import search_code, lookup

[c.code for c in search_code("85")][:5]      # ['85', '8504', '8507', '8516', '8517']
lookup("84713010").code                       # '8471' (closest parent in the dataset)
```

### 3. GST rate on a date (versioned)

```python
from datetime import date
from hsn_sac_india import get_rate

get_rate("8415", date(2025, 9, 1)).rate      # 28   (before GST 2.0)
r = get_rate("8415", date(2025, 10, 1))
r.rate, r.version, r.notes                   # (18, '2025-09-22', 'Air conditioners reduced from 28%')
print(r.disclaimer)
```

### 4. HSN digit rule for your turnover

```python
from hsn_sac_india import required_digits, validate_hsn

required_digits(aato_crore=3)               # 4
required_digits(aato_crore=3, b2c=True)     # 0  (optional on B2C invoices)
validate_hsn("8471", aato_crore=12)         # ["'8471' has 4 digits; at least 6 required ..."]
```

### 5. Command line

```bash
hsn-sac search mobile phone
hsn-sac search consulting --type sac
hsn-sac code 8517
hsn-sac rate 8703 --date 2025-10-01
hsn-sac validate 8471 998314 --aato-crore 7
```

### 6. Load the full official HSN/SAC master (contributors)

```bash
# download the HSN/SAC master Excel from the GST portal, then:
python scripts/update_dataset.py HSN_SAC.xlsx --dry-run   # see what changes
python scripts/update_dataset.py HSN_SAC.xlsx             # write src/.../data/hsn_sac.csv
hsn-sac check-dataset && pytest
```

The script keeps existing keywords, restores leading zeros Excel removed
(`401 → 0401`), sorts the file for clean diffs, and prints added / removed /
changed codes for your PR description.

## Data files

| File | What |
|------|------|
| `data/hsn_sac.csv` | `code,type,description,keywords` |
| `data/dataset_meta.json` | dataset version, source, coverage, `last_verified` |
| `data/rates/index.json` | rate versions + effective dates + disclaimer |
| `data/rates/gst_rates_<date>.json` | heading-level rates with `source`, `last_verified` |
| `data/config.json` | HSN digit rules by turnover, allowed lengths, search settings |

## हिंदी सारांश

`hsn-sac-india` से आप शब्द लिखकर (जैसे "laptop", "audit" — स्पेलिंग की गलती चलेगी) या
कोड के शुरू के अंक डालकर सही HSN/SAC कोड ढूँढ सकते हैं। टर्नओवर के हिसाब से HSN के
कितने अंक ज़रूरी हैं, यह भी जाँचता है, और तारीख़ के अनुसार GST रेट (अलग वर्ज़न वाली फ़ाइल
से) दिखाता है। रेट हमेशा CBIC नोटिफ़िकेशन से मिलाकर ही इस्तेमाल करें।

## Contributing

Dataset and rate corrections are the most valuable contributions — please cite
the notification. See [CONTRIBUTING.md](CONTRIBUTING.md) and
[GOOD_FIRST_ISSUES.md](GOOD_FIRST_ISSUES.md).

## License

MIT © Himanshu Dhyani

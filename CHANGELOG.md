# Changelog

All notable changes to this project are documented here. Format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions follow
[SemVer](https://semver.org/).

## [Unreleased]

### Added
- One-line notice on stderr (once per process) when `search`, `search_code` or
  `lookup` run on the starter dataset; silence with `HSN_SAC_QUIET=1` or
  `set_starter_notice(False)`. `is_starter_dataset()`.
- `dataset_meta.json` → `starter`, `code_count`; `scripts/update_dataset.py` sets
  `starter: false` after importing the official master (`tools.mark_full_dataset`).

### Fixed
- README now says at the top that the bundled dataset is a starter set of 210 codes
  (it previously said ~240) and lists the steps to load the full master.

## [0.1.0] - 2026-11-27

### Added
- Starter HSN/SAC dataset (all chapters, common headings and SAC codes).
- `lookup`, `search_code` (prefix) and `search` (fuzzy keyword) functions.
- Versioned GST rate files (pre GST 2.0 and from 22-Sep-2025) with `get_rate(code, date)`.
- HSN digit rules by turnover (`required_digits`, `validate_hsn`).
- `scripts/update_dataset.py` and `hsn-sac update-dataset` / `check-dataset`.
- `hsn-sac` CLI.

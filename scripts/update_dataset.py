"""Contributor helper: import the official HSN/SAC master into the bundled dataset.

Usage (from the repo root):

    python scripts/update_dataset.py HSN_SAC.xlsx
    python scripts/update_dataset.py HSN_SAC.xlsx --dry-run
    python scripts/update_dataset.py HSN_SAC.xlsx --replace     # drop codes not in the file

Then run ``pytest`` and ``hsn-sac check-dataset``, update ``dataset_meta.json``
(``version``, ``last_verified``) and open a pull request.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from datetime import date  # noqa: E402

from hsn_sac_india.tools import check_dataset, mark_full_dataset, update_dataset  # noqa: E402

DATASET = ROOT / "src" / "hsn_sac_india" / "data" / "hsn_sac.csv"
META = ROOT / "src" / "hsn_sac_india" / "data" / "dataset_meta.json"


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("sources", nargs="+", help="Official HSN/SAC master .xlsx or .csv file(s)")
    p.add_argument("--replace", action="store_true")
    p.add_argument("--dry-run", action="store_true")
    a = p.parse_args()
    report = update_dataset(a.sources, DATASET, keep_existing=not a.replace, dry_run=a.dry_run)
    print(report.summary())
    for label, items in (("added", report.added), ("removed", report.removed), ("changed", report.changed)):
        if items:
            print(f"{label}: {', '.join(items[:30])}{' ...' if len(items) > 30 else ''}")
    problems = [] if a.dry_run else check_dataset(DATASET)
    for prob in problems:
        print("PROBLEM:", prob)
    if not a.dry_run and not problems:
        mark_full_dataset(META, report.total, f"{date.today():%Y.%m.%d}-official")
        print(f"dataset_meta.json updated: starter=false, code_count={report.total} "
              "(now set last_verified and commit)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())

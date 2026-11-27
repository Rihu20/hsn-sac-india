"""``hsn-sac search|code|rate|validate|update-dataset``"""

from __future__ import annotations

import argparse
import sys
from datetime import date
from typing import List, Optional

from . import __version__
from .core import get_rate, lookup, search, search_code, validate_hsn
from .tools import check_dataset, update_dataset


def _rate_line(code: str, on: Optional[date]) -> str:
    info = get_rate(code, on)
    if info is None:
        return "  GST rate: not in bundled rate file"
    rate = "outside GST / varies" if info.rate is None else f"{info.rate:g}%"
    text = f"  GST rate (v{info.version}, via {info.matched_prefix}): {rate}"
    for label, val in (("condition", info.condition), ("cess", info.cess), ("notes", info.notes)):
        if val:
            text += f"\n    {label}: {val}"
    return text


def main(argv: Optional[List[str]] = None) -> int:
    p = argparse.ArgumentParser(prog="hsn-sac", description="Search Indian HSN/SAC codes and GST rates.")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("search", help="Fuzzy keyword or code-prefix search")
    s.add_argument("query", nargs="+")
    s.add_argument("--limit", type=int, default=10)
    s.add_argument("--type", choices=["hsn", "sac"])
    c = sub.add_parser("code", help="Show one code (and its children)")
    c.add_argument("code")
    r = sub.add_parser("rate", help="GST rate for a code")
    r.add_argument("code")
    r.add_argument("--date", help="YYYY-MM-DD (default today)")
    v = sub.add_parser("validate", help="Check HSN digits for your turnover")
    v.add_argument("codes", nargs="+")
    v.add_argument("--aato-crore", type=float, default=0, help="Aggregate annual turnover in crore")
    v.add_argument("--b2c", action="store_true", help="B2C invoice")
    u = sub.add_parser("update-dataset", help="Import official HSN/SAC master Excel/CSV into the dataset")
    u.add_argument("sources", nargs="+")
    u.add_argument("--dataset", required=True, help="Path to hsn_sac.csv to update")
    u.add_argument("--replace", action="store_true", help="Drop codes not present in the sources")
    u.add_argument("--dry-run", action="store_true")
    sub.add_parser("check-dataset", help="Run dataset sanity checks")
    a = p.parse_args(argv)

    if a.cmd == "search":
        results = search(" ".join(a.query), a.limit, a.type.upper() if a.type else None)
        if not results:
            print("No matches")
            return 1
        for res in results:
            print(f"{res.code.code:<8} {res.code.type}  {res.code.description}")
        return 0
    if a.cmd == "code":
        entry = lookup(a.code)
        if entry is None:
            print(f"{a.code}: not found")
            return 1
        exact = entry.code == a.code.replace(".", "")
        print(f"{entry.code} [{entry.type}] {entry.description}" + ("" if exact else f"  (closest parent of {a.code})"))
        for child in search_code(entry.code)[1:20]:
            print(f"  {child.code:<8} {child.description}")
        print(_rate_line(a.code, None))
        return 0
    if a.cmd == "rate":
        on = date.fromisoformat(a.date) if a.date else None
        print(a.code)
        print(_rate_line(a.code, on))
        info = get_rate(a.code, on)
        if info:
            print(f"\nDISCLAIMER: {info.disclaimer}")
        return 0 if info else 1
    if a.cmd == "validate":
        bad = 0
        for code in a.codes:
            problems = validate_hsn(code, a.aato_crore, a.b2c)
            print(f"{code}: {'OK' if not problems else '; '.join(problems)}")
            bad += bool(problems)
        return 1 if bad else 0
    if a.cmd == "update-dataset":
        rep = update_dataset(a.sources, a.dataset, keep_existing=not a.replace, dry_run=a.dry_run)
        print(rep.summary())
        return 0
    problems = check_dataset()
    for prob in problems:
        print(prob)
    print("dataset OK" if not problems else f"{len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())

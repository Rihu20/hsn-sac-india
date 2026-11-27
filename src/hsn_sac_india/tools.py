"""Dataset maintenance: import the official HSN/SAC master into ``hsn_sac.csv``.

Used by ``scripts/update_dataset.py`` and ``hsn-sac update-dataset``. The output
is sorted and stable, so a contributor's PR shows a clean diff.
"""

from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple, Union

from .core import Code, parse_dataset

PathLike = Union[str, Path]

CODE_HEADERS = ("hsn_cd", "hsn code", "hsn", "sac_cd", "sac code", "sac", "code")
DESC_HEADERS = ("hsn_description", "description", "sac_description", "desc", "description of goods")


@dataclass
class UpdateReport:
    added: List[str] = field(default_factory=list)
    removed: List[str] = field(default_factory=list)
    changed: List[str] = field(default_factory=list)
    total: int = 0

    def summary(self) -> str:
        return (f"{self.total} codes: +{len(self.added)} added, -{len(self.removed)} removed, "
                f"~{len(self.changed)} description changes")


def _rows_from_file(path: Path) -> Iterable[Tuple[str, str]]:
    """Yield (code, description) from every sheet of an Excel file or a CSV."""
    if path.suffix.lower() == ".csv":
        with path.open(newline="", encoding="utf-8-sig") as fh:
            tables = [list(csv.reader(fh))]
    else:
        from openpyxl import load_workbook

        wb = load_workbook(path, read_only=True, data_only=True)
        tables = [[list(r) for r in ws.iter_rows(values_only=True)] for ws in wb.worksheets]
        wb.close()
    for table in tables:
        header_idx = None
        for i, row in enumerate(table[:10]):  # header may not be on the first row
            names = [str(c or "").strip().lower() for c in row]
            if any(n in CODE_HEADERS for n in names) and any(n in DESC_HEADERS for n in names):
                header_idx = i
                ci = next(j for j, n in enumerate(names) if n in CODE_HEADERS)
                di = next(j for j, n in enumerate(names) if n in DESC_HEADERS)
                break
        if header_idx is None:
            continue
        for row in table[header_idx + 1:]:
            if len(row) <= max(ci, di):
                continue
            raw = row[ci]
            if isinstance(raw, float) and raw.is_integer():
                raw = int(raw)
            code = re.sub(r"\D", "", str(raw or ""))
            desc = re.sub(r"\s+", " ", str(row[di] or "")).strip()
            if code and desc:
                yield code, desc


def _pad(code: str) -> str:
    """Excel drops leading zeros: 401 -> 0401 (HSN codes have even length)."""
    return "0" + code if len(code) % 2 else code


def update_dataset(sources: Sequence[PathLike], dataset: PathLike, keep_existing: bool = True,
                   dry_run: bool = False) -> UpdateReport:
    """Merge official master file(s) into the dataset CSV.

    Keywords already in the dataset are kept. With ``keep_existing`` codes not
    present in the sources stay (useful when importing only HSN or only SAC).
    """
    ds = Path(dataset)
    old: Dict[str, Code] = parse_dataset(ds.read_text(encoding="utf-8")) if ds.exists() else {}
    new: Dict[str, Code] = dict(old) if keep_existing else {}
    report = UpdateReport()
    for src in sources:
        for code, desc in _rows_from_file(Path(src)):
            code = _pad(code)
            kind = "SAC" if code.startswith("99") else "HSN"
            prev = old.get(code)
            new[code] = Code(code, kind, desc, prev.keywords if prev else ())
            if prev is None:
                report.added.append(code)
            elif prev.description != desc:
                report.changed.append(code)
    report.removed = sorted(set(old) - set(new))
    report.total = len(new)
    if not dry_run:
        buf = io.StringIO()
        w = csv.writer(buf, lineterminator="\n")
        w.writerow(["code", "type", "description", "keywords"])
        for code in sorted(new):
            c = new[code]
            w.writerow([c.code, c.type, c.description, " ".join(c.keywords)])
        ds.write_text(buf.getvalue(), encoding="utf-8")
    return report


def mark_full_dataset(meta_path: PathLike, code_count: int, version: str) -> None:
    """Update ``dataset_meta.json`` after importing the official master (turns the starter notice off)."""
    import json

    p = Path(meta_path)
    meta = json.loads(p.read_text(encoding="utf-8"))
    meta.update(starter=False, code_count=code_count, version=version,
                coverage=f"Imported from the official HSN/SAC master ({code_count} codes).")
    p.write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def check_dataset(dataset: Optional[PathLike] = None) -> List[str]:
    """Sanity checks contributors (and CI) run before a PR. Returns problems."""
    from .core import _data_text

    text = Path(dataset).read_text(encoding="utf-8") if dataset else _data_text("hsn_sac.csv")
    problems = []
    seen = set()
    for n, row in enumerate(csv.DictReader(io.StringIO(text)), start=2):
        code = row.get("code", "")
        if not re.fullmatch(r"\d{2}(\d{2}){0,3}", code):
            problems.append(f"line {n}: code '{code}' must be 2, 4, 6 or 8 digits")
        if code in seen:
            problems.append(f"line {n}: duplicate code {code}")
        seen.add(code)
        expected = "SAC" if code.startswith("99") else "HSN"
        if row.get("type") != expected:
            problems.append(f"line {n}: code {code} should have type {expected}")
        if not (row.get("description") or "").strip():
            problems.append(f"line {n}: description missing")
    return problems

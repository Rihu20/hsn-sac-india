"""HSN/SAC dataset: lookup, prefix search, fuzzy keyword search, digit rules, rates."""

from __future__ import annotations

import csv
import io
import json
import os
import re
import sys
from dataclasses import dataclass, field
from datetime import date, datetime
from difflib import SequenceMatcher, get_close_matches
from functools import lru_cache
from importlib import resources
from typing import Any, Dict, List, Optional, Tuple


@dataclass(frozen=True)
class Code:
    """One HSN or SAC entry."""

    code: str
    type: str  # "HSN" or "SAC"
    description: str
    keywords: Tuple[str, ...] = ()

    @property
    def chapter(self) -> str:
        return self.code[:2]

    @property
    def is_service(self) -> bool:
        return self.type == "SAC"


@dataclass
class SearchResult:
    code: Code
    score: float


@dataclass
class RateInfo:
    """GST rate for a code from the versioned rate files."""

    code: str
    matched_prefix: str
    rate: Optional[float]
    version: str
    condition: str = ""
    notes: str = ""
    cess: str = ""
    source: str = ""
    disclaimer: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)


def _data_text(*parts: str) -> str:
    node = resources.files("hsn_sac_india").joinpath("data")
    for part in parts:  # one level at a time (multi-arg joinpath needs Python 3.11+)
        node = node.joinpath(part)
    return node.read_text(encoding="utf-8")


@lru_cache(maxsize=None)
def config() -> Dict[str, Any]:
    return json.loads(_data_text("config.json"))


@lru_cache(maxsize=None)
def dataset_meta() -> Dict[str, Any]:
    return json.loads(_data_text("dataset_meta.json"))


_NOTICE = {"shown": False, "enabled": True}


def set_starter_notice(enabled: bool) -> None:
    """Turn the one-line starter-dataset notice on or off (also: env ``HSN_SAC_QUIET=1``)."""
    _NOTICE["enabled"] = enabled


def is_starter_dataset() -> bool:
    """``True`` while the bundled dataset is the starter set (see ``dataset_meta.json``)."""
    return bool(dataset_meta().get("starter", False))


def starter_notice() -> None:
    """Print a one-line notice to stderr (once per process) if the starter dataset is in use."""
    if _NOTICE["shown"] or not _NOTICE["enabled"] or os.environ.get("HSN_SAC_QUIET") == "1":
        return
    if is_starter_dataset():
        _NOTICE["shown"] = True
        meta = dataset_meta()
        print(f"hsn-sac-india: using the STARTER dataset ({meta.get('code_count', len(codes()))} codes); "
              "load the full HSN/SAC master with scripts/update_dataset.py (see README). "
              "Set HSN_SAC_QUIET=1 to hide this.", file=sys.stderr)


def parse_dataset(text: str) -> Dict[str, Code]:
    """Parse the ``code,type,description,keywords`` CSV text."""
    out: Dict[str, Code] = {}
    for row in csv.DictReader(io.StringIO(text)):
        code = (row.get("code") or "").strip()
        if not code:
            continue
        out[code] = Code(code, (row.get("type") or "HSN").strip().upper(), (row.get("description") or "").strip(),
                         tuple((row.get("keywords") or "").lower().split()))
    return out


@lru_cache(maxsize=None)
def codes() -> Dict[str, Code]:
    """All bundled codes keyed by code string."""
    return parse_dataset(_data_text("hsn_sac.csv"))


def clean_code(code: Any) -> str:
    """``"8471.30.10"`` / ``8471.0`` / ``" 8471 "`` -> ``"8471"`` / ``"84713010"``."""
    if isinstance(code, float) and code.is_integer():
        code = int(code)
    return re.sub(r"[\s.\-]", "", str(code or ""))


def lookup(code: Any) -> Optional[Code]:
    """Exact entry for ``code``, or the closest parent (8 -> 6 -> 4 -> 2 digits)."""
    starter_notice()
    c = clean_code(code)
    data = codes()
    for length in range(len(c), 1, -1):
        if c[:length] in data:
            return data[c[:length]]
    return None


def search_code(prefix: Any, limit: Optional[int] = None) -> List[Code]:
    """All codes starting with ``prefix``, shortest (most general) first."""
    starter_notice()
    p = clean_code(prefix)
    found = sorted((c for k, c in codes().items() if k.startswith(p)), key=lambda c: (len(c.code), c.code))
    return found[:limit] if limit else found


_WORD = re.compile(r"[a-z0-9]+")


def search(query: str, limit: Optional[int] = None, kind: Optional[str] = None) -> List[SearchResult]:
    """Fuzzy keyword search over descriptions and keywords (typos allowed).

    If ``query`` looks like a code (digits), this falls back to prefix search.

    Args:
        kind: ``"HSN"`` or ``"SAC"`` to restrict results.
    """
    starter_notice()
    cfg = config()["search"]
    limit = limit or cfg["default_limit"]
    q = query.strip().lower()
    if clean_code(q).isdigit():
        return [SearchResult(c, 1.0) for c in search_code(q, limit) if not kind or c.type == kind.upper()]
    terms = _WORD.findall(q)
    if not terms:
        return []
    results = []
    for c in codes().values():
        if kind and c.type != kind.upper():
            continue
        words = set(_WORD.findall(c.description.lower())) | set(c.keywords)
        score = 0.0
        for t in terms:
            if t in words:
                score += 1.0
            elif any(w.startswith(t) or t.startswith(w) for w in words if len(w) > 2 and len(t) > 2):
                score += 0.8
            else:
                close = get_close_matches(t, list(words), n=1, cutoff=cfg["fuzzy_cutoff"])
                if close:
                    score += 0.7 * SequenceMatcher(None, t, close[0]).ratio()
        if score:
            # prefer specific codes and phrase matches
            score = score / len(terms) + 0.01 * len(c.code)
            if q in c.description.lower() or q in " ".join(c.keywords):
                score += 0.5
            results.append(SearchResult(c, round(score, 4)))
    results.sort(key=lambda r: (-r.score, r.code.code))
    return results[:limit]


# ------------------------------------------------------------- digit rules
def required_digits(aato_crore: float, b2c: bool = False) -> int:
    """Minimum HSN digits on an invoice for a given aggregate annual turnover (crore).

    Returns 0 when HSN is optional (B2C invoices of small taxpayers).
    """
    for rule in config()["hsn_digit_rules"]:
        upper = rule["aato_to_crore"]
        if aato_crore >= rule["aato_from_crore"] and (upper is None or aato_crore <= upper):
            return 0 if (b2c and rule["b2c_optional"]) else rule["min_digits"]
    return config()["hsn_digit_rules"][-1]["min_digits"]


def validate_hsn(code: Any, aato_crore: float = 0, b2c: bool = False) -> List[str]:
    """Problems with using ``code`` on an invoice (empty list = OK)."""
    c = clean_code(code)
    cfg = config()
    problems = []
    if not c:
        return [] if required_digits(aato_crore, b2c) == 0 else ["HSN/SAC is required"]
    if not c.isdigit():
        return [f"'{code}' must contain digits only"]
    if len(c) not in cfg["allowed_lengths"]:
        problems.append(f"'{c}' has {len(c)} digits; allowed lengths are {cfg['allowed_lengths']}")
    need = required_digits(aato_crore, b2c)
    if len(c) < need:
        problems.append(f"'{c}' has {len(c)} digits; at least {need} required for AATO {aato_crore} crore")
    if lookup(c) is None:
        problems.append(f"'{c}' (chapter {c[:2]}) is not in the bundled dataset")
    return problems


# --------------------------------------------------------------------- rates
@lru_cache(maxsize=None)
def rate_index() -> Dict[str, Any]:
    return json.loads(_data_text("rates", "index.json"))


@lru_cache(maxsize=None)
def rate_file(name: str) -> Dict[str, Any]:
    return json.loads(_data_text("rates", name))


def rate_version_for(on: Optional[date] = None) -> Dict[str, Any]:
    """The rate snapshot effective on ``on`` (default today)."""
    on = on or date.today()
    chosen = None
    for v in sorted(rate_index()["versions"], key=lambda v: v["effective_from"]):
        if on >= datetime.strptime(v["effective_from"], "%Y-%m-%d").date():
            chosen = v
    if chosen is None:
        raise ValueError(f"No GST rate data before {rate_index()['versions'][0]['effective_from']}")
    return rate_file(chosen["file"])


def get_rate(code: Any, on: Optional[date] = None) -> Optional[RateInfo]:
    """GST rate for ``code`` on a date, by longest matching prefix; ``None`` if unknown.

    Always show :attr:`RateInfo.disclaimer` to users.
    """
    c = clean_code(code)
    data = rate_version_for(on)
    rates = data["rates"]
    for length in range(len(c), 1, -1):
        entry = rates.get(c[:length])
        if entry is not None:
            known = {"rate", "condition", "notes", "cess"}
            return RateInfo(
                code=c, matched_prefix=c[:length], rate=entry.get("rate"), version=data["_meta"]["version"],
                condition=entry.get("condition", ""), notes=entry.get("notes", ""), cess=entry.get("cess", ""),
                source=data["_meta"]["source"], disclaimer=rate_index()["disclaimer"],
                extra={k: v for k, v in entry.items() if k not in known},
            )
    return None

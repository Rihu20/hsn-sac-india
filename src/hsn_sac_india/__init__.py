"""hsn-sac-india: search Indian HSN/SAC codes, check HSN digit rules, look up GST rates."""

__version__ = "0.1.0"

from .core import (
    Code,
    RateInfo,
    SearchResult,
    clean_code,
    codes,
    dataset_meta,
    get_rate,
    is_starter_dataset,
    lookup,
    set_starter_notice,
    required_digits,
    search,
    search_code,
    validate_hsn,
)
from .tools import UpdateReport, check_dataset, update_dataset

__all__ = [
    "__version__",
    "Code",
    "RateInfo",
    "SearchResult",
    "UpdateReport",
    "check_dataset",
    "clean_code",
    "codes",
    "dataset_meta",
    "get_rate",
    "is_starter_dataset",
    "lookup",
    "set_starter_notice",
    "required_digits",
    "search",
    "search_code",
    "update_dataset",
    "validate_hsn",
]

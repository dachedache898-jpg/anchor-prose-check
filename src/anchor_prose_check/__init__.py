"""Deterministic bilingual (EN/RO) anchor-preserving prose verifier."""

from .checker import check_pair, detect_lang, extract_anchors, extract_proper_names

__all__ = [
    "check_pair",
    "detect_lang",
    "extract_anchors",
    "extract_proper_names",
]
__version__ = "0.1.0"

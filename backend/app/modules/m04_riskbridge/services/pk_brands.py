"""Pakistani brand-name to generic-name lookup backed by data/pk_brand_map.csv
- a demo list of ~40 common brands the team is confident about; it should
be verified/expanded against the DRAP (Drug Regulatory Authority of
Pakistan) register before any real clinical use. Supports exact lookup
and fuzzy search (case-insensitive prefix, then close-typo matching via
difflib) across both brand and generic names, so "panadol", "Panadol",
"panado", and "paracetamol" all find the same rows.

Belongs to: Module 4 RiskBridge.
"""

import csv
import difflib
from dataclasses import dataclass
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent.parent.parent.parent.parent / "data"
_CSV_PATH = DATA_DIR / "pk_brand_map.csv"


@dataclass(frozen=True)
class BrandEntry:
    brand_name: str
    generic_name: str
    strength: str | None
    form: str | None
    rxcui: str | None
    source: str | None


_entries: list[BrandEntry] | None = None


def _load() -> list[BrandEntry]:
    global _entries
    if _entries is not None:
        return _entries
    if not _CSV_PATH.exists():
        _entries = []
        return _entries

    rows: list[BrandEntry] = []
    with _CSV_PATH.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            brand = (row.get("brand_name") or "").strip()
            generic = (row.get("generic_name") or "").strip()
            if not brand or not generic:
                continue
            rows.append(
                BrandEntry(
                    brand_name=brand,
                    generic_name=generic,
                    strength=(row.get("strength") or "").strip() or None,
                    form=(row.get("form") or "").strip() or None,
                    rxcui=(row.get("rxcui") or "").strip() or None,
                    source=(row.get("source") or "").strip() or None,
                )
            )
    _entries = rows
    return _entries


def reload() -> None:
    """Test-only: forces the next call to re-read the CSV from disk."""
    global _entries
    _entries = None


def get(brand_name: str) -> BrandEntry | None:
    """Exact (case-insensitive) brand name lookup."""
    needle = brand_name.strip().lower()
    for entry in _load():
        if entry.brand_name.lower() == needle:
            return entry
    return None


def search(query: str, limit: int = 10) -> list[BrandEntry]:
    """Fuzzy search across brand and generic names: exact matches first,
    then prefix matches, then close-typo matches (difflib), each group
    sorted alphabetically - good enough for a ~40-row demo table; a real
    brand database would use a proper search index instead."""
    needle = query.strip().lower()
    if not needle:
        return []

    entries = _load()
    exact: list[BrandEntry] = []
    prefix: list[BrandEntry] = []
    fuzzy: list[BrandEntry] = []
    seen_brand_names: set[str] = set()

    def _add(bucket: list[BrandEntry], entry: BrandEntry) -> None:
        if entry.brand_name not in seen_brand_names:
            bucket.append(entry)
            seen_brand_names.add(entry.brand_name)

    for entry in entries:
        brand = entry.brand_name.lower()
        generic = entry.generic_name.lower()
        if brand == needle or generic == needle:
            _add(exact, entry)

    for entry in entries:
        brand = entry.brand_name.lower()
        generic = entry.generic_name.lower()
        if brand.startswith(needle) or generic.startswith(needle):
            _add(prefix, entry)

    if len(exact) + len(prefix) < limit:
        names = [e.brand_name for e in entries] + [e.generic_name for e in entries]
        close = difflib.get_close_matches(needle, [n.lower() for n in names], n=limit, cutoff=0.72)
        for entry in entries:
            if entry.brand_name.lower() in close or entry.generic_name.lower() in close:
                _add(fuzzy, entry)

    return (exact + prefix + fuzzy)[:limit]

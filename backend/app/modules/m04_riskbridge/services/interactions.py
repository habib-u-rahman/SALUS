"""Drug-drug interaction checking behind one interface, so Module 4 can
swap in a real DDInter-backed provider later without the caller (Module
7's recheck_patient_medicines) changing at all.

Why not RxNav: the Figma mock cites "RxNav" as the interaction source,
but NLM switched off RxNav's drug interaction API on 2 January 2024 - it
cannot be used. LocalInteractionProvider below reads our own small,
hand-curated data/interactions_demo.csv instead; the Figma source label
should read "SALUS (DDInter)" once Module 4 wires in services/ddinter.py
behind this same InteractionProvider protocol.

Belongs to: Module 4 RiskBridge.
"""

import csv
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

DATA_DIR = Path(__file__).resolve().parent.parent.parent.parent.parent.parent / "data"
_CSV_PATH = DATA_DIR / "interactions_demo.csv"


@dataclass(frozen=True)
class InteractionResult:
    generic_a: str
    generic_b: str
    severity: str  # minor | moderate | major
    title: str
    what_it_means: str
    what_you_can_do: list[str]
    get_help_if: str | None
    sources: list[dict]  # [{"label": ..., "url": ...}]


class InteractionProvider(Protocol):
    def check_pair(self, generic_a: str, generic_b: str) -> InteractionResult | None:
        """Returns the interaction between two generic ingredient names
        (order doesn't matter), or None if the pair isn't known to
        interact."""
        ...


def _title_for(brand_a: str, brand_b: str) -> str:
    return f"{brand_a} and {brand_b} may not be safe together"


class LocalInteractionProvider:
    """Reads data/interactions_demo.csv once per process. Module 4 will
    add a DDInterProvider implementing the same InteractionProvider
    protocol (services/ddinter.py) - recheck_patient_medicines only ever
    calls .check_pair(), so swapping providers needs no caller changes."""

    def __init__(self, csv_path: Path = _CSV_PATH) -> None:
        self._csv_path = csv_path
        self._pairs: dict[frozenset, dict] | None = None

    def _load(self) -> dict[frozenset, dict]:
        if self._pairs is not None:
            return self._pairs
        pairs: dict[frozenset, dict] = {}
        if not self._csv_path.exists():
            self._pairs = pairs
            return pairs

        with self._csv_path.open(encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                a = (row.get("generic_a") or "").strip().lower()
                b = (row.get("generic_b") or "").strip().lower()
                if not a or not b:
                    continue
                get_help_if = (row.get("get_help_if") or "").strip()
                labels = [s for s in (row.get("source_labels") or "").split("|") if s]
                urls = [s for s in (row.get("source_urls") or "").split("|") if s]
                pairs[frozenset((a, b))] = {
                    "generic_a": a,
                    "generic_b": b,
                    "severity": (row.get("severity") or "minor").strip().lower(),
                    "what_it_means": (row.get("what_it_means") or "").strip(),
                    "what_you_can_do": [
                        s.strip() for s in (row.get("what_you_can_do") or "").split("|") if s.strip()
                    ],
                    "get_help_if": None if get_help_if in ("", "null") else get_help_if,
                    "sources": [
                        {"label": label, "url": url}
                        for label, url in zip(labels, urls, strict=False)
                    ],
                }
        self._pairs = pairs
        return pairs

    def reload(self) -> None:
        """Test-only: forces the next check_pair() to re-read the CSV."""
        self._pairs = None

    def check_pair(self, generic_a: str, generic_b: str) -> InteractionResult | None:
        row = self._load().get(frozenset((generic_a.strip().lower(), generic_b.strip().lower())))
        if row is None:
            return None
        return InteractionResult(
            generic_a=row["generic_a"],
            generic_b=row["generic_b"],
            severity=row["severity"],
            title=_title_for(generic_a, generic_b),  # overwritten with brand names by the caller
            what_it_means=row["what_it_means"],
            what_you_can_do=row["what_you_can_do"],
            get_help_if=row["get_help_if"],
            sources=row["sources"],
        )


default_provider = LocalInteractionProvider()

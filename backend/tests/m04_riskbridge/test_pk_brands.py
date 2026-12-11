"""Brand-name lookup/search: exact, prefix, and typo matches across
brand and generic names.

Belongs to: Module 4 RiskBridge.
"""

from app.modules.m04_riskbridge.services import pk_brands


def test_exact_lookup_is_case_insensitive():
    entry = pk_brands.get("panadol")
    assert entry is not None
    assert entry.generic_name == "paracetamol"


def test_unknown_brand_returns_none():
    assert pk_brands.get("totally-not-a-brand") is None


def test_search_exact_match_ranks_first():
    results = pk_brands.search("Panadol")
    assert results[0].brand_name == "Panadol"


def test_search_prefix_match():
    results = pk_brands.search("brufe")
    assert any(e.brand_name == "Brufen" for e in results)


def test_search_typo_match():
    results = pk_brands.search("panadoll")
    assert any(e.brand_name == "Panadol" for e in results)


def test_search_by_generic_name():
    results = pk_brands.search("ibuprofen")
    assert any(e.brand_name == "Brufen" for e in results)


def test_search_empty_query_returns_nothing():
    assert pk_brands.search("") == []


def test_search_respects_limit():
    results = pk_brands.search("a", limit=3)
    assert len(results) <= 3

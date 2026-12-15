"""Tests for persistent SQLite answer cache, TTL expiration, invalidation, and exclusions."""

from pathlib import Path

from services.cache_service import AnswerCache, is_cacheable, normalize_question
from services.routing_service import RouteDecision


def test_question_normalization():
    assert normalize_question("  How long does   cold brew last??  ") == "how long does cold brew last"


def test_cache_hit_and_expiration(tmp_path: Path):
    db_file = tmp_path / "cache_test.db"
    cache = AnswerCache(db_path=db_file, ttl_seconds=60, kb_version="1.0.0")

    cache.set(
        question="How long does cold brew last?",
        country="india",
        model_name="gemini-2.5-flash-lite",
        answer="Finish within 7 days after opening.",
        retrieved_ids=["kb-001"],
        route_reason="simple_single_intent_small_model",
        now_ts=1000.0,
    )

    hit = cache.get(
        question="  how long does cold brew last?? ",
        country="india",
        model_name="gemini-2.5-flash-lite",
        now_ts=1030.0,
    )
    assert hit is not None
    assert hit.answer == "Finish within 7 days after opening."
    assert cache.stats(now_ts=1030.0)["total_hits"] == 1

    # Country mismatch should miss
    assert cache.get("how long does cold brew last", country="uae", model_name="gemini-2.5-flash-lite", now_ts=1030.0) is None

    # Expired after TTL
    assert cache.get("how long does cold brew last", country="india", model_name="gemini-2.5-flash-lite", now_ts=1061.0) is None


def test_cache_invalidation(tmp_path: Path):
    db_file = tmp_path / "cache_inv.db"
    cache = AnswerCache(db_path=db_file, ttl_seconds=3600)
    cache.set("Q1", "india", "m1", "A1", ["kb-001"], "simple", now_ts=100.0)
    cache.set("Q1", "uae", "m1", "A2", ["kb-001"], "simple", now_ts=100.0)

    removed = cache.invalidate(country="india")
    assert removed == 1
    assert cache.get("Q1", "india", "m1", now_ts=110.0) is None
    assert cache.get("Q1", "uae", "m1", now_ts=110.0) is not None


def test_medical_and_customer_specific_queries_not_cacheable():
    medical = RouteDecision(False, "large", "medical", is_medical=True, is_angry=False, is_customer_specific=False, injection_detected=False)
    cust = RouteDecision(False, "large", "cust", is_medical=False, is_angry=False, is_customer_specific=True, injection_detected=False)
    simple = RouteDecision(False, "small", "simple", is_medical=False, is_angry=False, is_customer_specific=False, injection_detected=False)

    assert is_cacheable(medical) is False
    assert is_cacheable(cust) is False
    assert is_cacheable(simple) is True
    assert is_cacheable(simple, error="API failed") is False

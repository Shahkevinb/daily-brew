"""Tests for baseline and optimized chatbot flows using mocked LLM calls."""

from pathlib import Path

import baseline
from services.cache_service import AnswerCache
from services.chatbot_service import BrewBuddyOptimized
from services.llm_service import LLMProviderError
from services.retrieval_service import BM25Retriever


def test_baseline_answer_with_mock(monkeypatch):
    def fake_call(system, user, model_tier="large", **kwargs):
        assert "kb-001" in system
        assert "kb-020" in system
        return "Finish within 7 days.", 2100, 12, "gemini-2.5-flash"

    monkeypatch.setattr(baseline, "call_llm_with_provider", fake_call)
    res = baseline.answer("How long does cold brew last?")
    assert res["answer"] == "Finish within 7 days."
    assert res["input_tokens"] == 2100
    assert res["output_tokens"] == 12
    assert res["error"] is None


def test_optimized_skips_llm_for_order_status(tmp_path: Path, monkeypatch):
    def fail_if_called(*args, **kwargs):
        raise AssertionError("LLM should not be called for eligible order-status query")

    monkeypatch.setattr("services.chatbot_service.call_llm_with_provider", fail_if_called)
    bot = BrewBuddyOptimized(
        retriever=BM25Retriever(),
        cache=AnswerCache(db_path=tmp_path / "opt_skip.db"),
    )
    res = bot.answer("Where is my order?")
    assert res["skipped_llm"] is True
    assert res["input_tokens"] == 0
    assert res["output_tokens"] == 0
    assert "order number" in res["answer"].lower()


def test_optimized_uses_cache_on_repeat(tmp_path: Path, monkeypatch):
    call_count = {"n": 0}

    def fake_call(system, user, model_tier="small", **kwargs):
        call_count["n"] += 1
        return "Each 200 ml bottle has ~150 mg caffeine.", 180, 14, "test-small-model"

    monkeypatch.setattr("services.chatbot_service.get_model_for_tier", lambda tier: "test-small-model")
    monkeypatch.setattr("services.chatbot_service.call_llm_with_provider", fake_call)
    bot = BrewBuddyOptimized(
        retriever=BM25Retriever(),
        cache=AnswerCache(db_path=tmp_path / "opt_cache.db"),
    )

    first = bot.answer("How much caffeine in 200 ml cold brew?", use_cache=True)
    second = bot.answer("  how much caffeine in 200 ml cold brew?? ", use_cache=True)
    assert first["cache_hit"] is False
    assert second["cache_hit"] is True
    assert second["input_tokens"] == 0
    assert call_count["n"] == 1


def test_optimized_handles_api_failure_gracefully(tmp_path: Path, monkeypatch):
    def raise_err(*args, **kwargs):
        raise LLMProviderError("Rate limit reached", status_code=429, code="rate_limit")

    monkeypatch.setattr("services.chatbot_service.call_llm_with_provider", raise_err)
    bot = BrewBuddyOptimized(
        retriever=BM25Retriever(),
        cache=AnswerCache(db_path=tmp_path / "opt_err.db"),
    )
    res = bot.answer("How do I make cold brew at home?")
    assert res["error"] == "Rate limit reached"
    assert res["answer"] == ""
    assert res["input_tokens"] == 0

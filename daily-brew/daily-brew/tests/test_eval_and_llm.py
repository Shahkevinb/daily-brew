"""Additional unit and integration tests for LLM service, eval metrics, judge, offers API, and rate limits."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from unittest.mock import Mock

import requests

from eval.evaluate import compute_comparison, summarize_results, write_pending_summary
from eval.judge import judge_single, parse_expected_lines
from services.cache_service import AnswerCache
from services.chatbot_service import BrewBuddyOptimized
from services.llm_service import (
    LLMProviderError,
    calculate_cost_inr,
    calculate_cost_usd,
    call_llm_with_provider,
    get_model_for_tier,
    is_api_configured,
)
from services.order_service import get_delayed_orders, get_order_metrics, list_orders_paginated
from services.retrieval_service import BM25Retriever


def test_cost_calculation_formula_and_model_resolution(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    monkeypatch.delenv("GEMINI_SMALL_MODEL", raising=False)
    monkeypatch.delenv("GEMINI_LARGE_MODEL", raising=False)
    assert get_model_for_tier("small") == "gemini-3.5-flash-lite"
    assert get_model_for_tier("large") == "gemini-3.5-flash"

    usd = calculate_cost_usd("gemini-3.5-flash", 1_000_000, 1_000_000)
    assert round(usd, 4) == 10.50
    inr = calculate_cost_inr("gemini-3.5-flash", 1_000_000, 1_000_000)
    assert round(inr, 2) == round(10.50 * 92.5, 2)

    monkeypatch.setenv("LLM_PROVIDER", "groq")
    monkeypatch.delenv("GROQ_SMALL_MODEL", raising=False)
    monkeypatch.delenv("GROQ_LARGE_MODEL", raising=False)
    assert get_model_for_tier("small") == "llama-3.1-8b-instant"
    assert get_model_for_tier("large") == "llama-3.3-70b-versatile"


def test_is_api_configured_rejects_placeholders(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    monkeypatch.setenv("GEMINI_API_KEY", "your_gemini_api_key_here")
    assert is_api_configured() is False
    monkeypatch.setenv("GEMINI_API_KEY", "real-looking-test-key")
    assert is_api_configured() is True


def test_llm_provider_http_success_and_error_handling(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    monkeypatch.setenv("GEMINI_API_KEY", "dummy-key")

    ok_resp = Mock(status_code=200)
    ok_resp.json.return_value = {
        "candidates": [{"content": {"parts": [{"text": "Store at 2-6C."}]}}],
        "usageMetadata": {"promptTokenCount": 120, "candidatesTokenCount": 10, "totalTokenCount": 130},
    }
    monkeypatch.setattr(requests, "post", lambda *a, **kw: ok_resp)
    text, tin, tout, model = call_llm_with_provider("sys", "user", model_tier="small")
    assert text == "Store at 2-6C."
    assert (tin, tout) == (120, 10)
    assert model == "gemini-3.5-flash-lite"

    rate_resp = Mock(status_code=429)
    monkeypatch.setattr(requests, "post", lambda *a, **kw: rate_resp)
    try:
        call_llm_with_provider("sys", "user", model_tier="small")
        assert False, "Expected LLMProviderError on 429"
    except LLMProviderError as exc:
        assert exc.code == "rate_limit"

    def raise_timeout(*a, **kw):
        raise requests.Timeout("timed out")

    monkeypatch.setattr(requests, "post", raise_timeout)
    try:
        call_llm_with_provider("sys", "user", model_tier="small")
        assert False, "Expected LLMProviderError on timeout"
    except LLMProviderError as exc:
        assert exc.code == "timeout"


def test_evaluate_summary_and_judge_mocked(monkeypatch):
    base_rows = [
        {"question": "Q1", "answer": "A1", "input_tokens": 2000, "output_tokens": 50, "latency_s": 1.2, "model": "gemini-2.5-flash", "error": None},
        {"question": "Q2", "answer": "", "input_tokens": 0, "output_tokens": 0, "latency_s": 0.5, "model": "gemini-2.5-flash", "error": "timeout"},
    ]
    opt_rows = [
        {"question": "Q1", "answer": "A1", "input_tokens": 300, "output_tokens": 40, "latency_s": 0.5, "model": "gemini-2.5-flash-lite", "skipped_llm": False, "cache_hit": False, "error": None},
        {"question": "Q2", "answer": "Share order ID.", "input_tokens": 0, "output_tokens": 0, "latency_s": 0.01, "model": "rule-based", "skipped_llm": True, "cache_hit": False, "error": None},
    ]
    b_sum = summarize_results(base_rows, "Baseline")
    o_sum = summarize_results(opt_rows, "Optimized")
    comp = compute_comparison(b_sum, o_sum)
    assert b_sum["failed_calls"] == 1
    assert o_sum["api_calls_avoided"] == 1
    assert comp["token_reduction_pct"] > 80.0
    assert comp["cost_reduction_pct"] > 90.0

    expected_lines = parse_expected_lines()
    assert len(expected_lines) == 15

    monkeypatch.setattr(
        "eval.judge.call_llm_with_provider",
        lambda **kw: (json.dumps({"verdict": "good", "score": 5, "explanation": "Accurate"}), 90, 20, "gemini-2.5-flash-lite"),
    )
    verdict, tin, tout, m = judge_single("Q1", expected_lines[0], "A1")
    assert verdict["verdict"] == "good"
    assert (tin, tout) == (90, 20)


def test_chatbot_does_not_leak_order_db_on_specific_order_id(tmp_path, monkeypatch):
    def fake_call(system, user, model_tier="small", **kw):
        assert "Asha R" not in system
        assert "9876500011" not in system
        return "Please share your order number with support@dailybrew.example.", 150, 12, "gemini-2.5-flash-lite"

    monkeypatch.setattr("services.chatbot_service.call_llm_with_provider", fake_call)
    bot = BrewBuddyOptimized(retriever=BM25Retriever(), cache=AnswerCache(db_path=tmp_path / "sec.db"))
    res = bot.answer("Check order DB10231 for Asha R")
    assert res["error"] is None
    assert "Asha R" not in res["answer"]


def test_order_metrics_and_pagination_match_sqlite(temp_db):
    as_of = datetime(2026, 12, 12, 12, 0, 0)
    metrics = get_order_metrics(db_path=temp_db, as_of=as_of)
    conn = sqlite3.connect(str(temp_db))
    db_total = conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
    db_open = conn.execute("SELECT COUNT(*) FROM tickets WHERE status = 'open'").fetchone()[0]
    conn.close()

    assert metrics["total_orders"] == db_total == 1000
    assert metrics["open_tickets"] == db_open
    delayed = get_delayed_orders(db_path=temp_db, as_of=as_of, limit=200)
    assert len(delayed) == metrics["delayed_shipments"]

    page1 = list_orders_paginated(page=1, per_page=10, status_filter="shipped", db_path=temp_db, as_of=as_of)
    assert len(page1["orders"]) == 10
    assert all(o["status"] == "shipped" for o in page1["orders"])


def test_offers_api_and_chat_rate_limit(client, monkeypatch):
    offer_resp = client.get("/api/offers/active?country=india&product=classic-cold-brew")
    assert offer_resp.status_code == 200
    assert offer_resp.get_json()["active"] is True

    monkeypatch.setenv("CHAT_RATE_LIMIT_PER_MIN", "2")
    client.application.config["ENFORCE_RATE_LIMIT_IN_TESTS"] = True
    from routes.chatbot_routes import _RATE_BUCKETS
    _RATE_BUCKETS.clear()

    r1 = client.post("/api/chat", json={"question": "Where is my order?"})
    r2 = client.post("/api/chat", json={"question": "Where is my order?"})
    r3 = client.post("/api/chat", json={"question": "Where is my order?"})
    assert r1.status_code == 200
    assert r2.status_code == 200
    assert r3.status_code == 429
    client.application.config["ENFORCE_RATE_LIMIT_IN_TESTS"] = False
    _RATE_BUCKETS.clear()

"""Routes for the Brew Buddy AI customer assistant UI and REST API."""

from __future__ import annotations

import os
import time
from collections import defaultdict, deque

from flask import Blueprint, current_app, g, jsonify, render_template, request

from services.chatbot_service import BrewBuddyOptimized
from services.llm_service import is_api_configured

chatbot_bp = Blueprint("chatbot", __name__)
_RATE_BUCKETS: dict[str, deque[float]] = defaultdict(deque)


def _is_rate_limited(client_ip: str) -> bool:
    """Sliding-window 60-second rate limiter preventing unrestricted LLM API spend."""
    if current_app.config.get("TESTING") and not current_app.config.get("ENFORCE_RATE_LIMIT_IN_TESTS"):
        return False
    limit = int(os.getenv("CHAT_RATE_LIMIT_PER_MIN", "30"))
    if limit <= 0:
        return False
    now = time.monotonic()
    bucket = _RATE_BUCKETS[client_ip or "unknown"]
    while bucket and (now - bucket[0]) > 60.0:
        bucket.popleft()
    if len(bucket) >= limit:
        return True
    bucket.append(now)
    return False


def _get_bot() -> BrewBuddyOptimized:
    bot = current_app.extensions.get("brew_buddy_bot")
    if bot is None:
        bot = BrewBuddyOptimized()
        current_app.extensions["brew_buddy_bot"] = bot
    return bot


@chatbot_bp.route("/chat")
def chat_page():
    return render_template("chatbot.html", api_configured=is_api_configured())


@chatbot_bp.route("/api/chat", methods=["POST"])
def api_chat():
    if _is_rate_limited(request.remote_addr or "local"):
        return jsonify({"ok": False, "error": "Too many requests. Please wait a minute and try again."}), 429

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"ok": False, "error": "Invalid JSON request body."}), 400

    question = str(payload.get("question") or "").strip()
    if not question:
        return jsonify({"ok": False, "error": "Please enter a question before sending."}), 400
    if len(question) > 1000:
        return jsonify({"ok": False, "error": "Message exceeds the 1,000-character limit."}), 400

    country = str(payload.get("country") or g.country or "india").lower()
    if country not in {"india", "uae"}:
        country = "india"
    language = str(payload.get("language") or g.lang or "en").lower()
    if language not in {"en", "hinglish", "ar"}:
        language = "en"
    use_cache = bool(payload.get("use_cache", True))

    result = _get_bot().answer(
        question=question,
        use_cache=use_cache,
        country=country,
        language=language,
    )

    if result.get("error"):
        return jsonify(
            {
                "ok": False,
                "error": result["error"],
                "meta": {
                    "model": result.get("model"),
                    "model_tier": result.get("model_tier"),
                    "route_reason": result.get("route_reason"),
                    "retrieved_ids": result.get("retrieved_ids", []),
                    "latency_s": result.get("latency_s"),
                },
            }
        ), 503

    return jsonify(
        {
            "ok": True,
            "answer": result["answer"],
            "meta": {
                "model": result["model"],
                "model_tier": result["model_tier"],
                "route_reason": result["route_reason"],
                "retrieved_ids": result["retrieved_ids"],
                "skipped_llm": result["skipped_llm"],
                "cache_hit": result["cache_hit"],
                "input_tokens": result["input_tokens"],
                "output_tokens": result["output_tokens"],
                "latency_s": result["latency_s"],
                "cost_inr": result["cost_inr"],
                "country": result["country"],
            },
        }
    )

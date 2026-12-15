"""LLM provider integration, pricing calculation, and error handling."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import requests
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

PRICING_PATH = BASE_DIR / "config" / "model_pricing.json"


class LLMProviderError(RuntimeError):
    """Raised when an LLM API call fails due to config, auth, quota, or network issues."""

    def __init__(self, message: str, status_code: int | None = None, code: str = "llm_error") -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code


def load_pricing_config() -> dict[str, Any]:
    """Load model pricing configuration from config/model_pricing.json."""
    with PRICING_PATH.open("r", encoding="utf-8") as f:
        return json.load(f)


def get_provider_name() -> str:
    """Return configured LLM provider ('gemini' or 'groq')."""
    provider = os.getenv("LLM_PROVIDER", "gemini").strip().lower()
    if provider not in {"gemini", "groq"}:
        return "gemini"
    return provider


def get_model_for_tier(tier: str = "large", provider: str | None = None) -> str:
    """Resolve the model name for 'small' or 'large' tier from environment variables."""
    prov = (provider or get_provider_name()).lower()
    tier_norm = "small" if tier == "small" else "large"
    if prov == "groq":
        if tier_norm == "small":
            return os.getenv("GROQ_SMALL_MODEL", "llama-3.1-8b-instant").strip()
        return os.getenv("GROQ_LARGE_MODEL", "llama-3.3-70b-versatile").strip()
    if tier_norm == "small":
        return os.getenv("GEMINI_SMALL_MODEL", "gemini-3.5-flash-lite").strip()
    return os.getenv("GEMINI_LARGE_MODEL", "gemini-3.5-flash").strip()


def is_api_configured(provider: str | None = None) -> bool:
    """Check whether a non-placeholder API key exists for the selected provider."""
    prov = (provider or get_provider_name()).lower()
    key = os.getenv("GROQ_API_KEY", "") if prov == "groq" else os.getenv("GEMINI_API_KEY", "")
    cleaned = key.strip()
    return bool(cleaned) and "your_" not in cleaned.lower() and "_here" not in cleaned.lower()


def calculate_cost_usd(model: str, input_tokens: int, output_tokens: int) -> float:
    """Calculate USD cost using actual model pricing per 1M tokens."""
    pricing = load_pricing_config()
    models = pricing.get("models", {})
    model_info = models.get(model)
    if not model_info:
        # Fallback by tier/provider substring if custom model alias is used
        if "lite" in model or "8b" in model:
            model_info = {"input_per_1m_usd": 0.10, "output_per_1m_usd": 0.40}
        else:
            model_info = {"input_per_1m_usd": 0.30, "output_per_1m_usd": 2.50}
    in_cost = (max(0, input_tokens) * float(model_info["input_per_1m_usd"])) / 1_000_000.0
    out_cost = (max(0, output_tokens) * float(model_info["output_per_1m_usd"])) / 1_000_000.0
    return in_cost + out_cost


def calculate_cost_inr(model: str, input_tokens: int, output_tokens: int) -> float:
    """Convert USD cost to INR using configured exchange rate."""
    pricing = load_pricing_config()
    rate = float(os.getenv("USD_TO_INR", pricing.get("usd_to_inr", 92.5)))
    return calculate_cost_usd(model, input_tokens, output_tokens) * rate


def _call_gemini(
    system: str,
    user: str,
    model: str,
    timeout_s: int,
    temperature: float,
    max_output_tokens: int,
) -> tuple[str, int, int]:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not is_api_configured("gemini"):
        raise LLMProviderError(
            "GEMINI_API_KEY is not configured. Copy .env.example to .env and add your key.",
            code="missing_api_key",
        )

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    payload = {
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user", "parts": [{"text": user}]}],
        "generationConfig": {
            "temperature": temperature,
            "maxOutputTokens": max_output_tokens,
        },
    }
    try:
        resp = requests.post(
            url,
            headers={"x-goog-api-key": api_key, "Content-Type": "application/json"},
            json=payload,
            timeout=timeout_s,
        )
    except requests.Timeout as exc:
        raise LLMProviderError("Gemini API request timed out.", code="timeout") from exc
    except requests.RequestException as exc:
        raise LLMProviderError("Network error while contacting Gemini API.", code="network_error") from exc

    if resp.status_code == 429:
        raise LLMProviderError("Gemini API rate limit reached. Please try again shortly.", status_code=429, code="rate_limit")
    if resp.status_code in {401, 403}:
        raise LLMProviderError("Gemini API authentication failed. Verify GEMINI_API_KEY in .env.", status_code=resp.status_code, code="auth_error")
    if resp.status_code >= 400:
        raise LLMProviderError(f"Gemini API returned HTTP {resp.status_code}.", status_code=resp.status_code, code="provider_error")

    data = resp.json()
    candidates = data.get("candidates") or []
    if not candidates:
        raise LLMProviderError("Gemini API returned no response candidates.", code="empty_response")

    parts = candidates[0].get("content", {}).get("parts", [])
    answer_text = "".join(part.get("text", "") for part in parts).strip()
    if not answer_text:
        raise LLMProviderError("Gemini API returned empty text.", code="empty_response")

    usage = data.get("usageMetadata", {})
    input_tokens = int(usage.get("promptTokenCount", 0))
    total_tokens = int(usage.get("totalTokenCount", 0))
    candidates_tokens = int(usage.get("candidatesTokenCount", 0))
    thoughts_tokens = int(usage.get("thoughtsTokenCount", 0))
    output_tokens = max(candidates_tokens + thoughts_tokens, max(0, total_tokens - input_tokens))
    return answer_text, input_tokens, output_tokens


def _call_groq(
    system: str,
    user: str,
    model: str,
    timeout_s: int,
    temperature: float,
    max_output_tokens: int,
) -> tuple[str, int, int]:
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not is_api_configured("groq"):
        raise LLMProviderError(
            "GROQ_API_KEY is not configured. Copy .env.example to .env and add your key.",
            code="missing_api_key",
        )

    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "temperature": temperature,
        "max_tokens": max_output_tokens,
    }
    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=timeout_s)
    except requests.Timeout as exc:
        raise LLMProviderError("Groq API request timed out.", code="timeout") from exc
    except requests.RequestException as exc:
        raise LLMProviderError("Network error while contacting Groq API.", code="network_error") from exc

    if resp.status_code == 429:
        raise LLMProviderError("Groq API rate limit reached. Please try again shortly.", status_code=429, code="rate_limit")
    if resp.status_code in {401, 403}:
        raise LLMProviderError("Groq API authentication failed. Verify GROQ_API_KEY in .env.", status_code=resp.status_code, code="auth_error")
    if resp.status_code >= 400:
        raise LLMProviderError(f"Groq API returned HTTP {resp.status_code}.", status_code=resp.status_code, code="provider_error")

    data = resp.json()
    choices = data.get("choices") or []
    if not choices:
        raise LLMProviderError("Groq API returned no choices.", code="empty_response")

    answer_text = (choices[0].get("message", {}).get("content") or "").strip()
    if not answer_text:
        raise LLMProviderError("Groq API returned empty text.", code="empty_response")

    usage = data.get("usage", {})
    input_tokens = int(usage.get("prompt_tokens", 0))
    output_tokens = int(usage.get("completion_tokens", 0))
    return answer_text, input_tokens, output_tokens


def call_llm_with_provider(
    system: str,
    user: str,
    model_tier: str = "large",
    model_override: str | None = None,
    temperature: float = 0.2,
    max_output_tokens: int = 1024,
) -> tuple[str, int, int, str]:
    """Call the configured LLM provider and return (answer_text, input_tokens, output_tokens, model_used)."""
    provider = get_provider_name()
    model = model_override or get_model_for_tier(model_tier, provider)
    timeout_s = int(os.getenv("LLM_TIMEOUT_SECONDS", "30"))

    if provider == "groq":
        text, tok_in, tok_out = _call_groq(system, user, model, timeout_s, temperature, max_output_tokens)
    else:
        text, tok_in, tok_out = _call_gemini(system, user, model, timeout_s, temperature, max_output_tokens)

    return text, tok_in, tok_out, model

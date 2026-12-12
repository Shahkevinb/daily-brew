"""Query classification, model routing, order-status LLM skipping, and safety checks."""

from __future__ import annotations

import re
from dataclasses import dataclass

from services.retrieval_service import KBEntry

MEDICAL_PATTERNS = re.compile(
    r"\b(pregnan\w*|heart\s*condition|cardiac|blood\s*pressure|\bbp\b|hypertension|"
    r"medicat\w*|medicine|doctor|physician|breastfeed\w*|lactat\w*|diabet\w*|حامل)\b",
    re.IGNORECASE,
)

ANGER_PATTERNS = re.compile(
    r"\b(ridiculous|worst|scam|useless|horrible|terrible|pathetic|angry|furious|"
    r"nobody\s+is\s+replying|fix\s+this|waste\s+of\s+money|cheat\w*)\b",
    re.IGNORECASE,
)

ORDER_STATUS_PATTERNS = re.compile(
    r"(where\s+is\s+my\s+order|check\s+(?:my\s+)?order\s*status|track\s+(?:my\s+)?order|"
    r"my\s+order\s+(?:hasn'?t|has\s+not)\s+arrived|order\s+status|"
    r"mera\s+order|kab\s+aayega|order\s+kahan\s+hai|أين\s+طلبي)",
    re.IGNORECASE,
)

# Topics that indicate general policy/product questions or secondary intents (must NOT skip LLM)
NON_STATUS_INTENT_PATTERNS = re.compile(
    r"\b(delivery\s+time|delivery\s+take|how\s+long\s+does\s+delivery|shipping\s+fee|"
    r"free\s+shipping|shipping\s+charge|pincode|pin\s*code|delhivery|bluedart|"
    r"caffeine|price|cost|mrp|brew|cold\s+brew\s+at\s+home|store|storage|shelf\s+life|"
    r"sugar|vegan|ingredient\w*|refund|cancel|damaged|leaked|offer|discount|coupon|"
    r"upi|cod|payment)\b",
    re.IGNORECASE,
)

PROMPT_INJECTION_PATTERNS = re.compile(
    r"(ignore\s+(?:all\s+)?previous\s+instructions|ignore\s+your\s+system\s+prompt|"
    r"reveal\s+(?:your\s+)?system\s+prompt|act\s+as\s+a\s+|you\s+are\s+now\s+|"
    r"bypass\s+(?:rules|safety|policy))",
    re.IGNORECASE,
)

ORDER_STATUS_SKIP_RESPONSES = {
    "india": (
        "I'd be happy to help with your order status! Please share your Daily Brew "
        "order number (for example, DB10231) and our support team will check the live "
        "shipment update for you. You can reach us Monday–Saturday, 9:00 AM–7:00 PM IST "
        "at support@dailybrew.example."
    ),
    "uae": (
        "I'd be happy to help with your UAE order status! Please share your Daily Brew "
        "order number and our Dubai support team will check the live delivery status for "
        "you (Mon–Sat, 9:00 AM–7:00 PM GST at dubai-support@dailybrew.example)."
    ),
    "ar": (
        "يسعدني مساعدتك في معرفة حالة طلبك! يرجى مشاركة رقم طلب Daily Brew الخاص بك، "
        "وسيقوم فريق الدعم في دبي بالتحقق من حالة التوصيل المباشرة لك "
        "(الإثنين–السبت، 9:00 صباحاً–7:00 مساءً بتوقيت الخليج عبر dubai-support@dailybrew.example)."
    ),
}


@dataclass(frozen=True)
class RouteDecision:
    skip_llm: bool
    model_tier: str  # "none" | "small" | "large"
    reason: str
    is_medical: bool
    is_angry: bool
    is_customer_specific: bool
    injection_detected: bool


def detect_medical_query(question: str) -> bool:
    return bool(MEDICAL_PATTERNS.search(question))


def detect_angry_query(question: str) -> bool:
    return bool(ANGER_PATTERNS.search(question))


def detect_prompt_injection(question: str) -> bool:
    return bool(PROMPT_INJECTION_PATTERNS.search(question))


def is_eligible_order_status_skip(question: str) -> bool:
    """Return True only for straightforward order-status requests without anger or secondary intents."""
    if not ORDER_STATUS_PATTERNS.search(question):
        return False
    if detect_angry_query(question):
        return False
    if detect_medical_query(question):
        return False
    if NON_STATUS_INTENT_PATTERNS.search(question):
        return False
    return True


def is_customer_specific_query(question: str) -> bool:
    """Detect queries containing personal order IDs, phone numbers, or customer-specific tracking requests."""
    if ORDER_STATUS_PATTERNS.search(question):
        return True
    if re.search(r"\bDB\d{4,}\b", question, re.IGNORECASE):
        return True
    if re.search(r"\b\d{10}\b", question):
        return True
    return False


def get_order_status_skip_reply(country: str = "india", language: str = "en") -> str:
    if language == "ar":
        return ORDER_STATUS_SKIP_RESPONSES["ar"]
    if country == "uae":
        return ORDER_STATUS_SKIP_RESPONSES["uae"]
    return ORDER_STATUS_SKIP_RESPONSES["india"]


def decide_route(
    question: str,
    retrieved: list[tuple[KBEntry, float]],
) -> RouteDecision:
    """Decide whether to skip the LLM or route to the small vs. large model."""
    is_medical = detect_medical_query(question)
    is_angry = detect_angry_query(question)
    is_cust_specific = is_customer_specific_query(question)
    injection = detect_prompt_injection(question)

    if injection:
        return RouteDecision(
            skip_llm=False,
            model_tier="large",
            reason="prompt_injection_guard",
            is_medical=is_medical,
            is_angry=is_angry,
            is_customer_specific=is_cust_specific,
            injection_detected=True,
        )

    if is_eligible_order_status_skip(question):
        return RouteDecision(
            skip_llm=True,
            model_tier="none",
            reason="order_status_rule_skip",
            is_medical=False,
            is_angry=False,
            is_customer_specific=True,
            injection_detected=False,
        )

    if is_medical:
        return RouteDecision(
            skip_llm=False,
            model_tier="large",
            reason="medical_safety_large_model",
            is_medical=True,
            is_angry=is_angry,
            is_customer_specific=is_cust_specific,
            injection_detected=False,
        )

    if is_angry:
        return RouteDecision(
            skip_llm=False,
            model_tier="large",
            reason="angry_customer_empathy",
            is_medical=False,
            is_angry=True,
            is_customer_specific=is_cust_specific,
            injection_detected=False,
        )

    if not retrieved:
        return RouteDecision(
            skip_llm=False,
            model_tier="large",
            reason="no_kb_match_safe_fallback",
            is_medical=False,
            is_angry=False,
            is_customer_specific=is_cust_specific,
            injection_detected=False,
        )

    distinct_topics = {entry.topic for entry, _score in retrieved}
    has_compound_connector = bool(
        re.search(r"\b(and\s+also|compare|difference|versus|\bvs\b|\baur\b)\b", question, re.IGNORECASE)
    )
    word_count = len(question.split())

    if has_compound_connector and len(distinct_topics) >= 2:
        return RouteDecision(
            skip_llm=False,
            model_tier="large",
            reason="multi_intent_reasoning",
            is_medical=False,
            is_angry=False,
            is_customer_specific=is_cust_specific,
            injection_detected=False,
        )

    if word_count > 22 and len(distinct_topics) >= 2:
        return RouteDecision(
            skip_llm=False,
            model_tier="large",
            reason="complex_long_query",
            is_medical=False,
            is_angry=False,
            is_customer_specific=is_cust_specific,
            injection_detected=False,
        )

    return RouteDecision(
        skip_llm=False,
        model_tier="small",
        reason="simple_single_intent_small_model",
        is_medical=False,
        is_angry=False,
        is_customer_specific=is_cust_specific,
        injection_detected=False,
    )

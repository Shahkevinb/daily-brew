"""Date-aware and country-aware dynamic offer banner service."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_OFFERS_PATH = BASE_DIR / "config" / "offers.json"


def _parse_iso_datetime(value: str, fallback_tz: str = "Asia/Kolkata") -> datetime:
    """Parse ISO-8601 date/datetime string into a timezone-aware datetime."""
    dt = datetime.fromisoformat(value)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=ZoneInfo(fallback_tz))
    return dt


def load_offers_config(path: Path | None = None) -> dict[str, Any]:
    target = path or DEFAULT_OFFERS_PATH
    with target.open("r", encoding="utf-8") as f:
        return json.load(f)


def is_offer_active(
    offer: dict[str, Any],
    now: datetime | None = None,
    country: str = "india",
    product_slug: str | None = None,
    fallback_tz: str = "Asia/Kolkata",
) -> bool:
    """Evaluate enabled status, date window, country match, and optional product filter."""
    if not offer.get("enabled", False):
        return False

    countries = [c.lower() for c in offer.get("countries", [])]
    if countries and country.lower() not in countries:
        return False

    products = offer.get("products") or []
    if product_slug and products and product_slug not in products:
        return False

    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None:
        current = current.replace(tzinfo=ZoneInfo(fallback_tz))

    start_dt = _parse_iso_datetime(offer["start_date"], fallback_tz=fallback_tz)
    end_dt = _parse_iso_datetime(offer["end_date"], fallback_tz=fallback_tz)
    return start_dt <= current <= end_dt


def get_active_offer(
    country: str = "india",
    product_slug: str | None = None,
    now: datetime | None = None,
    offers_config: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    """Return the first currently active offer matching country and product, or None."""
    cfg = offers_config if offers_config is not None else load_offers_config()
    fallback_tz = cfg.get("timezone", "Asia/Kolkata")
    for offer in cfg.get("offers", []):
        if is_offer_active(
            offer,
            now=now,
            country=country,
            product_slug=product_slug,
            fallback_tz=fallback_tz,
        ):
            return offer
    return None

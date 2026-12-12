"""Tests for dynamic date-aware and country-aware offer banners."""

from datetime import datetime
from zoneinfo import ZoneInfo

from services.offer_service import get_active_offer, is_offer_active, load_offers_config

IST = ZoneInfo("Asia/Kolkata")


def test_active_offer_within_date_window():
    cfg = load_offers_config()
    now = datetime(2026, 12, 12, 12, 0, tzinfo=IST)
    offer = get_active_offer(country="india", product_slug="classic-cold-brew", now=now, offers_config=cfg)
    assert offer is not None
    assert offer["discount_code"] == "BREW15"


def test_expired_upcoming_and_disabled_offers_hidden():
    cfg = load_offers_config()
    offers = {o["id"]: o for o in cfg["offers"]}
    now = datetime(2026, 12, 12, 12, 0, tzinfo=IST)

    assert is_offer_active(offers["offer-expired-diwali"], now=now, country="india") is False
    assert is_offer_active(offers["offer-upcoming-newyear"], now=now, country="india") is False
    assert is_offer_active(offers["offer-disabled-flash"], now=now, country="india") is False


def test_offer_respects_country_selection():
    cfg = load_offers_config()
    now = datetime(2026, 12, 12, 12, 0, tzinfo=IST)
    uae_offer = get_active_offer(country="uae", product_slug="classic-cold-brew", now=now, offers_config=cfg)
    assert uae_offer is not None
    assert uae_offer["discount_code"] == "DUBAI20"

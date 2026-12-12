"""JSON-driven product catalog service supporting India and UAE localization."""

from __future__ import annotations

import glob
import json
from pathlib import Path
from typing import Any

from services.chatbot_service import load_country_config

BASE_DIR = Path(__file__).resolve().parent.parent
PRODUCTS_DIR = BASE_DIR / "data" / "products"


def list_products(country: str = "india", language: str = "en") -> list[dict[str, Any]]:
    """Load all product JSON files from data/products/ and apply country pricing overrides."""
    country_cfg = load_country_config(country)
    pricing_overrides = country_cfg.get("pricing", {})
    currency_symbol = country_cfg.get("currency_symbol", "₹")

    products: list[dict[str, Any]] = []
    for path_str in sorted(glob.glob(str(PRODUCTS_DIR / "*.json"))):
        with open(path_str, encoding="utf-8") as f:
            product = json.load(f)

        slug = product["slug"]
        override = pricing_overrides.get(slug)
        price = override["price"] if override else product["price"]
        mrp = override["mrp"] if override else product["mrp"]
        discount_pct = round(((mrp - price) / mrp) * 100) if mrp > price else 0

        enriched = dict(product)
        enriched["price"] = price
        enriched["mrp"] = mrp
        enriched["discount_pct"] = discount_pct
        enriched["currency_symbol"] = currency_symbol
        enriched["currency"] = country_cfg.get("currency", "INR")
        enriched["display_name"] = (
            product.get("name_ar", product["name"])
            if language == "ar"
            else product["name"]
        )
        enriched["display_subtitle"] = (
            product.get("subtitle_ar", product["subtitle"])
            if language == "ar"
            else product["subtitle"]
        )
        enriched["display_size"] = (
            product.get("size_ar", product["size"])
            if language == "ar"
            else product["size"]
        )
        products.append(enriched)
    return products


def get_product(slug: str, country: str = "india", language: str = "en") -> dict[str, Any] | None:
    """Fetch a single product by slug, returning None if not found."""
    for product in list_products(country=country, language=language):
        if product["slug"] == slug:
            return product
    return None

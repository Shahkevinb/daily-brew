"""Routes for the Daily Brew storefront, JSON-driven product pages, and dynamic offer API."""

from __future__ import annotations

from flask import Blueprint, abort, g, jsonify, render_template, request

from services.offer_service import get_active_offer
from services.product_service import get_product, list_products

product_bp = Blueprint("product", __name__)


@product_bp.route("/")
def index():
    products = list_products(country=g.country, language=g.lang)
    return render_template("index.html", products=products)


@product_bp.route("/products/<slug>")
def product_detail(slug: str):
    product = get_product(slug, country=g.country, language=g.lang)
    if not product:
        abort(404)
    all_products = list_products(country=g.country, language=g.lang)
    other_products = [p for p in all_products if p["slug"] != slug]
    product_offer = get_active_offer(country=g.country, product_slug=slug)
    return render_template(
        "product.html",
        product=product,
        other_products=other_products,
        all_products=all_products,
        product_offer=product_offer,
    )


@product_bp.route("/api/offers/active")
def api_active_offer():
    country = request.args.get("country", g.country)
    slug = request.args.get("product")
    offer = get_active_offer(country=country, product_slug=slug)
    return jsonify({"active": offer is not None, "offer": offer})

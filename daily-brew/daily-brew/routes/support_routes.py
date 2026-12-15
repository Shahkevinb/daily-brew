"""Internal routes for the Customer Support & Order Tracking dashboard (Part C)."""

from __future__ import annotations

from flask import Blueprint, current_app, jsonify, render_template, request

from services.order_service import (
    get_delayed_orders,
    get_order_metrics,
    list_orders_paginated,
    search_customer_orders,
)
from services.ticket_service import get_open_tickets_with_context

support_bp = Blueprint("support", __name__)


@support_bp.route("/support")
def support_dashboard():
    db_path = current_app.config.get("DATABASE_PATH")
    query = request.args.get("q", "").strip()
    page = request.args.get("page", 1, type=int)
    status_filter = request.args.get("status", "all").strip()

    metrics = get_order_metrics(db_path=db_path)
    search_result = search_customer_orders(query, db_path=db_path) if query else None
    open_tickets = get_open_tickets_with_context(db_path=db_path, limit=30)
    delayed_orders = get_delayed_orders(db_path=db_path, limit=25)
    paginated = list_orders_paginated(
        page=page,
        per_page=15,
        status_filter=None if status_filter == "all" else status_filter,
        db_path=db_path,
    )

    return render_template(
        "support.html",
        metrics=metrics,
        query=query,
        search_result=search_result,
        open_tickets=open_tickets,
        delayed_orders=delayed_orders,
        paginated=paginated,
    )


@support_bp.route("/api/support/search")
def api_support_search():
    db_path = current_app.config.get("DATABASE_PATH")
    query = request.args.get("q", "").strip()
    result = search_customer_orders(query, db_path=db_path)
    status_code = 200 if result.get("valid") else 400
    return jsonify(result), status_code

"""Order search, delayed shipment flagging, pagination, and support stats service."""

from __future__ import annotations

import re
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from database.db import get_connection

VALID_SEARCH_PATTERN = re.compile(r"^[A-Za-z0-9+\-\s]{3,40}$")


def _parse_dt(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(value)
        return dt.replace(tzinfo=None)
    except ValueError:
        return None


def is_order_delayed(
    order: dict[str, Any],
    as_of: datetime | None = None,
    threshold_days: int = 7,
) -> bool:
    """Return True if order is 'shipped' and shipped_at was strictly more than 7 days ago."""
    if str(order.get("status", "")).lower() != "shipped":
        return False
    shipped_dt = _parse_dt(order.get("shipped_at"))
    if shipped_dt is None:
        return False
    ref = (as_of or datetime.now()).replace(tzinfo=None)
    return (ref - shipped_dt) > timedelta(days=threshold_days)


def _enrich_order(row: Any, as_of: datetime | None = None) -> dict[str, Any]:
    item = dict(row)
    item["is_delayed"] = is_order_delayed(item, as_of=as_of)
    if item["is_delayed"] and item.get("shipped_at"):
        ref = (as_of or datetime.now()).replace(tzinfo=None)
        shipped_dt = _parse_dt(item["shipped_at"])
        item["days_since_shipped"] = (ref - shipped_dt).days if shipped_dt else None
    else:
        item["days_since_shipped"] = None
    return item


def search_customer_orders(
    raw_query: str,
    db_path: Path | str | None = None,
    as_of: datetime | None = None,
) -> dict[str, Any]:
    """Search by customer phone, order ID, or AWB; return all orders for that customer newest-first."""
    query = (raw_query or "").strip()
    if not query:
        return {"valid": False, "error": "Please enter a phone number, Order ID, or AWB.", "orders": []}
    if not VALID_SEARCH_PATTERN.match(query):
        return {
            "valid": False,
            "error": "Invalid search input. Use 3–40 letters/digits (e.g., 9876500011, DB10231, or DL883201).",
            "orders": [],
        }

    normalized = re.sub(r"[\s\-]", "", query)
    upper_norm = normalized.upper()

    with get_connection(db_path) as conn:
        # 1. Try direct phone match (also supports +91 prefix stripping if 12 digits)
        phone_candidate = normalized[-10:] if len(normalized) >= 10 and normalized.isdigit() else normalized
        customer_phone: str | None = None
        matched_by: str | None = None

        row = conn.execute(
            "SELECT customer_phone FROM orders WHERE customer_phone = ? LIMIT 1",
            (phone_candidate,),
        ).fetchone()
        if row:
            customer_phone = row["customer_phone"]
            matched_by = "phone"
        else:
            # 2. Try Order ID match (normalized uppercase so primary key B-tree index is used)
            row = conn.execute(
                "SELECT customer_phone FROM orders WHERE order_id = ? LIMIT 1",
                (upper_norm,),
            ).fetchone()
            if row:
                customer_phone = row["customer_phone"]
                matched_by = "order_id"
            else:
                # 3. Try AWB tracking number match (normalized uppercase so idx_orders_awb is used)
                row = conn.execute(
                    "SELECT customer_phone FROM orders WHERE awb = ? LIMIT 1",
                    (upper_norm,),
                ).fetchone()
                if row:
                    customer_phone = row["customer_phone"]
                    matched_by = "awb"

        if not customer_phone:
            return {
                "valid": True,
                "found": False,
                "query": query,
                "matched_by": None,
                "customer_name": None,
                "customer_phone": None,
                "orders": [],
            }

        rows = conn.execute(
            """
            SELECT order_id, customer_phone, customer_name, created_at, shipped_at,
                   status, courier, awb, pincode, items, total
            FROM orders
            WHERE customer_phone = ?
            ORDER BY created_at DESC
            """,
            (customer_phone,),
        ).fetchall()

    orders = [_enrich_order(r, as_of=as_of) for r in rows]
    return {
        "valid": True,
        "found": True,
        "query": query,
        "matched_by": matched_by,
        "customer_name": orders[0]["customer_name"] if orders else None,
        "customer_phone": customer_phone,
        "orders": orders,
    }


def get_latest_order_for_phone(
    customer_phone: str,
    db_path: Path | str | None = None,
    as_of: datetime | None = None,
) -> dict[str, Any] | None:
    """Return the customer's single newest order, or None if missing."""
    with get_connection(db_path) as conn:
        row = conn.execute(
            """
            SELECT order_id, customer_phone, customer_name, created_at, shipped_at,
                   status, courier, awb, pincode, items, total
            FROM orders
            WHERE customer_phone = ?
            ORDER BY created_at DESC
            LIMIT 1
            """,
            (customer_phone.strip(),),
        ).fetchone()
    return _enrich_order(row, as_of=as_of) if row else None


def get_delayed_orders(
    db_path: Path | str | None = None,
    as_of: datetime | None = None,
    limit: int = 50,
) -> list[dict[str, Any]]:
    """Return orders with status='shipped' whose shipped_at is strictly older than 7 days."""
    ref = (as_of or datetime.now()).replace(tzinfo=None)
    cutoff = (ref - timedelta(days=7)).strftime("%Y-%m-%dT%H:%M:%S")
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT order_id, customer_phone, customer_name, created_at, shipped_at,
                   status, courier, awb, pincode, items, total
            FROM orders
            WHERE status = 'shipped'
              AND shipped_at IS NOT NULL
              AND shipped_at < ?
            ORDER BY shipped_at ASC
            LIMIT ?
            """,
            (cutoff, limit),
        ).fetchall()
    return [_enrich_order(r, as_of=ref) for r in rows]


def list_orders_paginated(
    page: int = 1,
    per_page: int = 20,
    status_filter: str | None = None,
    db_path: Path | str | None = None,
    as_of: datetime | None = None,
) -> dict[str, Any]:
    """Return paginated newest-first orders with optional status filter."""
    page = max(1, page)
    per_page = max(1, min(per_page, 100))
    offset = (page - 1) * per_page

    valid_statuses = {"packed", "shipped", "delivered", "returned"}
    cleaned_status = status_filter.lower() if status_filter and status_filter.lower() in valid_statuses else None

    with get_connection(db_path) as conn:
        if cleaned_status:
            total = conn.execute(
                "SELECT COUNT(*) FROM orders WHERE status = ?",
                (cleaned_status,),
            ).fetchone()[0]
            rows = conn.execute(
                """
                SELECT order_id, customer_phone, customer_name, created_at, shipped_at,
                       status, courier, awb, pincode, items, total
                FROM orders
                WHERE status = ?
                ORDER BY created_at DESC
                LIMIT ? OFFSET ?
                """,
                (cleaned_status, per_page, offset),
            ).fetchall()
        else:
            total = conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
            rows = conn.execute(
                """
                SELECT order_id, customer_phone, customer_name, created_at, shipped_at,
                       status, courier, awb, pincode, items, total
                FROM orders
                ORDER BY created_at DESC
                LIMIT ? OFFSET ?
                """,
                (per_page, offset),
            ).fetchall()

    total_pages = max(1, (int(total) + per_page - 1) // per_page)
    return {
        "orders": [_enrich_order(r, as_of=as_of) for r in rows],
        "page": page,
        "per_page": per_page,
        "total": int(total),
        "total_pages": total_pages,
        "status_filter": cleaned_status or "all",
    }


def get_order_metrics(
    db_path: Path | str | None = None,
    as_of: datetime | None = None,
) -> dict[str, int]:
    """Compute top-level KPI metrics for the support dashboard."""
    ref = (as_of or datetime.now()).replace(tzinfo=None)
    cutoff = (ref - timedelta(days=7)).strftime("%Y-%m-%dT%H:%M:%S")
    with get_connection(db_path) as conn:
        total_orders = conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
        delayed_shipments = conn.execute(
            """
            SELECT COUNT(*) FROM orders
            WHERE status = 'shipped'
              AND shipped_at IS NOT NULL
              AND shipped_at < ?
            """,
            (cutoff,),
        ).fetchone()[0]
        open_tickets = conn.execute(
            "SELECT COUNT(*) FROM tickets WHERE status = 'open'"
        ).fetchone()[0]
        multi_ticket_customers = conn.execute(
            """
            SELECT COUNT(*) FROM (
                SELECT customer_phone
                FROM tickets
                WHERE status = 'open'
                GROUP BY customer_phone
                HAVING COUNT(*) > 1
            )
            """
        ).fetchone()[0]

    return {
        "total_orders": int(total_orders),
        "delayed_shipments": int(delayed_shipments),
        "open_tickets": int(open_tickets),
        "multi_ticket_customers": int(multi_ticket_customers),
    }

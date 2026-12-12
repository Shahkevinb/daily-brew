"""Support ticket listing, multi-open-ticket flags, and deterministic suggested replies."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

from database.db import get_connection
from services.order_service import get_latest_order_for_phone, is_order_delayed


def generate_suggested_reply(
    latest_order: dict[str, Any] | None,
    customer_name: str | None = None,
    as_of: datetime | None = None,
) -> str:
    """Build a polite, deterministic suggested reply based on the customer's latest order status."""
    greeting_name = customer_name or (latest_order.get("customer_name") if latest_order else None) or "there"
    if not latest_order:
        return (
            f"Hi {greeting_name}, thank you for reaching out to Daily Brew Support! "
            "We could not locate an order under this phone number. Could you please share "
            "your Order ID (e.g., DB10231) or registered phone/email so we can check right away?"
        )

    order_id = latest_order["order_id"]
    items = latest_order["items"]
    status = str(latest_order["status"]).lower()
    courier = latest_order.get("courier") or "our courier partner"
    awb = latest_order.get("awb") or "pending assignment"

    if status == "packed":
        return (
            f"Hi {greeting_name}, thanks for checking in! Your order {order_id} ({items}) "
            "is currently packed at our facility and scheduled for dispatch within 1–2 business days. "
            "We will share your tracking number as soon as it is picked up."
        )

    if status == "shipped":
        if is_order_delayed(latest_order, as_of=as_of):
            return (
                f"Hi {greeting_name}, we sincerely apologize for the delay on your order {order_id} "
                f"({items}). It was shipped via {courier} (AWB: {awb}) more than 7 days ago and hasn't "
                "been delivered yet. We are escalating this with our logistics team for an urgent status "
                "update and will get back to you within 24 hours."
            )
        return (
            f"Hi {greeting_name}, your order {order_id} ({items}) has been shipped via {courier} "
            f"(Tracking AWB: {awb}). Standard delivery takes 3–7 business days depending on your pin code. "
            "Please let us know if you need any further help!"
        )

    if status == "delivered":
        return (
            f"Hi {greeting_name}, our records show your order {order_id} ({items}) via {courier} "
            f"(AWB: {awb}) was marked delivered. If you haven't received the parcel or if any bottle "
            "arrived damaged, please reply within 48 hours so we can arrange an immediate replacement or refund."
        )

    if status == "returned":
        return (
            f"Hi {greeting_name}, we see your order {order_id} ({items}) via {courier} (AWB: {awb}) "
            "was marked as returned to origin. Please confirm whether you would prefer a free reshipment "
            "to your address or a full refund (credited in 5–7 business days)."
        )

    return (
        f"Hi {greeting_name}, thank you for contacting Daily Brew Support regarding order {order_id}. "
        "Our team is reviewing the latest shipment details and will update you shortly."
    )


def get_multi_open_ticket_counts(db_path: Path | str | None = None) -> dict[str, int]:
    """Return {customer_phone: open_ticket_count} for customers with > 1 open ticket."""
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT customer_phone, COUNT(*) AS open_count
            FROM tickets
            WHERE status = 'open'
            GROUP BY customer_phone
            HAVING COUNT(*) > 1
            """
        ).fetchall()
    return {row["customer_phone"]: int(row["open_count"]) for row in rows}


def get_open_tickets_with_context(
    db_path: Path | str | None = None,
    as_of: datetime | None = None,
    limit: int = 50,
) -> list[dict[str, Any]]:
    """Fetch open tickets enriched with latest order, warning flags, and editable suggested reply."""
    multi_counts = get_multi_open_ticket_counts(db_path)

    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT ticket_id, customer_phone, created_at, channel, message, status
            FROM tickets
            WHERE status = 'open'
            ORDER BY created_at DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()

    enriched: list[dict[str, Any]] = []
    for row in rows:
        item = dict(row)
        phone = item["customer_phone"]
        latest_order = get_latest_order_for_phone(phone, db_path=db_path, as_of=as_of)
        open_count = multi_counts.get(phone, 1)
        is_delayed = bool(latest_order and latest_order.get("is_delayed"))
        item["latest_order"] = latest_order
        item["customer_name"] = latest_order["customer_name"] if latest_order else "Unknown Customer"
        item["open_ticket_count"] = open_count
        item["has_multiple_open_tickets"] = open_count > 1
        item["has_delayed_order"] = is_delayed
        item["suggested_reply"] = generate_suggested_reply(
            latest_order=latest_order,
            customer_name=latest_order["customer_name"] if latest_order else None,
            as_of=as_of,
        )
        enriched.append(item)
    return enriched

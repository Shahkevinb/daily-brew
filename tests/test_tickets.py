"""Tests for support ticket context, multiple-open-ticket flags, and suggested replies."""

from datetime import datetime

from services.ticket_service import generate_suggested_reply, get_open_tickets_with_context


def test_suggested_replies_cover_all_order_statuses():
    as_of = datetime(2026, 12, 12, 12, 0, 0)

    packed = {"order_id": "DB1", "customer_name": "Asha", "items": "Cold Brew", "status": "packed", "shipped_at": None}
    shipped_ok = {"order_id": "DB2", "customer_name": "Asha", "items": "Cold Brew", "status": "shipped", "shipped_at": "2026-12-10T10:00:00", "courier": "Delhivery", "awb": "DL1"}
    shipped_late = {"order_id": "DB3", "customer_name": "Asha", "items": "Cold Brew", "status": "shipped", "shipped_at": "2026-11-21T10:00:00", "courier": "Delhivery", "awb": "DL2"}
    delivered = {"order_id": "DB4", "customer_name": "Asha", "items": "Cold Brew", "status": "delivered", "shipped_at": "2026-12-01T10:00:00", "courier": "BlueDart", "awb": "BD1"}
    returned = {"order_id": "DB5", "customer_name": "Asha", "items": "Cold Brew", "status": "returned", "shipped_at": "2026-12-01T10:00:00", "courier": "Delhivery", "awb": "DL3"}

    assert "packed" in generate_suggested_reply(packed, as_of=as_of).lower()
    assert "dl1" in generate_suggested_reply(shipped_ok, as_of=as_of).lower()
    assert "more than 7 days" in generate_suggested_reply(shipped_late, as_of=as_of).lower()
    assert "marked delivered" in generate_suggested_reply(delivered, as_of=as_of).lower()
    assert "returned" in generate_suggested_reply(returned, as_of=as_of).lower()
    assert "could not locate" in generate_suggested_reply(None, customer_name="Guest", as_of=as_of).lower()


def test_multiple_open_ticket_warning_flag(temp_db):
    as_of = datetime(2026, 12, 12, 12, 0, 0)
    tickets = get_open_tickets_with_context(db_path=temp_db, as_of=as_of, limit=50)
    by_id = {t["ticket_id"]: t for t in tickets}

    assert by_id["T501"]["has_multiple_open_tickets"] is True
    assert by_id["T501"]["open_ticket_count"] >= 2
    assert by_id["T502"]["has_multiple_open_tickets"] is False

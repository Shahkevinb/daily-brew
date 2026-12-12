"""Tests for SQLite DB initialization, search, sorting, and 7-day delayed shipment warnings."""

from datetime import datetime

from scripts.initialize_db import initialize_database
from services.order_service import is_order_delayed, search_customer_orders


def test_db_init_is_idempotent(temp_db):
    summary_2 = initialize_database(db_path=temp_db, regenerate_csvs=False)
    assert summary_2["total_orders_in_db"] == 1000
    assert summary_2["total_tickets_in_db"] == 40


def test_search_by_phone_order_id_and_awb_newest_first(temp_db):
    by_phone = search_customer_orders("9876500011", db_path=temp_db)
    by_order = search_customer_orders("db10231", db_path=temp_db)
    by_awb = search_customer_orders("DL883201", db_path=temp_db)

    assert by_phone["found"] is True
    assert by_phone["customer_name"] == "Asha R"
    assert [o["order_id"] for o in by_phone["orders"]] == [o["order_id"] for o in by_order["orders"]]
    assert [o["order_id"] for o in by_phone["orders"]] == [o["order_id"] for o in by_awb["orders"]]

    dates = [o["created_at"] for o in by_phone["orders"]]
    assert dates == sorted(dates, reverse=True)


def test_search_invalid_and_missing_inputs(temp_db):
    empty = search_customer_orders("", db_path=temp_db)
    bad = search_customer_orders("<script>alert(1)</script>", db_path=temp_db)
    missing = search_customer_orders("DB999999", db_path=temp_db)

    assert empty["valid"] is False
    assert bad["valid"] is False
    assert missing["valid"] is True
    assert missing["found"] is False


def test_delayed_shipment_seven_day_boundary():
    as_of = datetime(2026, 12, 12, 12, 0, 0)

    exact_7_days = {"status": "shipped", "shipped_at": "2026-12-05T12:00:00"}
    seven_days_one_sec = {"status": "shipped", "shipped_at": "2026-12-05T11:59:59"}
    delivered_old = {"status": "delivered", "shipped_at": "2026-11-20T10:00:00"}
    packed_old = {"status": "packed", "shipped_at": None}

    assert is_order_delayed(exact_7_days, as_of=as_of) is False
    assert is_order_delayed(seven_days_one_sec, as_of=as_of) is True
    assert is_order_delayed(delivered_old, as_of=as_of) is False
    assert is_order_delayed(packed_old, as_of=as_of) is False

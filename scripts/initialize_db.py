"""Idempotent SQLite database initialization and CSV import script."""

from __future__ import annotations

import csv
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from database.db import get_connection, init_db
from scripts.generate_data import generate as generate_csvs


def import_orders_csv(csv_path: Path, db_path: Path | str | None = None) -> int:
    """Upsert orders from CSV into SQLite without creating duplicates."""
    with csv_path.open("r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    with get_connection(db_path) as conn:
        conn.executemany(
            """
            INSERT INTO orders (
                order_id, customer_phone, customer_name, created_at,
                shipped_at, status, courier, awb, pincode, items, total
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(order_id) DO UPDATE SET
                customer_phone = excluded.customer_phone,
                customer_name = excluded.customer_name,
                created_at = excluded.created_at,
                shipped_at = excluded.shipped_at,
                status = excluded.status,
                courier = excluded.courier,
                awb = excluded.awb,
                pincode = excluded.pincode,
                items = excluded.items,
                total = excluded.total
            """,
            [
                (
                    r["order_id"].strip(),
                    r["customer_phone"].strip(),
                    r["customer_name"].strip(),
                    r["created_at"].strip(),
                    (r.get("shipped_at") or "").strip() or None,
                    r["status"].strip().lower(),
                    (r.get("courier") or "").strip() or None,
                    (r.get("awb") or "").strip() or None,
                    r["pincode"].strip(),
                    r["items"].strip(),
                    float(r["total"]),
                )
                for r in rows
            ],
        )
        conn.commit()
    return len(rows)


def import_tickets_csv(csv_path: Path, db_path: Path | str | None = None) -> int:
    """Upsert support tickets from CSV into SQLite without creating duplicates."""
    with csv_path.open("r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    with get_connection(db_path) as conn:
        conn.executemany(
            """
            INSERT INTO tickets (
                ticket_id, customer_phone, created_at, channel, message, status
            )
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(ticket_id) DO UPDATE SET
                customer_phone = excluded.customer_phone,
                created_at = excluded.created_at,
                channel = excluded.channel,
                message = excluded.message,
                status = excluded.status
            """,
            [
                (
                    r["ticket_id"].strip(),
                    r["customer_phone"].strip(),
                    r["created_at"].strip(),
                    r["channel"].strip().lower(),
                    r["message"].strip(),
                    r["status"].strip().lower(),
                )
                for r in rows
            ],
        )
        conn.commit()
    return len(rows)


def initialize_database(
    db_path: Path | str | None = None,
    regenerate_csvs: bool = False,
) -> dict[str, int | str]:
    """Ensure CSVs exist, initialize schema, and import orders & tickets idempotently."""
    orders_csv = BASE_DIR / "data" / "orders.csv"
    tickets_csv = BASE_DIR / "data" / "tickets.csv"
    if regenerate_csvs or not orders_csv.exists() or not tickets_csv.exists():
        generate_csvs()

    resolved_db = init_db(db_path)
    orders_count = import_orders_csv(orders_csv, resolved_db)
    tickets_count = import_tickets_csv(tickets_csv, resolved_db)

    with get_connection(resolved_db) as conn:
        db_orders = conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
        db_tickets = conn.execute("SELECT COUNT(*) FROM tickets").fetchone()[0]

    return {
        "db_path": str(resolved_db),
        "imported_orders": orders_count,
        "imported_tickets": tickets_count,
        "total_orders_in_db": int(db_orders),
        "total_tickets_in_db": int(db_tickets),
    }


if __name__ == "__main__":
    summary = initialize_database()
    print("Database initialized:", summary)

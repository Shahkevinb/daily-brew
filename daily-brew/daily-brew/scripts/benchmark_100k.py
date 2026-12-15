"""Optional 100,000-order SQLite benchmark verifying B-tree & composite index lookup speed."""

from __future__ import annotations

import random
import sqlite3
import tempfile
import time
from datetime import datetime, timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
SCHEMA_PATH = BASE_DIR / "database" / "schema.sql"


def run_benchmark(num_orders: int = 100_000) -> dict:
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "bench_100k.db"
        conn = sqlite3.connect(str(db_path))
        conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))

        rng = random.Random(42)
        base_dt = datetime(2026, 12, 12, 12, 0, 0)
        statuses = ("delivered", "shipped", "packed", "returned")

        rows = []
        for i in range(1, num_orders + 1):
            oid = f"DB{100000 + i}"
            phone = f"98{10000000 + (i % 40000):08d}"
            st = statuses[i % 4]
            created = (base_dt - timedelta(days=i % 60)).strftime("%Y-%m-%dT%H:%M:%S")
            shipped = "" if st == "packed" else (base_dt - timedelta(days=(i % 60) - 1)).strftime("%Y-%m-%dT%H:%M:%S")
            awb = "" if st == "packed" else f"DL{1000000 + i}"
            rows.append((oid, phone, f"User {i}", created, shipped or None, st, "Delhivery" if awb else None, awb or None, "560034", "Cold Brew 6-pack x1", 540.0))

        t0 = time.perf_counter()
        conn.executemany(
            """
            INSERT INTO orders (
                order_id, customer_phone, customer_name, created_at,
                shipped_at, status, courier, awb, pincode, items, total
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            rows,
        )
        conn.commit()
        insert_s = round(time.perf_counter() - t0, 3)

        # Measure indexed queries (average over 200 lookups)
        sample_phones = [f"98{10000000 + rng.randint(1, 39999):08d}" for _ in range(200)]
        t1 = time.perf_counter()
        for ph in sample_phones:
            conn.execute(
                "SELECT order_id, status FROM orders WHERE customer_phone = ? ORDER BY created_at DESC",
                (ph,),
            ).fetchall()
        phone_avg_ms = round(((time.perf_counter() - t1) / len(sample_phones)) * 1000, 4)

        sample_oids = [f"DB{100000 + rng.randint(1, num_orders)}" for _ in range(200)]
        t2 = time.perf_counter()
        for oid in sample_oids:
            conn.execute("SELECT customer_phone FROM orders WHERE order_id = ?", (oid,)).fetchone()
        oid_avg_ms = round(((time.perf_counter() - t2) / len(sample_oids)) * 1000, 4)

        plan_phone = conn.execute(
            "EXPLAIN QUERY PLAN SELECT order_id, status FROM orders WHERE customer_phone = '9810000010' ORDER BY created_at DESC"
        ).fetchall()
        plan_delayed = conn.execute(
            "EXPLAIN QUERY PLAN SELECT order_id FROM orders WHERE status = 'shipped' AND shipped_at < '2026-12-05T12:00:00'"
        ).fetchall()
        conn.close()

        return {
            "num_orders": num_orders,
            "insert_time_s": insert_s,
            "phone_lookup_avg_ms": phone_avg_ms,
            "order_id_lookup_avg_ms": oid_avg_ms,
            "explain_phone_history": [list(r) for r in plan_phone],
            "explain_delayed_shipments": [list(r) for r in plan_delayed],
        }


if __name__ == "__main__":
    res = run_benchmark()
    print("100k SQLite Benchmark:", res)

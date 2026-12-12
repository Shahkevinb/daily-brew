"""Generate 1,000 reproducible synthetic orders and support tickets preserving original assignment samples."""

from __future__ import annotations

import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

SEED = 42
REFERENCE_NOW = datetime(2026, 12, 12, 12, 0, 0)

# Original 4 sample orders from the assignment PDF (with consistent shipped_at added)
ORIGINAL_ORDERS = [
    {
        "order_id": "DB10231",
        "customer_phone": "9876500011",
        "customer_name": "Asha R",
        "created_at": "2026-11-20T10:12:00",
        "shipped_at": "2026-11-21T09:00:00",
        "status": "shipped",
        "courier": "Delhivery",
        "awb": "DL883201",
        "pincode": "560034",
        "items": "Cold Brew 6-pack x1",
        "total": 540,
    },
    {
        "order_id": "DB10232",
        "customer_phone": "9876500022",
        "customer_name": "Rohit K",
        "created_at": "2026-11-21T14:40:00",
        "shipped_at": "2026-11-22T10:15:00",
        "status": "delivered",
        "courier": "BlueDart",
        "awb": "BD772110",
        "pincode": "400050",
        "items": "Beans 250g x2",
        "total": 798,
    },
    {
        "order_id": "DB10233",
        "customer_phone": "9876500011",
        "customer_name": "Asha R",
        "created_at": "2026-11-25T09:05:00",
        "shipped_at": "",
        "status": "packed",
        "courier": "",
        "awb": "",
        "pincode": "560034",
        "items": "Instant Coffee x3",
        "total": 747,
    },
    {
        "order_id": "DB10234",
        "customer_phone": "9876500033",
        "customer_name": "Meera S",
        "created_at": "2026-11-18T18:22:00",
        "shipped_at": "2026-11-19T11:30:00",
        "status": "returned",
        "courier": "Delhivery",
        "awb": "DL883355",
        "pincode": "110017",
        "items": "Cold Brew 6-pack x1",
        "total": 540,
    },
]

# Original 2 sample tickets from the assignment PDF
ORIGINAL_TICKETS = [
    {
        "ticket_id": "T501",
        "customer_phone": "9876500011",
        "created_at": "2026-11-26T11:00:00",
        "channel": "whatsapp",
        "message": "where is my order??",
        "status": "open",
    },
    {
        "ticket_id": "T502",
        "customer_phone": "9876500033",
        "created_at": "2026-11-26T12:30:00",
        "channel": "email",
        "message": "I never got my coffee, refund please",
        "status": "open",
    },
]

FIRST_NAMES = [
    "Aarav", "Vivaan", "Aditya", "Vihaan", "Arjun", "Sai", "Reyansh", "Kabir",
    "Ananya", "Diya", "Saanvi", "Aanya", "Pari", "Myra", "Riya", "Kavya",
    "Ishaan", "Rohan", "Vikram", "Neha", "Pooja", "Priya", "Sneha", "Karan",
    "Siddharth", "Tanvi", "Nikhil", "Shreya", "Varun", "Megha",
]
LAST_INITIALS = ["A", "B", "D", "G", "K", "M", "N", "P", "R", "S", "T", "V"]
PINCODES = ["560034", "400050", "110017", "500081", "600040", "411001", "700019", "380015", "302001", "682016"]
CATALOG = [
    ("Cold Brew 6-pack", 540),
    ("Hazelnut Cold Brew 6-pack", 599),
    ("Beans 250g", 399),
    ("Instant Coffee", 249),
]
COURIERS = [("Delhivery", "DL"), ("BlueDart", "BD"), ("Xpressbees", "XB")]

TICKET_MESSAGES = [
    ("whatsapp", "where is my order??"),
    ("whatsapp", "Order hasn't arrived yet, please share tracking update."),
    ("email", "Hi team, can you check when my cold brew will be delivered?"),
    ("whatsapp", "Mera order abhi tak packed dikha raha hai, kab ship hoga?"),
    ("email", "Tracking hasn't moved in 8 days. Is my shipment stuck?"),
    ("web", "Need an update on my AWB tracking number."),
    ("whatsapp", "One bottle leaked in transit, please help with replacement."),
    ("email", "Courier marked returned without calling me. Please assist."),
]


def generate(total_orders: int = 1000, total_tickets: int = 40) -> tuple[Path, Path]:
    """Generate orders.csv and tickets.csv deterministically."""
    rng = random.Random(SEED)
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    # Build a pool of ~420 repeat customers so many customers have multiple orders
    customer_pool: list[tuple[str, str, str]] = [
        ("9876500011", "Asha R", "560034"),
        ("9876500022", "Rohit K", "400050"),
        ("9876500033", "Meera S", "110017"),
    ]
    used_phones = {c[0] for c in customer_pool}
    for i in range(420):
        phone = f"98{rng.randint(10000000, 99999999)}"
        while phone in used_phones:
            phone = f"98{rng.randint(10000000, 99999999)}"
        used_phones.add(phone)
        name = f"{rng.choice(FIRST_NAMES)} {rng.choice(LAST_INITIALS)}"
        pincode = rng.choice(PINCODES)
        customer_pool.append((phone, name, pincode))

    orders = list(ORIGINAL_ORDERS)
    next_num = 10235
    used_awbs = {o["awb"] for o in orders if o["awb"]}

    # Distribution: ~56% delivered, ~20% packed, ~18% shipped (mix of recent and >7-day delayed), ~6% returned
    for idx in range(total_orders - len(ORIGINAL_ORDERS)):
        phone, name, pincode = rng.choice(customer_pool)
        item_name, unit_price = rng.choice(CATALOG)
        qty = rng.choices([1, 2, 3], weights=[65, 25, 10])[0]
        items_str = f"{item_name} x{qty}"
        total = unit_price * qty

        roll = rng.random()
        if roll < 0.56:
            status = "delivered"
            days_ago = rng.randint(5, 45)
        elif roll < 0.76:
            status = "packed"
            days_ago = rng.randint(0, 3)
        elif roll < 0.94:
            status = "shipped"
            # Roughly one-third of shipped orders are delayed (>7 days shipped) for realistic warning flags
            if idx % 3 == 0:
                days_ago = rng.randint(10, 22)
            else:
                days_ago = rng.randint(2, 6)
        else:
            status = "returned"
            days_ago = rng.randint(10, 40)

        created_dt = REFERENCE_NOW - timedelta(
            days=days_ago,
            hours=rng.randint(0, 12),
            minutes=rng.randint(0, 59),
        )

        if status == "packed":
            shipped_at = ""
            courier = ""
            awb = ""
        else:
            ship_delay_hours = rng.randint(12, 36)
            shipped_dt = min(REFERENCE_NOW - timedelta(hours=1), created_dt + timedelta(hours=ship_delay_hours))
            shipped_at = shipped_dt.strftime("%Y-%m-%dT%H:%M:%S")
            courier, prefix = rng.choice(COURIERS)
            awb_num = rng.randint(100000, 999999)
            awb = f"{prefix}{awb_num}"
            while awb in used_awbs:
                awb_num = rng.randint(100000, 999999)
                awb = f"{prefix}{awb_num}"
            used_awbs.add(awb)

        orders.append(
            {
                "order_id": f"DB{next_num}",
                "customer_phone": phone,
                "customer_name": name,
                "created_at": created_dt.strftime("%Y-%m-%dT%H:%M:%S"),
                "shipped_at": shipped_at,
                "status": status,
                "courier": courier,
                "awb": awb,
                "pincode": pincode,
                "items": items_str,
                "total": total,
            }
        )
        next_num += 1

    orders_path = DATA_DIR / "orders.csv"
    order_fields = [
        "order_id", "customer_phone", "customer_name", "created_at",
        "shipped_at", "status", "courier", "awb", "pincode", "items", "total",
    ]
    with orders_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=order_fields)
        writer.writeheader()
        writer.writerows(orders)

    # Generate tickets including multiple open tickets for Asha R and several other customers
    tickets = list(ORIGINAL_TICKETS)
    shipped_or_returned_phones = list({
        o["customer_phone"] for o in orders if o["status"] in {"shipped", "packed", "returned"}
    })
    shipped_or_returned_phones.sort()

    # Ensure Asha R (already has T501) + 4 other customers have >1 open ticket
    multi_ticket_phones = ["9876500011"] + shipped_or_returned_phones[:4]
    t_num = 503

    # Add open tickets for multi-ticket customers (1 extra for Asha R, 2 each for the other 4)
    for idx_p, phone in enumerate(multi_ticket_phones):
        extra_count = 1 if idx_p == 0 else 2
        for _ in range(extra_count):
            channel, msg = rng.choice(TICKET_MESSAGES)
            created_dt = REFERENCE_NOW - timedelta(days=rng.randint(0, 4), hours=rng.randint(1, 10))
            tickets.append(
                {
                    "ticket_id": f"T{t_num}",
                    "customer_phone": phone,
                    "created_at": created_dt.strftime("%Y-%m-%dT%H:%M:%S"),
                    "channel": channel,
                    "message": msg,
                    "status": "open",
                }
            )
            t_num += 1

    # Fill remaining tickets up to total_tickets
    while len(tickets) < total_tickets:
        phone = rng.choice(shipped_or_returned_phones)
        channel, msg = rng.choice(TICKET_MESSAGES)
        status = "open" if rng.random() < 0.72 else "closed"
        created_dt = REFERENCE_NOW - timedelta(days=rng.randint(0, 14), hours=rng.randint(0, 23))
        tickets.append(
            {
                "ticket_id": f"T{t_num}",
                "customer_phone": phone,
                "created_at": created_dt.strftime("%Y-%m-%dT%H:%M:%S"),
                "channel": channel,
                "message": msg,
                "status": status,
            }
        )
        t_num += 1

    tickets_path = DATA_DIR / "tickets.csv"
    ticket_fields = ["ticket_id", "customer_phone", "created_at", "channel", "message", "status"]
    with tickets_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=ticket_fields)
        writer.writeheader()
        writer.writerows(tickets)

    return orders_path, tickets_path


if __name__ == "__main__":
    o_path, t_path = generate()
    print(f"Generated orders -> {o_path}")
    print(f"Generated tickets -> {t_path}")

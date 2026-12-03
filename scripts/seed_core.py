import os
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import psycopg
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.environ["DATABASE_URL"]

CUSTOMERS = [
    ("CUST001", "Aarav Sharma", "aarav@example.test"),
    ("CUST002", "Diya Patel", "diya@example.test"),
    ("CUST003", "Kabir Mehta", "kabir@example.test"),
    ("CUST004", "Ananya Rao", "ananya@example.test"),
    ("CUST005", "Ishaan Gupta", "ishaan@example.test"),
    ("CUST006", "Meera Nair", "meera@example.test"),
    ("CUST007", "Rohan Das", "rohan@example.test"),
    ("CUST008", "Sana Khan", "sana@example.test"),
    ("CUST009", "Arjun Iyer", "arjun@example.test"),
    ("CUST010", "Neha Verma", "neha@example.test"),
]

AGENTS = [
    (
        "AGENT001",
        "Priya Support",
        "priya.agent@example.test",
        "support_agent",
        "shipping",
    ),
    (
        "AGENT002",
        "Rahul Support",
        "rahul.agent@example.test",
        "support_agent",
        "billing",
    ),
    ("AGENT003", "Maya Support", "maya.agent@example.test", "support_agent", "returns"),
    (
        "AGENT004",
        "Ananya General",
        "ananya.general@example.test",
        "support_agent",
        "general",
    ),
    ("LEAD001", "Kiran Lead", "kiran.lead@example.test", "support_lead", "all"),
]

STATUSES = ["placed", "shipped", "delivered", "returned", "cancelled"]

CONDITIONS = ["new", "opened", "damaged"]

AMOUNTS = [
    Decimal("499.00"),
    Decimal("1299.00"),
    Decimal("2499.00"),
    Decimal("4500.00"),
    Decimal("6200.00"),
    Decimal("8500.00"),
    Decimal("12500.00"),
]


def seed_customers(cur):
    for customer_id, name, email in CUSTOMERS:
        cur.execute(
            """
            INSERT INTO customers (customer_id, full_name, email)
            VALUES (%s, %s, %s)
            ON CONFLICT (customer_id) DO NOTHING
            """,
            (customer_id, name, email),
        )


def seed_orders(cur):
    now = datetime.now(UTC)

    for number in range(1, 51):
        order_id = f"{10233 + number}"
        customer_id = CUSTOMERS[(number - 1) % len(CUSTOMERS)][0]
        # Generate varied order scenarios, with order 10234 reserved for our shipping demo.
        status = STATUSES[(number - 1) % len(STATUSES)]
        condition = CONDITIONS[(number - 1) % len(CONDITIONS)]
        amount = AMOUNTS[(number - 1) % len(AMOUNTS)]
        ordered_at = now - timedelta(days=(number % 45) + 1)

        # Keep the first demo order shipped and exactly 10 days old.
        if number == 1:
            status = "shipped"
            condition = "new"
            ordered_at = now - timedelta(days=10)

        delivered_at = None
        if status in ("delivered", "returned"):
            delivered_at = ordered_at + timedelta(days=3)

        tracking_number = None
        if status in ("shipped", "delivered", "returned"):
            tracking_number = f"TRK{number:06d}"

        cur.execute(
            """
            INSERT INTO orders (
                order_id, customer_id, order_status, total_amount,
                currency, item_condition, ordered_at, delivered_at,
                tracking_number
            )
            VALUES (%s, %s, %s, %s, 'INR', %s, %s, %s, %s)
            ON CONFLICT (order_id) DO UPDATE SET
            customer_id = EXCLUDED.customer_id,
            order_status = EXCLUDED.order_status,
            total_amount = EXCLUDED.total_amount,
            item_condition = EXCLUDED.item_condition,
            ordered_at = EXCLUDED.ordered_at,
            delivered_at = EXCLUDED.delivered_at,
            tracking_number = EXCLUDED.tracking_number
            """,
            (
                order_id,
                customer_id,
                status,
                amount,
                condition,
                ordered_at,
                delivered_at,
                tracking_number,
            ),
        )


def seed_users(cur):
    # Upsert agents so queue or role changes are applied on every seed run.
    for user_id, name, email, role, queue in AGENTS:
        cur.execute(
            """
            INSERT INTO users (
                user_id, full_name, email, user_role, assigned_queue
            )
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT (user_id) DO UPDATE SET
                full_name = EXCLUDED.full_name,
                email = EXCLUDED.email,
                user_role = EXCLUDED.user_role,
                assigned_queue = EXCLUDED.assigned_queue
            """,
            (user_id, name, email, role, queue),
        )


def main():
    with psycopg.connect(DATABASE_URL) as conn, conn.cursor() as cur:
        seed_customers(cur)
        seed_orders(cur)
        seed_users(cur)

    print("Core seed data inserted successfully.")


if __name__ == "__main__":
    main()

import os
from datetime import datetime
from decimal import Decimal

import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row
from pydantic import BaseModel

# Load the local PostgreSQL connection settings.
load_dotenv(".env")
DATABASE_URL = os.environ["DATABASE_URL"]


class OrderDetails(BaseModel):
    """Validated order information returned by the lookup tool."""

    order_id: str
    customer_id: str
    order_status: str
    total_amount: Decimal
    currency: str
    item_condition: str
    ordered_at: datetime
    delivered_at: datetime | None
    tracking_number: str | None


def get_order(order_id: str, customer_id: str) -> OrderDetails | None:
    """Return an order only when it belongs to the supplied customer."""

    # Reject missing identifiers before querying the database.
    if not order_id.strip() or not customer_id.strip():
        raise ValueError("Order ID and customer ID are required.")

    sql = """
        SELECT
            order_id,
            customer_id,
            order_status,
            total_amount,
            currency,
            item_condition,
            ordered_at,
            delivered_at,
            tracking_number
        FROM orders
        WHERE order_id = %s
          AND customer_id = %s;
    """

    # Check order ID and customer ownership together to prevent IDOR.
    with psycopg.connect(
        DATABASE_URL,
        connect_timeout=5,
        row_factory=dict_row,
    ) as conn:
        row = conn.execute(sql, (order_id, customer_id)).fetchone()

    # Return the same result for missing and non-owned orders.
    if row is None:
        return None

    return OrderDetails.model_validate(dict(row))

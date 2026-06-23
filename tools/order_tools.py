"""
Order tools for the Retail AI Assistant.

Provides a LangChain-compatible tool for retrieving order details
from the CSV data source.
"""

from __future__ import annotations

import csv
import os
from datetime import date

from langchain_core.tools import tool

from models.schemas import (
    Order,
    OrderItem,
    OrderStatus,
    ToolResponse,
)

# ---------------------------------------------------------------------------
# Data loading
# ---------------------------------------------------------------------------

_DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
_ORDERS: list[Order] = []


def _load_orders() -> list[Order]:
    """Load orders from CSV into Pydantic models (cached after first call)."""
    global _ORDERS
    if _ORDERS:
        return _ORDERS

    csv_path = os.path.join(_DATA_DIR, "orders.csv")
    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            order_item = OrderItem(
                product_id=int(row["product_id"]),
                product_name=row["product_name"],
                quantity=int(row["quantity"]),
                unit_price=float(row["unit_price"]),
                size=row["size"],
                was_on_sale=row["was_on_sale"].strip().lower() == "true",
                was_clearance=row["was_clearance"].strip().lower() == "true",
            )

            order = Order(
                order_id=int(row["order_id"]),
                customer_name=row["customer_name"],
                customer_email=row["customer_email"],
                order_date=date.fromisoformat(row["order_date"]),
                status=OrderStatus(row["status"].strip().lower()),
                items=[order_item],
                total_amount=float(row["total_amount"]),
                shipping_address=row["shipping_address"],
            )
            _ORDERS.append(order)
    return _ORDERS



# Tools


@tool
def get_order(order_id: int) -> str:
    """Retrieve order details by order ID.

    Args:
        order_id: The unique order identifier.

    Returns:
        JSON string of the Order, or an error message if not found.
    """
    orders = _load_orders()

    for o in orders:
        if o.order_id == order_id:
            response = ToolResponse(
                success=True,
                message=f"Order {order_id} found.",
                data=o.model_dump(mode="json"),
            )
            return response.model_dump_json(indent=2)

    response = ToolResponse(
        success=False,
        message=f"Order not found. No order exists with ID {order_id}.",
        data=None,
    )
    return response.model_dump_json(indent=2)

"""
Return evaluation tools for the Retail AI Assistant.

Provides a LangChain-compatible tool that reads policy.txt, checks order
details, and produces a structured return-eligibility decision.
"""

from __future__ import annotations

import os
from datetime import date, timedelta

from langchain_core.tools import tool

from models.schemas import (
    Order,
    ReturnDecision,
    ReturnEvaluation,
    ToolResponse,
)
from tools.order_tools import _load_orders

# ---------------------------------------------------------------------------
# Policy loading
# ---------------------------------------------------------------------------

_DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")

_VENDOR_EXCEPTIONS: dict[str, dict] = {
    "glamour house": {
        "description": "Items over $350 have an extended 45-day return window.",
        "extended_window_threshold": 350.0,
        "extended_window_days": 45,
    },
    "modest mode": {
        "description": "All items are eligible for exchange only (no cash refund).",
        "exchange_only": True,
    },
    "free spirit co": {
        "description": "Clearance items from this vendor have NO exceptions.",
        "no_clearance_exception": True,
    },
}

DEFAULT_RETURN_WINDOW_DAYS = 30


def _load_policy() -> str:
    """Load the return policy text file."""
    policy_path = os.path.join(_DATA_DIR, "policy.txt")
    with open(policy_path, encoding="utf-8") as f:
        return f.read()


def _get_order_by_id(order_id: int) -> Order | None:
    """Look up an order by ID."""
    orders = _load_orders()
    for o in orders:
        if o.order_id == order_id:
            return o
    return None


# ---------------------------------------------------------------------------
# Tools
# ---------------------------------------------------------------------------

@tool
def evaluate_return(order_id: int) -> str:
    """Evaluate whether an order is eligible for return based on policy rules.

    Reads the return policy, checks the order date against the return window,
    inspects sale/clearance flags, applies vendor-specific exceptions, and
    returns a structured eligibility decision with detailed reasoning.

    Args:
        order_id: The unique order identifier to evaluate.

    Returns:
        JSON string of ReturnEvaluation with the decision and reasoning.
    """
    # Load policy (for audit trail — the logic below encodes the rules)
    _load_policy()

    order = _get_order_by_id(order_id)
    if order is None:
        response = ToolResponse(
            success=False,
            message=f"Order not found. No order exists with ID {order_id}.",
            data=None,
        )
        return response.model_dump_json(indent=2)

    today = date.today()
    days_since_purchase = (today - order.order_date).days

    reasons: list[str] = []
    policy_rules: list[str] = []
    decision = ReturnDecision.ELIGIBLE
    vendor_exception_msg: str | None = None

    # --- Rule 1: Order status must be "delivered" ---
    policy_rules.append("Rule 1: Order must be in 'delivered' status.")
    if order.status.value != "delivered":
        reasons.append(
            f"Order status is '{order.status.value}' — only delivered orders can be returned."
        )
        decision = ReturnDecision.INELIGIBLE

    # --- Rule 2: Clearance items are final sale ---
    clearance_found = any(item.was_clearance for item in order.items)
    policy_rules.append("Rule 2: Clearance items are final sale and not returnable.")
    if clearance_found:
        reasons.append("Order contains clearance item(s) — clearance is final sale.")
        decision = ReturnDecision.INELIGIBLE

    # --- Rule 3: Sale items follow standard return window ---
    sale_found = any(item.was_on_sale for item in order.items)
    policy_rules.append("Rule 3: Sale items follow the standard return window; refund at sale price.")
    if sale_found and decision == ReturnDecision.ELIGIBLE:
        reasons.append("Item was purchased on sale — eligible for return at the sale price paid.")

    # --- Rule 4: Vendor-specific exceptions ---
    # Determine the vendor from the first item (simplified; single-item orders in CSV)
    from tools.product_tools import _load_products

    vendor_name = ""
    product_id = order.items[0].product_id if order.items else None
    if product_id:
        products = _load_products()
        for p in products:
            if p.product_id == product_id:
                vendor_name = p.vendor
                break

    vendor_key = vendor_name.lower()
    return_window = DEFAULT_RETURN_WINDOW_DAYS

    if vendor_key in _VENDOR_EXCEPTIONS:
        exc = _VENDOR_EXCEPTIONS[vendor_key]
        policy_rules.append(f"Rule 4 (Vendor): {exc['description']}")

        # Extended window for Glamour House
        if "extended_window_threshold" in exc:
            threshold = exc["extended_window_threshold"]
            extended_days = exc["extended_window_days"]
            if order.total_amount > threshold:
                return_window = extended_days
                vendor_exception_msg = (
                    f"Glamour House: Order total ${order.total_amount:.2f} exceeds "
                    f"${threshold:.2f} — extended {extended_days}-day return window applies."
                )
                reasons.append(vendor_exception_msg)

        # Exchange-only for Modest Mode
        if exc.get("exchange_only") and decision == ReturnDecision.ELIGIBLE:
            vendor_exception_msg = "Modest Mode: Eligible for exchange only (no cash refund)."
            reasons.append(vendor_exception_msg)
            decision = ReturnDecision.EXCEPTION
    else:
        policy_rules.append(f"Rule 4 (Vendor): {vendor_name} — no special exceptions; standard policy applies.")

    # --- Rule 1 (continued): Return window check ---
    policy_rules.append(f"Return window: {return_window} days from order date.")
    if decision != ReturnDecision.INELIGIBLE:
        if days_since_purchase > return_window:
            reasons.append(
                f"Order is {days_since_purchase} days old — exceeds the "
                f"{return_window}-day return window."
            )
            decision = ReturnDecision.INELIGIBLE
        else:
            reasons.append(
                f"Order is {days_since_purchase} days old — within the "
                f"{return_window}-day return window."
            )

    # If still eligible and no specific reasons added, add a generic one
    if decision == ReturnDecision.ELIGIBLE and not any("within" in r for r in reasons):
        reasons.append("All policy checks passed — order is eligible for return.")

    evaluation = ReturnEvaluation(
        order_id=order_id,
        decision=decision,
        reasons=reasons,
        policy_rules_applied=policy_rules,
        days_since_purchase=days_since_purchase,
        return_window_days=return_window,
        vendor_exception=vendor_exception_msg,
        clearance_items_found=clearance_found,
        sale_items_found=sale_found,
    )

    response = ToolResponse(
        success=True,
        message=f"Return evaluation for order {order_id} completed.",
        data=evaluation.model_dump(),
    )
    return response.model_dump_json(indent=2)

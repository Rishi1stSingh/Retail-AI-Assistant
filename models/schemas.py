"""
Pydantic models for the Retail AI Assistant.

Defines structured schemas for products, orders, return evaluations,
search filters, and tool responses used throughout the system.
"""

from __future__ import annotations

from datetime import date, datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class OrderStatus(str, Enum):
    """Possible statuses for a customer order."""
    PENDING = "pending"
    SHIPPED = "shipped"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"
    RETURNED = "returned"


class ReturnDecision(str, Enum):
    """Possible outcomes of a return evaluation."""
    ELIGIBLE = "eligible"
    INELIGIBLE = "ineligible"
    EXCEPTION = "exception"


# ---------------------------------------------------------------------------
# Product schemas
# ---------------------------------------------------------------------------

class Product(BaseModel):
    """Represents a single product in the catalogue."""

    product_id: int = Field(..., description="Unique product identifier")
    name: str = Field(..., description="Product display name")
    description: str = Field("", description="Short product description")
    category: str = Field(..., description="Product category (e.g. Dresses, Tops)")
    vendor: str = Field(..., description="Vendor / brand name")
    price: float = Field(..., ge=0, description="Current retail price in USD")
    original_price: float = Field(..., ge=0, description="Original price before any discount")
    sizes_available: list[str] = Field(default_factory=list, description="List of sizes in stock")
    tags: list[str] = Field(default_factory=list, description="Descriptive tags (e.g. modest, evening, casual)")
    in_stock: bool = Field(True, description="Whether the product is currently in stock")
    on_sale: bool = Field(False, description="Whether the product is currently on sale")
    is_clearance: bool = Field(False, description="Whether the product is on clearance (final sale)")
    bestseller_score: float = Field(0.0, ge=0, le=10, description="Popularity score from 0 to 10")


class ProductSearchFilters(BaseModel):
    """Filters accepted by the search_products tool."""

    min_price: Optional[float] = Field(None, ge=0, description="Minimum price filter")
    max_price: Optional[float] = Field(None, ge=0, description="Maximum price filter")
    size: Optional[str] = Field(None, description="Required size (e.g. '8', 'M', 'L')")
    tags: Optional[list[str]] = Field(None, description="Tags to match (AND logic)")
    on_sale: Optional[bool] = Field(None, description="Filter for sale items only")
    is_clearance: Optional[bool] = Field(None, description="Filter for clearance items only")
    vendor: Optional[str] = Field(None, description="Vendor / brand name filter")
    category: Optional[str] = Field(None, description="Product category filter")
    in_stock: Optional[bool] = Field(None, description="Filter for in-stock items only")


class ProductSearchResult(BaseModel):
    """Structured result returned by search_products."""

    query_filters: ProductSearchFilters = Field(..., description="Filters that were applied")
    total_results: int = Field(..., ge=0, description="Number of matching products")
    products: list[Product] = Field(default_factory=list, description="List of matching products")


# ---------------------------------------------------------------------------
# Order schemas
# ---------------------------------------------------------------------------

class OrderItem(BaseModel):
    """A single line item within an order."""

    product_id: int = Field(..., description="Product identifier")
    product_name: str = Field(..., description="Product name at time of purchase")
    quantity: int = Field(1, ge=1, description="Quantity ordered")
    unit_price: float = Field(..., ge=0, description="Price per unit at time of purchase")
    size: str = Field(..., description="Size ordered")
    was_on_sale: bool = Field(False, description="Whether the item was on sale at purchase")
    was_clearance: bool = Field(False, description="Whether the item was clearance at purchase")


class Order(BaseModel):
    """Represents a customer order."""

    order_id: int = Field(..., description="Unique order identifier")
    customer_name: str = Field(..., description="Customer full name")
    customer_email: str = Field(..., description="Customer email address")
    order_date: date = Field(..., description="Date the order was placed")
    status: OrderStatus = Field(..., description="Current order status")
    items: list[OrderItem] = Field(default_factory=list, description="Line items in the order")
    total_amount: float = Field(..., ge=0, description="Total order amount in USD")
    shipping_address: str = Field("", description="Shipping address")


# ---------------------------------------------------------------------------
# Return evaluation schemas
# ---------------------------------------------------------------------------

class ReturnEvaluation(BaseModel):
    """Structured decision returned by the evaluate_return tool."""

    order_id: int = Field(..., description="Order being evaluated")
    decision: ReturnDecision = Field(..., description="Return eligibility decision")
    reasons: list[str] = Field(default_factory=list, description="List of reasons supporting the decision")
    policy_rules_applied: list[str] = Field(
        default_factory=list,
        description="Specific policy rules that were checked",
    )
    days_since_purchase: int = Field(..., ge=0, description="Number of days since the order was placed")
    return_window_days: int = Field(30, description="Allowed return window in days")
    vendor_exception: Optional[str] = Field(
        None, description="Any vendor-specific exception that was applied"
    )
    clearance_items_found: bool = Field(
        False, description="Whether any items in the order are clearance"
    )
    sale_items_found: bool = Field(
        False, description="Whether any items in the order were on sale"
    )


# ---------------------------------------------------------------------------
# Generic tool response wrapper
# ---------------------------------------------------------------------------

class ToolResponse(BaseModel):
    """Generic wrapper for tool outputs sent back to the agent."""

    success: bool = Field(..., description="Whether the tool call succeeded")
    message: str = Field("", description="Human-readable status message")
    data: Optional[dict] = Field(None, description="Payload (serialised model)")

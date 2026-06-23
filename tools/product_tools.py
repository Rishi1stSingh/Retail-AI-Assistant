"""
Product tools for the Retail AI Assistant.

Provides LangChain-compatible tools for searching and retrieving products
from the CSV catalogue.
"""

from __future__ import annotations

import csv
import os
from typing import Optional

from langchain_core.tools import tool

from models.schemas import (
    Product,
    ProductSearchFilters,
    ProductSearchResult,
    ToolResponse,
)

# ---------------------------------------------------------------------------
# Data loading
# ---------------------------------------------------------------------------

_DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
_PRODUCTS: list[Product] = []


def _load_products() -> list[Product]:
    """Load products from CSV into Pydantic models (cached after first call)."""
    global _PRODUCTS
    if _PRODUCTS:
        return _PRODUCTS

    csv_path = os.path.join(_DATA_DIR, "products.csv")
    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            product = Product(
                product_id=int(row["product_id"]),
                name=row["name"],
                description=row["description"],
                category=row["category"],
                vendor=row["vendor"],
                price=float(row["price"]),
                original_price=float(row["original_price"]),
                sizes_available=[s.strip() for s in row["sizes_available"].split(";") if s.strip()],
                tags=[t.strip() for t in row["tags"].split(";") if t.strip()],
                in_stock=row["in_stock"].strip().lower() == "true",
                on_sale=row["on_sale"].strip().lower() == "true",
                is_clearance=row["is_clearance"].strip().lower() == "true",
                bestseller_score=float(row["bestseller_score"]),
            )
            _PRODUCTS.append(product)
    return _PRODUCTS


# ---------------------------------------------------------------------------
# Tools
# ---------------------------------------------------------------------------

@tool
def search_products(
    min_price: Optional[float] = None,
    max_price: Optional[float] = None,
    size: Optional[str] = None,
    tags: Optional[list[str]] = None,
    on_sale: Optional[bool] = None,
    is_clearance: Optional[bool] = None,
    vendor: Optional[str] = None,
    category: Optional[str] = None,
    in_stock: Optional[bool] = None,
) -> str:
    """Search products using filters such as price range, size, tags, sale status, clearance status, vendor, category, and stock availability.

    Args:
        min_price: Minimum price filter.
        max_price: Maximum price filter.
        size: Required size (e.g. '8', 'M', 'L').
        tags: Tags to match — products must contain ALL specified tags.
        on_sale: If True, only return sale items.
        is_clearance: If True, only return clearance items.
        vendor: Vendor / brand name filter (case-insensitive partial match).
        category: Product category filter (case-insensitive partial match).
        in_stock: If True, only return in-stock items.

    Returns:
        JSON string of ProductSearchResult with matching products.
    """
    products = _load_products()

    filters = ProductSearchFilters(
        min_price=min_price,
        max_price=max_price,
        size=size,
        tags=tags,
        on_sale=on_sale,
        is_clearance=is_clearance,
        vendor=vendor,
        category=category,
        in_stock=in_stock,
    )

    results: list[Product] = []
    for p in products:
        # Price filters
        if filters.min_price is not None and p.price < filters.min_price:
            continue
        if filters.max_price is not None and p.price > filters.max_price:
            continue

        # Size filter
        if filters.size is not None and filters.size not in p.sizes_available:
            continue

        # Tag filters (AND logic)
        if filters.tags:
            product_tags_lower = [t.lower() for t in p.tags]
            if not all(tag.lower() in product_tags_lower for tag in filters.tags):
                continue

        # Sale filter
        if filters.on_sale is not None and p.on_sale != filters.on_sale:
            continue

        # Clearance filter
        if filters.is_clearance is not None and p.is_clearance != filters.is_clearance:
            continue

        # Vendor filter (case-insensitive partial match)
        if filters.vendor is not None and filters.vendor.lower() not in p.vendor.lower():
            continue

        # Category filter (case-insensitive partial match)
        if filters.category is not None and filters.category.lower() not in p.category.lower():
            continue

        # Stock filter
        if filters.in_stock is not None and p.in_stock != filters.in_stock:
            continue

        results.append(p)

    # Sort by bestseller_score descending
    results.sort(key=lambda x: x.bestseller_score, reverse=True)

    search_result = ProductSearchResult(
        query_filters=filters,
        total_results=len(results),
        products=results,
    )
    return search_result.model_dump_json(indent=2)


@tool
def get_product(product_id: int) -> str:
    """Retrieve complete product information by product ID.

    Args:
        product_id: The unique product identifier.

    Returns:
        JSON string of the Product, or an error message if not found.
    """
    products = _load_products()

    for p in products:
        if p.product_id == product_id:
            response = ToolResponse(
                success=True,
                message=f"Product {product_id} found.",
                data=p.model_dump(),
            )
            return response.model_dump_json(indent=2)

    response = ToolResponse(
        success=False,
        message=f"Product not found. No product exists with ID {product_id}.",
        data=None,
    )
    return response.model_dump_json(indent=2)

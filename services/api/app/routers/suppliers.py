"""
HealthCore — Supplier Management Router.

FastAPI endpoints for managing the supplier directory.
Uses TinyDB for persistence and Pydantic for validation.

Caching notes (see CACHING_REPORT.md):
    - GET /suppliers — cached 120s TTL per unique filter combination;
      invalidated on any create, update, or delete.
    - GET /suppliers/{id} — NOT cached (single-record read, cheap).
"""

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from tinydb import Query as TQuery

from app.cache import TTLCache
from app.database import suppliers_table, is_empty, SupplierQuery
from app.models.suppliers import (
    VALID_CATEGORIES,
    VALID_STATUSES,
    SupplierCategory,
    SupplierCreate,
    SupplierDocument,
    SupplierResponse,
    RateUpdate,
    StatusUpdate,
)

router = APIRouter(prefix="/suppliers", tags=["suppliers"])

# ── Cache for supplier list ────────────────────────────────────────────────
# TTL: 120 seconds — supplier data changes infrequently (rate/status updates
# a few times per day). The 2-minute staleness window is acceptable because
# procurement decisions are made on operational timeframes, not real-time.
# Invalidation: on any create, update (rate or status), or delete.
SUPPLIER_LIST_CACHE = TTLCache[list](default_ttl_seconds=120)
SUPPLIER_CACHE_PREFIX = "suppliers:list:"


# ── Helpers ──


def _doc_to_response(doc_id: int, doc: dict) -> SupplierResponse:
    """Convert a TinyDB document dict to a SupplierResponse."""
    return SupplierResponse(
        id=doc_id,
        name=doc.get("name", ""),
        country=doc.get("country", ""),
        categories=doc.get("categories", []),
        rate=doc.get("rate", 0.0),
        status=doc.get("status", ""),
        updated_at=doc.get("updated_at", ""),
    )


def _get_supplier_or_404(doc_id: int) -> tuple[int, dict]:
    """
    Retrieve a supplier by TinyDB doc_id.
    Returns (doc_id, document_dict) or raises 404.
    """
    doc = suppliers_table.get(doc_id=doc_id)
    if doc is None:
        raise HTTPException(
            status_code=404,
            detail=f"Supplier with ID '{doc_id}' not found.",
        )
    return doc_id, doc


# ── Endpoints ──


@router.post("", response_model=SupplierResponse, status_code=201)
async def create_supplier(data: SupplierCreate):
    """
    Register a new supplier.

    Validates input via Pydantic, creates the document, and returns
    the created supplier with its TinyDB-assigned ID.
    """
    doc = SupplierDocument.from_create(data)
    try:
        doc_id = suppliers_table.insert(doc.model_dump())
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Could not save the supplier. Please try again.",
        )

    # Invalidate all supplier list caches — the new supplier may match
    # any existing filter combination.
    SUPPLIER_LIST_CACHE.delete_by_pattern(f"{SUPPLIER_CACHE_PREFIX}*")

    return _doc_to_response(doc_id, doc.model_dump())


@router.get("", response_model=list[SupplierResponse])
async def list_suppliers(
    country: Optional[str] = Query(None, description="Filter by country (US or UK)"),
    category: Optional[str] = Query(None, description="Filter by product category"),
):
    """
    List all suppliers, optionally filtered by country and/or category.

    Results are cached per unique (country, category) filter combination
    for 120 seconds. Cache is invalidated on any supplier create/update/delete.
    """
    # Build the cache key from the filter params (None → "all")
    cache_key = f"{SUPPLIER_CACHE_PREFIX}c={category or 'all'}_co={country or 'all'}"

    # Check cache first
    cached = SUPPLIER_LIST_CACHE.get(cache_key)
    if cached is not None:
        return cached

    # Validate filters
    if country is not None:
        if country not in ("US", "UK"):
            raise HTTPException(
                status_code=400,
                detail="Country filter must be 'US' or 'UK'.",
            )

    if category is not None:
        if category not in VALID_CATEGORIES:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid category '{category}'. Valid: {', '.join(VALID_CATEGORIES)}",
            )

    # Build query dynamically
    query_parts = []
    if country is not None:
        query_parts.append(SupplierQuery.country == country)
    if category is not None:
        query_parts.append(SupplierQuery.categories.any([category]))

    # Apply filters
    try:
        if query_parts:
            combined = query_parts[0]
            for part in query_parts[1:]:
                combined = combined & part
            results = suppliers_table.search(combined)
        else:
            results = suppliers_table.all()
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Could not retrieve the supplier list. Please try again.",
        )

    response = [_doc_to_response(doc.doc_id, doc) for doc in results]

    # Store in cache
    SUPPLIER_LIST_CACHE.set(cache_key, response)
    return response


@router.get("/{supplier_id}", response_model=SupplierResponse)
async def get_supplier(supplier_id: int):
    """
    Return the detail of a supplier by its TinyDB document ID.
    """
    _, doc = _get_supplier_or_404(supplier_id)
    return _doc_to_response(supplier_id, doc)


@router.patch("/{supplier_id}/rate", response_model=SupplierResponse)
async def update_supplier_rate(supplier_id: int, data: RateUpdate):
    """
    Update a supplier's contracted rate.

    Automatically records the updated_at timestamp.
    Rejects zero or negative values.
    """
    _, doc = _get_supplier_or_404(supplier_id)

    now = datetime.now(timezone.utc).isoformat()
    try:
        suppliers_table.update(
            {"rate": data.rate, "updated_at": now},
            doc_ids=[supplier_id],
        )
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Could not update the supplier rate. Please try again.",
        )

    _, updated_doc = _get_supplier_or_404(supplier_id)

    # Invalidate supplier list cache — rate change affects the list data
    SUPPLIER_LIST_CACHE.delete_by_pattern(f"{SUPPLIER_CACHE_PREFIX}*")

    return _doc_to_response(supplier_id, updated_doc)


@router.patch("/{supplier_id}/status", response_model=SupplierResponse)
async def update_supplier_status(supplier_id: int, data: StatusUpdate):
    """
    Activate or suspend a supplier.

    Accepts only 'active' or 'suspended' as valid status values.
    """
    _, doc = _get_supplier_or_404(supplier_id)

    now = datetime.now(timezone.utc).isoformat()
    try:
        suppliers_table.update(
            {"status": data.status.value, "updated_at": now},
            doc_ids=[supplier_id],
        )
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Could not update the supplier status. Please try again.",
        )

    _, updated_doc = _get_supplier_or_404(supplier_id)

    # Invalidate supplier list cache — status change affects the list data
    SUPPLIER_LIST_CACHE.delete_by_pattern(f"{SUPPLIER_CACHE_PREFIX}*")

    return _doc_to_response(supplier_id, updated_doc)


@router.delete("/{supplier_id}", status_code=204)
async def delete_supplier(supplier_id: int):
    """
    Remove a supplier from the directory.

    Returns 204 on success, 404 if the supplier does not exist.
    """
    # Verify exists
    _get_supplier_or_404(supplier_id)

    try:
        suppliers_table.remove(doc_ids=[supplier_id])
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Could not remove the supplier. Please try again.",
        )

    # Invalidate supplier list cache — removal affects the list data
    SUPPLIER_LIST_CACHE.delete_by_pattern(f"{SUPPLIER_CACHE_PREFIX}*")

    return None
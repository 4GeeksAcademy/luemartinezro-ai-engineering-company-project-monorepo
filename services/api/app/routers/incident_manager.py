"""
HealthCore Central API — Incident Management Router.

Endpoints for creating, querying, updating, and aggregating incidents.
Complements the existing analysis endpoints in ``routers/incidents.py``.

All endpoints validate input and return appropriate error responses.
Stack traces are never exposed to the client.

Caching notes (see CACHING_REPORT.md):
    - GET /api/incidents/summary  — cached 60s TTL, invalidated on write
    - GET /api/incidents          — NOT cached (filter-dependent, may vary)
    - GET /api/incidents/{id}     — NOT cached (single-record read, cheap)
"""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, Query
from fastapi import status as http_status

from app.cache import TTLCache
from app.db.incidents import (
    check_idempotent,
    get_incident,
    get_summary,
    insert_incident,
    list_incidents,
    update_incident_status as db_update_status,
)
from app.models.incident import (
    IncidentCreate,
    IncidentResponse,
    IncidentStatusUpdate,
    IncidentSummary,
)

from healthcore.validation import (
    validate_incident_fields,
    validate_status_transition,
)

router = APIRouter(prefix="/api/incidents", tags=["incidents"])

# ── Cache for summary endpoint ─────────────────────────────────────────────
# TTL: 60 seconds — incidents are recorded by staff and change frequency
# is moderate (tens per day). 60s staleness is acceptable because the
# summary is an operational overview, not a real-time dashboard.
# Invalidation: cleared on every POST (new incident) or PATCH (status change).
INCIDENT_SUMMARY_CACHE = TTLCache[dict](default_ttl_seconds=60)
INCIDENT_SUMMARY_CACHE_KEY = "incidents:summary"


# ── POST /api/incidents — Create ───────────────────────────────────────────


@router.post("", response_model=IncidentResponse, status_code=http_status.HTTP_201_CREATED)
async def create_incident(body: IncidentCreate):
    """
    Create a new incident.

    Validates all required fields. Returns 201 with the created incident
    on success, or 400 with field-level error details on validation failure.
    """
    # Validate fields using shared logic (returns dict of field → error)
    field_errors = validate_incident_fields(
        title=body.title,
        description=body.description,
        category=body.category.value if hasattr(body.category, "value") else body.category,
        origin=body.origin.value if hasattr(body.origin, "value") else body.origin,
        branch=body.branch.value if hasattr(body.branch, "value") else body.branch,
    )

    if field_errors:
        details = [
            {"field": field, "message": message}
            for field, message in field_errors.items()
        ]
        raise HTTPException(
            status_code=http_status.HTTP_400_BAD_REQUEST,
            detail=details,
        )

    now = datetime.now(timezone.utc).isoformat()

    doc = {
        "title": body.title.strip(),
        "description": body.description.strip(),
        "category": body.category.value,
        "status": "open",  # always starts as open
        "origin": body.origin.value,
        "branch": body.branch.value,
        "created_at": now,
        "updated_at": now,
    }

    inserted = insert_incident(doc)

    # Invalidate the summary cache — new incident affects the counts
    INCIDENT_SUMMARY_CACHE.delete(INCIDENT_SUMMARY_CACHE_KEY)

    return _document_to_response(inserted)


# ── GET /api/incidents — List (with filters) ───────────────────────────────


@router.get("", response_model=list[IncidentResponse])
async def list_incidents_route(
    status: str | None = Query(None, description="Filter by status"),
    origin: str | None = Query(None, description="Filter by origin"),
    branch: str | None = Query(None, description="Filter by branch"),
    category: str | None = Query(None, description="Filter by category"),
):
    """
    Return all incidents, optionally filtered.

    Filters are AND-ed together. Returns an empty list when the database
    is empty or no incidents match the filters — never an error.
    """
    results = list_incidents(
        status=status,
        origin=origin,
        branch=branch,
        category=category,
    )
    return [_document_to_response(doc) for doc in results]


# ── GET /api/incidents/{id} — Detail ────────────────────────────────────────


# ── GET /api/incidents/summary — Aggregated metrics ────────────────────────
# IMPORTANT: This MUST come before /{incident_id} so FastAPI doesn't catch
# "summary" as an incident_id.


@router.get("/summary", response_model=IncidentSummary)
async def get_incidents_summary():
    """
    Return aggregated incident metrics.

    Cached for 60 seconds (TTL). The cache is invalidated on any incident
    creation or status change, so the staleness window is bounded by the
    time between the last write and the next read that lands after expiry.
    """
    # Check cache first
    cached = INCIDENT_SUMMARY_CACHE.get(INCIDENT_SUMMARY_CACHE_KEY)
    if cached is not None:
        return IncidentSummary(**cached)

    # Cache miss — compute and store
    data = get_summary()
    result = IncidentSummary(
        by_status=data["by_status"],
        by_category=data["by_category"],
        by_origin=data["by_origin"],
        by_branch=data["by_branch"],
    )

    INCIDENT_SUMMARY_CACHE.set(INCIDENT_SUMMARY_CACHE_KEY, result.model_dump())
    return result


# ── GET /api/incidents/{id} — Detail ────────────────────────────────────────


@router.get("/{incident_id}", response_model=IncidentResponse)
async def get_incident_route(incident_id: str):
    """
    Return a single incident by its id.

    Returns 404 if the incident does not exist.
    """
    doc = get_incident(incident_id)
    if doc is None:
        raise HTTPException(
            status_code=http_status.HTTP_404_NOT_FOUND,
            detail=f"Incident '{incident_id}' not found.",
        )
    return _document_to_response(doc)


# ── PATCH /api/incidents/{id}/status — Update status ────────────────────────


@router.patch("/{incident_id}/status", response_model=IncidentResponse)
async def update_incident_status_route(incident_id: str, body: IncidentStatusUpdate):
    """
    Update the lifecycle status of an incident.

    Validates the transition against the allowed lifecycle:
        open → in_progress | discarded
        in_progress → resolved | discarded
        resolved/discarded → (final, no transitions)

    Returns 400 if the transition is invalid, 404 if not found.
    """
    current = get_incident(incident_id)
    if current is None:
        raise HTTPException(
            status_code=http_status.HTTP_404_NOT_FOUND,
            detail=f"Incident '{incident_id}' not found.",
        )

    new_status = body.status.value
    current_status = current["status"]

    error = validate_status_transition(current_status, new_status)
    if error:
        raise HTTPException(
            status_code=http_status.HTTP_400_BAD_REQUEST,
            detail=[{"field": "status", "message": error}],
        )

    updated = db_update_status(incident_id, new_status)

    # Invalidate the summary cache — status change affects the counts
    INCIDENT_SUMMARY_CACHE.delete(INCIDENT_SUMMARY_CACHE_KEY)

    return _document_to_response(updated)


# ── Helper ─────────────────────────────────────────────────────────────────


def _document_to_response(doc: dict) -> dict:
    """Convert a TinyDB document dict into a response dict."""
    return {
        "id": doc.get("id", ""),
        "title": doc.get("title", ""),
        "description": doc.get("description", ""),
        "category": doc.get("category", ""),
        "status": doc.get("status", ""),
        "origin": doc.get("origin", ""),
        "branch": doc.get("branch", ""),
        "created_at": doc.get("created_at", ""),
        "updated_at": doc.get("updated_at", ""),
    }
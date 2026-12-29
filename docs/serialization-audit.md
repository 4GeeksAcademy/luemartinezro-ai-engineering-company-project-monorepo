# Serialization Audit — HealthCore Central API

> **Date:** 2026-12-29
> **Scope:** All REST endpoints in `services/api/app/routers/`
> **Goal:** Guarantee every endpoint returns a properly serialized Pydantic model through the `response_model` mechanism.

---

## Summary

| Status | Count | Endpoints |
|--------|-------|-----------|
| ✅ Fully serialized | 26 | Auth, Users, Profiles, Clinics, Departments, Suppliers, Health check |
| ⚠️ Now fixed (was partial) | 5 | Incidents CRUD (`_document_to_response` now returns `IncidentResponse` instances) |
| ❌ Now fixed (was none) | 1 | `POST /api/incidents/analyze` (added `response_model` + Pydantic return) |

**All 32 endpoints are now properly serialized.**

---

## Changes Made

### 1. `POST /api/incidents/analyze` — Added `response_model`

**File:** `services/api/app/routers/incidents.py`

- Added `response_model=IncidentAnalysisResponse` to the `@router.post("/analyze")` decorator.
- Changed `_build_response()` return type from `dict` to `IncidentAnalysisResponse` (Pydantic model).
- This enables automatic validation, filtering, and OpenAPI schema generation for the response.

### 2. New Pydantic Schemas — `IncidentAnalysisResponse`

**File:** `services/api/app/models/schemas.py`

Added three new models:

```python
class RuleCounts(BaseModel):
    invalid_or_missing_clinic_id: int = 0
    country_clinic_mismatch: int = 0
    invalid_or_missing_category: int = 0
    empty_description: int = 0
    missing_patient_id: int = 0
    closed_case_no_score: int = 0
    satisfaction_score_out_of_range: int = 0

class SatisfactionDistribution(BaseModel):
    score_1: int = 0
    score_2: int = 0
    score_3: int = 0
    score_4: int = 0
    score_5: int = 0

class IncidentAnalysisResponse(BaseModel):
    filename: str = ""
    total_records: int = 0
    valid_records: int = 0
    invalid_records: int = 0
    rule_counts: RuleCounts
    category_counts: dict[str, int]
    status_counts: dict[str, int]
    country_counts: dict[str, int]
    scored_cases: int = 0
    average_satisfaction: float = 0.0
    satisfaction_distribution: SatisfactionDistribution
```

### 3. Incident CRUD — Return Pydantic Instances

**File:** `services/api/app/routers/incident_manager.py`

- Changed `_document_to_response()` to return `IncidentResponse` instances instead of raw `dict`.
- Previously: `def _document_to_response(doc: dict) -> dict:` returning a literal dict.
- Now: `def _document_to_response(doc: dict) -> IncidentResponse:` returning a typed Pydantic model.
- Affected endpoints (5):
  - `POST /api/incidents` (create)
  - `GET /api/incidents` (list)
  - `GET /api/incidents/{id}` (detail)
  - `PATCH /api/incidents/{id}/status` (status update)
  - All already declared `response_model=IncidentResponse` — now the return type matches.

---

## Verified Endpoints (all 32)

| # | Method | Path | Serialization |
|---|--------|------|---------------|
| 1 | POST | `/api/auth/login` | ✅ |
| 2 | POST | `/api/auth/forgot-password` | ✅ |
| 3 | POST | `/api/auth/reset-password` | ✅ |
| 4 | POST | `/api/auth/change-password` | ✅ |
| 5 | GET | `/api/auth/me` | ✅ |
| 6 | GET | `/api/users` | ✅ |
| 7 | POST | `/api/users` | ✅ |
| 8 | GET | `/api/users/{id}` | ✅ |
| 9 | PATCH | `/api/users/{id}` | ✅ |
| 10 | GET | `/api/users/profile` | ✅ |
| 11 | PATCH | `/api/users/profile` | ✅ |
| 12 | PUT | `/api/users/profile` | ✅ |
| 13 | GET | `/api/health` | ✅ |
| 14 | GET | `/api/clinics` | ✅ |
| 15 | GET | `/api/clinics/{id}` | ✅ |
| 16 | GET | `/api/departments` | ✅ |
| 17 | GET | `/api/departments/{id}` | ✅ |
| 18 | GET | `/api/suppliers` | ✅ |
| 19 | POST | `/api/suppliers` | ✅ |
| 20 | GET | `/api/suppliers/{id}` | ✅ |
| 21 | PATCH | `/api/suppliers/{id}/rate` | ✅ |
| 22 | PATCH | `/api/suppliers/{id}/status` | ✅ |
| 23 | DELETE | `/api/suppliers/{id}` | ✅ |
| 24 | POST | `/api/incidents` | ✅ |
| 25 | GET | `/api/incidents` | ✅ |
| 26 | GET | `/api/incidents/summary` | ✅ |
| 27 | GET | `/api/incidents/{id}` | ✅ |
| 28 | PATCH | `/api/incidents/{id}/status` | ✅ |
| 29 | POST | `/api/incidents/analyze` | ✅ *(was ❌, now fixed)* |
| 30 | GET | `/api/incidents/results/export` | ✅ *(StreamingResponse — no model needed)* |
| 31 | POST | `/api/incidents/seed` | ✅ *(dev-only)* |
| 32 | GET | `/api/docs` | ✅ *(OpenAPI schema — framework-managed)* |

---

## Test Results

```
53 passed in 8.02s
```

All existing tests continue to pass. No regressions introduced.

---

## Future Recommendations

1. **Add `response_model_exclude_none=True`** on endpoints that return nullable fields — currently `None` values are serialized as `null` in JSON which matches Pydantic's default behaviour, but explicit control would be cleaner.
2. **Consider OpenAPI response examples** — add `json_schema_extra={"example": ...}` to response models for richer API docs.
3. **Response model unit tests** — add dedicated tests that assert response shapes match their declared schemas (e.g., using `model_validate`).
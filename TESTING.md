# Testing Guide — HealthCore Central API

> **Document:** TESTING.md  
> **Purpose:** Explain how to run each test suite, what each covers, and why specific cases were chosen.  
> **Ticket:** AUTH-088 (auth), API-042 (backoffice), FE-019 (frontend utilities)

---

## Preparación inicial (Codespace nuevo)

Si abriste este repositorio en un Codespace por primera vez, **no asumas que las herramientas están instaladas**. Sigue estos pasos antes de ejecutar cualquier test.

### 1. Verifica las herramientas necesarias

```bash
# Python 3.14+
python3 --version

# uv (gestor de paquetes Python)
uv --version

# Node.js 20+
node --version

# npm
npm --version
```

Si alguna falta, instálala antes de continuar:

```bash
# uv (Linux/Mac)
curl -LsSf https://astral.sh/uv/install.sh | sh
source "$HOME/.local/bin/env"

# Node.js (vía nvm, recomendado)
curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.40.1/install.sh | bash
source "$HOME/.bashrc"
nvm install 20
```

### 2. Instala dependencias del backend (Python / FastAPI)

Desde la **raíz del repositorio**:

```bash
# Sincroniza el workspace de uv (instala el paquete api + dev dependencies)
uv sync
```

Esto instala:
- El paquete `api` (FastAPI, TinyDB, JWT, bcrypt, etc.)
- Las dependencias de desarrollo (`pytest`, `pytest-cov`, `httpx`)

> **¿Por qué `uv sync` desde la raíz?**  
> El monorepo usa un workspace `uv` con `pyproject.toml` raíz y `services/api/` como miembro.  
> Las dependencias de desarrollo (`dev`) están declaradas en el `pyproject.toml` raíz.  
> `uv sync` desde la raíz instala todo en un solo paso.

### 3. Instala dependencias del frontend (TypeScript / Jest)

```bash
cd uis/backoffice
npm install
cd ../..
```

Esto instala Jest, ts-jest, TypeScript y las type definitions necesarias.

---

## How to Run

All commands are run from the **repository root** (`/workspaces/luemartinezro-ai-engineering-company-project-monorepo`) unless noted otherwise.

### Python / FastAPI tests (auth + backoffice)

```bash
# Run all API tests
uv run pytest services/api/tests/ -v

# Run with coverage for the auth module
uv run pytest services/api/tests/ --cov=app.modules.auth --cov=app.modules.users --cov=app.modules.profiles -v

# Run all API tests with full coverage report
uv run pytest services/api/tests/ --cov=app --cov-report=term-missing -v
```

> **Nota:** Los tests de la API usan TinyDB en memoria (`MemoryStorage`), no requieren que el servidor FastAPI esté corriendo ni necesitan variables de entorno especiales. Los valores por defecto de `settings.py` (como `JWT_SECRET_KEY`) son suficientes.

### TypeScript / Jest tests (frontend)

```bash
# Run all frontend utility tests
cd uis/backoffice && npx jest --coverage
```

---

## Test Suites

### 1. Auth Endpoints (`tests/auth/`)

**Ticket:** AUTH-088  
**Coverage target:** ≥ 70% on `app.modules.auth`

Five auth endpoints, each tested with **at least one happy-path, one edge-case, and one failure-mode test**.

#### `POST /auth/login`

| Test | Type | What it asserts |
|------|------|-----------------|
| `test_login_success` | Happy | Valid email + password returns a JWT token |
| `test_login_inactive_user` | Edge | Inactive user account is rejected |
| `test_login_invalid_password` | Failure | Wrong password returns 401 |
| `test_login_nonexistent_email` | Failure | Email not registered returns 401 |
| `test_login_empty_password` | Edge | Empty password string is rejected |

**Why these cases:** Login is the primary auth entry point. Inactive users and nonexistent emails are real-world scenarios that must be handled differently — inactive users must never authenticate, and nonexistent emails must not reveal whether the account exists.

#### `GET /auth/me`

| Test | Type | What it asserts |
|------|------|-----------------|
| `test_auth_me_authenticated` | Happy | Valid token returns user email, role, and profile |
| `test_auth_me_missing_profile` | Edge | User without a profile still returns successfully |
| `test_auth_me_no_token` | Failure | Missing Bearer token returns 401 |
| `test_auth_me_invalid_token` | Failure | Malformed token returns 401 |
| `test_auth_me_expired_token` | Failure | Expired token returns 401 |

**Why these cases:** `/auth/me` is the protected endpoint that backs every "current user" lookup in the frontend. Edge: the auto-creation of empty profiles must not break the response shape. Failure: token validation is critical to prevent unauthorised access to user data.

#### `POST /auth/forgot-password`

| Test | Type | What it asserts |
|------|------|-----------------|
| `test_forgot_password_known_email` | Happy | Known email triggers token creation and returns 200 |
| `test_forgot_password_unknown_email` | Edge | Unknown email returns 200 (prevents enumeration) |
| `test_forgot_password_invalid_email` | Failure | Malformed email string returns 422 |

**Why these cases:** The "always return 200" behaviour for unknown emails is a deliberate security design (prevents user enumeration). Both known and unknown cases must be tested to confirm the behaviour is indistinguishable.

#### `POST /auth/reset-password`

| Test | Type | What it asserts |
|------|------|-----------------|
| `test_reset_password_valid_token` | Happy | Valid token updates the password |
| `test_reset_password_token_reuse` | Edge | Same token cannot be used twice |
| `test_reset_password_expired_token` | Failure | Expired token is rejected |
| `test_reset_password_invalid_token` | Failure | Random token string is rejected |
| `test_reset_password_short_new_password` | Edge | Password shorter than 6 chars is rejected |

**Why these cases:** Token reuse is explicitly forbidden by the spec. The reset flow is the only way to regain access — broken reset logic means locked-out users.

#### `POST /auth/change-password`

| Test | Type | What it asserts |
|------|------|-----------------|
| `test_change_password_success` | Happy | Correct current + new password updates the password |
| `test_change_password_wrong_current` | Failure | Wrong current password is rejected |
| `test_change_password_short_new` | Edge | New password under 6 chars is rejected |

**Why these cases:** Change-password requires authentication AND knowledge of the current password — testing both success and wrong-current ensures the two-factor verification works.

---

### 2. Backoffice Endpoints (`tests/backoffice/`)

**Ticket:** API-042  
**Coverage target:** ≥ 60% on tested modules

Two endpoint groups: **suppliers** and **incidents**.

#### Suppliers (`test_suppliers.py`)

| Test | Type | What it asserts |
|------|------|-----------------|
| `test_create_supplier` | Happy | Valid supplier data creates a record with 201 |
| `test_create_supplier_invalid_country` | Failure | Country other than US/UK returns 422 |
| `test_create_supplier_zero_rate` | Edge | Rate of 0 returns 422 |
| `test_create_supplier_empty_name` | Edge | Name too short (1 char) returns 422 |
| `test_list_all_suppliers` | Happy | GET returns list |
| `test_filter_by_country` | Edge | Country filter returns only matching suppliers |
| `test_filter_invalid_country` | Failure | Invalid country filter returns 400 |
| `test_get_supplier_by_id` | Happy | Existing supplier returns 200 |
| `test_get_supplier_not_found` | Failure | Non-existent ID returns 404 |
| `test_update_rate_valid` | Happy | Valid rate update succeeds |
| `test_update_rate_negative` | Failure | Negative rate returns 422 |
| `test_update_rate_not_found` | Failure | Non-existent supplier returns 404 |
| `test_toggle_status` | Happy | Status change to suspended works |
| `test_invalid_status_value` | Failure | Invalid status value returns 422 |
| `test_delete_supplier` | Happy | Delete returns 204, then GET returns 404 |
| `test_delete_supplier_not_found` | Failure | Delete on missing ID returns 404 |

**Why these cases:** Suppliers CRUD has multiple validation rules. Testing zero/negative rate, invalid country codes, name length, and 404 scenarios ensures the Pydantic validators and business logic are working correctly.

#### Incidents (`test_incidents.py`)

| Test | Type | What it asserts |
|------|------|-----------------|
| `test_create_incident_valid` | Happy | Valid incident returns 201 with proper fields |
| `test_create_incident_empty_title` | Edge | Empty title returns 422 (Pydantic min_length) |
| `test_create_incident_invalid_category` | Failure | Invalid category returns 422 |
| `test_create_incident_empty_description` | Edge | Empty description returns 422 (Pydantic min_length) |
| `test_list_incidents` | Happy | GET returns list (possibly empty) |
| `test_list_incidents_empty` | Edge | Empty DB returns empty list |
| `test_filter_by_status` | Edge | Filter by status returns matching incidents |
| `test_filter_by_category_no_match` | Edge | Filter with no matches returns empty list |
| `test_get_incident_by_id` | Happy | Existing incident returns 200 |
| `test_get_incident_not_found` | Failure | Non-existent ID returns 404 |
| `test_update_status_open_to_in_progress` | Happy | open → in_progress succeeds |
| `test_update_status_in_progress_to_resolved` | Happy | in_progress → resolved succeeds |
| `test_update_status_invalid_transition` | Failure | open → resolved (skip in_progress) returns 400 |
| `test_update_status_from_resolved` | Edge | resolved is final state — no transitions allowed |
| `test_update_status_not_found` | Failure | Non-existent incident returns 404 |
| `test_summary_with_incidents` | Happy | Summary returns aggregated counts |
| `test_summary_empty_db` | Edge | Empty DB returns all zeros, not errors |

**Why these cases:** Incident lifecycle transitions are the core business logic. Invalid transitions (especially from final states) must be rejected. Summary endpoint aggregates data across all incidents — testing it validates the data model and aggregation logic.

---

### 3. Frontend Utility Functions (`uis/backoffice/__tests__/`)

**Ticket:** FE-019

Three utility functions from `src/utils/`:

| Function | Source | What it does |
|----------|--------|-------------|
| `validateClaim` | `src/utils/validations.ts` | Validates a claim object against business rules |
| `calculateDenialRate` | `src/utils/transformations.ts` | Calculates denial rate from an array of claims |
| `findClaimById` | `src/utils/search.ts` | Finds a claim by ID using linear search |

#### `validateClaim`

| Test | Type | What it asserts |
|------|------|-----------------|
| `valid claim passes` | Happy | All fields correct → `valid: true` |
| `rejects zero claimAmount` | Failure | claimAmount = 0 → error |
| `rejects negative claimAmount` | Failure | claimAmount < 0 → error |
| `rejects future submissionDate` | Edge | Future date → error |
| `rejects unknown locationId` | Failure | locationId not in known list → error |
| `rejects denied claim missing denialReason` | Failure | Status denied but no reason → error |
| `accepts denied claim with valid denialReason` | Happy | Denied + reason → `valid: true` |
| `rejects malformed patientId` | Failure | Wrong pattern → error |
| `rejects lowercase patientId prefix` | Edge | `hc-` instead of `HC-` → error |

#### `calculateDenialRate`

| Test | Type | What it asserts |
|------|------|-----------------|
| `returns 0 when no claims are denied` | Happy | 0/3 denied → 0% |
| `returns 50 when half are denied` | Happy | 2/4 denied → 50% |
| `returns 100 when all are denied` | Happy | 2/2 denied → 100% |
| `rounds to 2 decimal places` | Edge | 1/3 denied → 33.33% |
| `throws on empty claims array` | Failure | Empty array throws error |

#### `findClaimById`

| Test | Type | What it asserts |
|------|------|-----------------|
| `finds existing claim in middle` | Happy | Matching ID returns claim |
| `finds claim at beginning` | Happy | First element match |
| `finds claim at end` | Happy | Last element match |
| `returns null for missing ID` | Failure | Non-matching ID returns null |
| `returns null for empty array` | Edge | Empty array returns null |
| `is case-sensitive` | Edge | Lowercase query returns null |
| `handles duplicates (returns first)` | Edge | First match returned for duplicate IDs |

**Why these cases:** These are the most commonly used utility functions across the frontend. Validating patient data, calculating financial metrics, and searching records are core user-facing operations — bugs here silently corrupt business data or break the UI.

---

## Coverage Results

### AUTH-088 (Auth endpoints)

```
Module                              Coverage
app.modules.auth.router             100%
app.modules.auth.service             98%
app.modules.auth.repository          97%
app.modules.auth.schemas            100%
app.modules.auth.email               48%*
app.core.security                    92%
app.modules.users.service            73%
app.modules.users.repository         72%
app.modules.users.schemas           100%
app.modules.users.router             40%*
app.modules.profiles.service         46%*
app.modules.profiles.repository      61%
app.modules.profiles.schemas        100%
```

> * `email.py` — untested because it calls a real Resend SMTP client (integration-level only).
> * `users/router.py`, `profiles/service.py` — lower coverage because they are CRUD wrappers not exercised by auth-only tests. The auth tests verify the critical login/me/reset/change flow end-to-end.

### API-042 Backoffice Endpoints

```
Module                          Coverage
app.routers.suppliers            81%
app.routers.incident_manager     96%
app.db.incidents                 82%
app.models.suppliers             95%
app.models.incident             100%
```

### FE-019 Frontend Utilities

```
Function              Tests    Pass/Fail
validateClaim          9        9/9
calculateDenialRate   5        5/5
findClaimById         7        7/7
```

All **21** Jest tests pass. See `uis/backoffice/__tests__/` for test cases.

---

## Bug Fixes Discovered During Testing

*(Any bugs found in existing code while writing tests will be documented here with the fix applied.)*

| Bug | File | Fix | Ticket |
|-----|------|-----|--------|
| — | — | — | — |
# HealthCore Central API

> **Path:** `services/api/`  
> HealthCore centralized API, built with FastAPI + **dual database** (TinyDB for auth + Supabase PostgreSQL for inventory/orders).

---

## Purpose

Provide a unified API that exposes patient data, appointments, billing, clinics, staff, suppliers, and **inventory management** for HealthCore, consuming from existing EHR systems and serving the frontends (public website, backoffice, talent pipeline tracker).

---

## Stack

| Component            | Technology                                                              |
|----------------------|-------------------------------------------------------------------------|
| Framework            | **FastAPI** (Python 3.14+)                                              |
| Auth DB              | **TinyDB** (JSON embedded — users, profiles, reset tokens)              |
| Business DB          | **Supabase PostgreSQL** (SQLModel/SQLAlchemy — inventory, orders)       |
| ORM                  | **SQLModel 0.0.51** (SQLAlchemy 2.1 + Pydantic v2)                     |
| Validation           | **Pydantic v2** with Enums, field validators, separate I/O models       |
| Auth                 | JWT stateless (`python-jose` + `bcrypt`)                                |
| Documentation        | Swagger UI (OpenAPI) at `/docs`                                         |
| Execution            | `uv run --package api uvicorn app.main:app --reload`                    |

---

## Architecture: Modular Monolith with Dual Database

The API follows a **layered architecture** inside a **modular monolith**. Authentication and user management use TinyDB (embedded JSON), while the inventory module uses **Supabase PostgreSQL** via SQLModel.

```
┌─────────────────────────────────────────────────────────────────────────┐
│                           FASTAPI APPLICATION                           │
├─────────────────────────────────────────────────────────────────────────┤
│                          main.py (composition)                          │
│  ┌──────────────────────────────────────────────────────────────────┐   │
│  │                         ROUTER LAYER                              │   │
│  │   (HTTP contracts, validation, security dependencies)             │   │
│  │                                                                   │   │
│  │  /auth   /users   /profiles   /clinics   /departments             │   │
│  │  /suppliers   /incidents   /inventory                             │   │
│  └────────────────────────┬─────────────────────────────────────────┘   │
│                           │                                             │
│  ┌────────────────────────▼─────────────────────────────────────────┐   │
│  │                        SERVICE LAYER                              │   │
│  │    (Business rules, transitions, coordination)                    │   │
│  │                                                                   │   │
│  │  AuthService  UserService  ProfileService                         │   │
│  └────────────────────────┬─────────────────────────────────────────┘   │
│                           │                                             │
│  ┌────────────────────────▼─────────────────────────────────────────┐   │
│  │                      REPOSITORY LAYER                             │   │
│  │    (Persistence — TinyDB for User/Profile, SQLModel for Inventory)  │   │
│  │                                                                   │   │
│  │  UserRepository  ProfileRepository                                │   │
│  └────────────────────────┬─────────────────────────────────────────┘   │
│                           │                                             │
│  ┌────────────────────────▼─────────────────────────────────────────┐   │
│  │                  INFRASTRUCTURE / CORE LAYER                      │   │
│  │   (Security, config, error handling, database connections)        │   │
│  │                                                                   │   │
│  │  settings.py  security.py  errors.py  tinydb.py  inventory.py     │   │
│  └──────────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────────┘

         ┌───────────────────────────────────┐
         │          PERSISTENCE               │
         │                                   │
         │  TinyDB ── users.json             │
         │        ── profiles.json           │
         │        ── reset_tokens.json       │
         │                                   │
         │  Supabase Pg ── medical_supply   │
         │              ── inbound_order     │
         │              ── outbound_order    │
         │                                   │
         │  Memory ── clinics, depts         │
         └───────────────────────────────────┘
```

### Layers

| Layer | Responsibility |
|-------|---------------|
| **Router** | Validates HTTP contracts, applies dependencies (`get_current_user`), calls services and maps responses |
| **Service** | Contains business rules: password hashing, duplicate checking, role authorization |
| **Repository** | CRUD operations against TinyDB or SQLModel; encapsulates data access |
| **Core** | Typed config (`settings.py`), JWT + bcrypt security (`security.py`), reusable exceptions (`errors.py`), DB connections (`tinydb.py`, `inventory.py`) |

### Dual Database Architecture

| Database           | Used for                          | Technology                      |
|--------------------|-----------------------------------|---------------------------------|
| **TinyDB**         | Users, profiles, reset tokens     | Embedded JSON (file-based)      |
| **Supabase PG**    | Medical supplies, inbound orders, outbound orders | SQLModel / SQLAlchemy 2.1 + psycopg2 |

### Auth Flow

```
Client                      API (FastAPI)
  │                             │
  │  POST /auth/login           │
  │  {email, password}          │
  │ ───────────────────────►    │
  │                             ├── AuthService.authenticate()
  │                             │     ├── UserRepository.get_by_email()
  │                             │     └── bcrypt.checkpw()
  │                             ├── create_access_token(subject=user_id)
  │  ◄───────────────────────   │
  │  {access_token,             │
  │   token_type: "bearer"}     │
  │                             │
  │  GET /inventory/products    │
  │  Authorization:             │
  │  Bearer <token>             │
  │ ───────────────────────►    │
  │                             ├── Depends(get_current_user)
  │                             │     ├── decode_access_token()
  │                             │     ├── UserRepository.get_by_id()
  │                             │     └── checks is_active
  │                             ├── (protected route continues with Supabase session)
  │  ◄───────────────────────   │
  │  200 OK + inventory data    │
```

---

## Estructura del proyecto

```
```
services/api/
├── .env                          # Local environment variables (DATABASE_URL, JWT secret, etc.)
├── .env.example                  # Template for environment variables
├── main.py                       # Compatibility: re-exports app.main:app
├── seed.py                       # Initial supplier seed
├── seed_inventory.py             # Inventory seed script (10 supplies, 10 inbound, 5 outbound orders)
├── pyproject.toml                # Python project (uv)
├── README.md                     # This file
├── data/
│   ├── tinydb.json               # Users & profiles (auto-created)
│   └── suppliers.json            # Suppliers (auto-created)
├── app/
│   ├── __init__.py
│   ├── main.py                   # Composition: CORS, routers, health check, global exception handler
│   ├── database.py               # Legacy supplier persistence & queries
│   ├── data.py                   # In-memory data (clinics, departments)
│   │
│   ├── core/                     # ▲ Cross-cutting layer
│   │   ├── __init__.py
│   │   ├── settings.py           # Typed config (pydantic-settings + .env) — includes DATABASE_URL
│   │   ├── security.py           # bcrypt, JWT create/decode, get_current_user
│   │   └── errors.py             # HTTPException helpers (401, 403, 404, 409)
│   │
│   ├── db/                       # ▲ Persistence layer
│   │   ├── __init__.py
│   │   ├── cli.py                # CLI: uv run init-db
│   │   ├── tinydb.py             # TinyDB singleton + init_db() + get_table()
│   │   ├── inventory.py          # SQLModel engine, get_db() dependency, create_all_tables()
│   │   └── incidents.py          # TinyDB-based incidents storage
│   │
│   ├── modules/                  # ▲ Business modules (Router → Service → Repository)
│   │   ├── auth/                 # JWT auth + password reset
│   │   │   ├── schemas.py        # LoginRequest, TokenResponse, AuthMeResponse,
│   │   │   │                     # ForgotPasswordRequest/Response,
│   │   │   │                     # ResetPasswordRequest/Response,
│   │   │   │                     # ChangePasswordRequest/Response
│   │   │   ├── service.py        # Login + forgot/reset/change password logic
│   │   │   ├── router.py         # POST /auth/login, GET /auth/me,
│   │   │   │                     # POST /auth/forgot-password,
│   │   │   │                     # POST /auth/reset-password,
│   │   │   │                     # POST /auth/change-password
│   │   │   ├── email.py          # Transactional email sending (Resend)
│   │   │   └── repository.py     # ResetTokenRepository (TinyDB: reset_tokens)
│   │   │
│   │   ├── users/                # Credential management
│   │   │   ├── schemas.py        # UserCreate, UserUpdate, UserResponse, UserRole
│   │   │   ├── repository.py     # TinyDB: insert, get, update, delete
│   │   │   ├── service.py        # CRUD + hash + validations + auto-profile creation
│   │   │   └── router.py         # POST/GET/PUT/DELETE /users
│   │   │
│   │   └── profiles/             # 1:1 profiles linked to users
│   │       ├── schemas.py        # ProfileCreate, ProfileUpdate, ProfileResponse
│   │       ├── repository.py     # TinyDB: operations by user_id
│   │       ├── service.py        # Profile logic + auto-creation
│   │       └── router.py         # GET/PUT /profiles/me
│   │
│   ├── models/                   # SQLModel ORM models
│   │   ├── __init__.py
│   │   ├── schemas.py            # ClinicLocation, Department, HealthResponse (Pydantic legacy)
│   │   ├── suppliers.py          # Supplier schemas (Pydantic)
│   │   ├── inventory.py          # SQLModel tables: MedicalSupply, InboundOrder, OutboundOrder
│   │   ├── incident.py           # SQLModel: Incident
│   │   └── incidents.py          # Legacy incident models (Pydantic)
│   │
│   ├── schemas/                  # ▲ Pydantic request/response schemas (inventory)
│   │   └── inventory.py          # MedicalSupplyCreate/Response, InboundOrderCreate/Response,
│   │                             # OutboundOrderCreate/Response, OrderListResponse
│   │
│   └── routers/                  # ▲ Route handlers
│       ├── __init__.py
│       ├── clinics.py            # Protected endpoints: Depends(get_current_user)
│       ├── departments.py        # Protected endpoints: Depends(get_current_user)
│       ├── suppliers.py          # Supplier CRUD
│       ├── incidents.py          # Incident list/search endpoints
│       ├── incident_manager.py   # Incident Manager webhook endpoints
│       └── inventory.py          # Inventory CRUD (7 endpoints, stock computation)
│
└── tests/                        # Test suite (76+ tests)
    ├── conftest.py               # Shared fixtures: in-memory TinyDB, auth_headers
    ├── backoffice/
    │   ├── test_incidents.py
    │   ├── test_inventory.py     # 23 tests for inventory management
    │   └── test_suppliers.py
    └── ...
```
```

---

## Endpoints

### Sistema (público)

| Método | Ruta | Descripción |
|--------|------|-------------|
| `GET` | `/health` | Health check (`{"status":"ok","version":"0.2.0"}`) |

### Autenticación

| Método | Ruta | Auth | Descripción |
|--------|------|------|-------------|
| `POST` | `/auth/login` | ❌ | Validar credenciales y obtener JWT |
| `GET` | `/auth/me` | ✅ | Email, rol y perfil del usuario autenticado |
| `POST` | `/auth/forgot-password` | ❌ | Solicitar reset de contraseña (siempre retorna 200 para prevenir enumeración de usuarios) |
| `POST` | `/auth/reset-password` | ❌ | Cambiar contraseña con un token válido de un solo uso |
| `POST` | `/auth/change-password` | ✅ | Cambiar contraseña estando autenticado (requiere contraseña actual) |

### Usuarios

| Método | Ruta | Auth | Roles | Descripción |
|--------|------|------|-------|-------------|
| `POST` | `/users` | ❌ | — | Registrar usuario (acepta campos opcionales de perfil) |
| `GET` | `/users` | ✅ | admin, manager | Listar todos los usuarios |
| `GET` | `/users/{id}` | ✅ | admin, self | Obtener usuario por ID |
| `PUT` | `/users/{id}` | ✅ | admin, self | Actualizar credenciales |
| `DELETE` | `/users/{id}` | ✅ | admin | Eliminar usuario + perfil vinculado |

### Profiles

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| `GET` | `/profiles/me` | ✅ | Profile of the authenticated user |
| `PUT` | `/profiles/me` | ✅ | Update name, phone and address |

### Clinics (protected)

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| `GET` | `/clinics` | ✅ | List all clinics (9 US + 3 UK) |
| `GET` | `/clinics/{id}` | ✅ | Clinic detail |
| `GET` | `/clinics/country/{country}` | ✅ | Clinics by country (`US` / `GB`) |

### Departments (protected)

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| `GET` | `/departments` | ✅ | List departments with managers and KPIs |
| `GET` | `/departments/{id}` | ✅ | Department detail |
| `GET` | `/departments/{id}/kpis` | ✅ | Department KPIs |

### Inventory (protected — Supabase PostgreSQL)

All inventory endpoints require authentication via `Depends(get_current_user)`.

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| `GET` | `/inventory/products` | ✅ | List supplies (search, filter by category/warehouse, pagination, computed stock) |
| `POST` | `/inventory/products` | ✅ | Create a new medical supply (returns `current_stock: 0.00`) |
| `GET` | `/inventory/products/{product_id}` | ✅ | Get supply detail with computed stock per warehouse |
| `PATCH` | `/inventory/products/{product_id}` | ✅ | Update supply name, category, description, warehouse |
| `POST` | `/inventory/orders/inbound` | ✅ | Add stock (inbound order) — requires supply_id, quantity, warehouse |
| `POST` | `/inventory/orders/outbound` | ✅ | Remove stock (outbound order) — validates sufficient stock before deducting |
| `GET` | `/inventory/orders` | ✅ | List all orders (inbound + outbound) with supply_id and warehouse filters |

**Stock computation rule:** Stock is **never stored** directly. It is always computed on-the-fly as `SUM(inbound) - SUM(outbound)` per supply + warehouse combination, ensuring consistency.

---

## Data Models

### TinyDB (Users, Profiles, Reset Tokens)

#### User (TinyDB — `users` table)

| Field | Type | Description |
|-------|------|-------------|
| `id` | `int` | Doc ID assigned by TinyDB |
| `email` | `str` | Unique user email |
| `hashed_password` | `str` | bcrypt hash of the password |
| `role` | `str` | `admin` / `manager` / `user` |
| `is_active` | `bool` | Account status |
| `created_at` | `str` | ISO 8601 creation timestamp |

#### Profile (TinyDB — `profiles` table)

| Field | Type | Description |
|-------|------|-------------|
| `id` | `int` | Doc ID assigned by TinyDB |
| `user_id` | `int` | FK to the user ID in TinyDB |
| `name` | `str` | Display name |
| `phone` | `str` | Contact phone |
| `address` | `str` | Postal address |

#### Reset Token (TinyDB — `reset_tokens` table)

| Field | Type | Description |
|-------|------|-------------|
| `id` | `int` | Doc ID assigned by TinyDB |
| `user_id` | `int` | FK to the user ID in TinyDB |
| `token_hash` | `str` | SHA-256 hash of the token (never stored in plain text) |
| `expires_at` | `str` | ISO 8601 expiration timestamp |
| `used` | `bool` | `false` by default; set to `true` after first use |

### Supabase PostgreSQL (Inventory)

#### MedicalSupply (`medical_supply` table — SQLModel)

| Field | Type | Description |
|-------|------|-------------|
| `id` | `int` (PK, auto-increment) | Unique supply identifier |
| `name` | `str` | Supply/product name |
| `sku` | `str` (unique) | Stock Keeping Unit (e.g. `SUP-SCALPEL-001`) |
| `category` | `str` | Product category (`clinical_equipment`, `consumables`, `pharmaceuticals`, etc.) |
| `description` | `str \| None` | Optional description |
| `warehouse` | `str` | Warehouse/clinic branch (e.g. `austin_north`, `dallas_uptown`) |
| `unit` | `str` | Measurement unit (`unit`, `box`, `bottle`, `pack`) |
| `is_active` | `bool` | Whether the supply is active |
| `created_at` | `datetime` | Auto-generated creation timestamp |
| `updated_at` | `datetime` | Auto-generated update timestamp |

#### InboundOrder (`inbound_order` table — SQLModel)

| Field | Type | Description |
|-------|------|-------------|
| `id` | `int` (PK, auto-increment) | Unique order identifier |
| `medical_supply_id` | `int` (FK → medical_supply.id) | The supply being restocked |
| `quantity` | `Decimal` | Quantity added to stock |
| `user_uuid` | `str` | ID of the user who created the order |
| `warehouse` | `str` | Warehouse where stock is added |
| `notes` | `str \| None` | Optional notes |
| `created_at` | `datetime` | Auto-generated creation timestamp |

#### OutboundOrder (`outbound_order` table — SQLModel)

| Field | Type | Description |
|-------|------|-------------|
| `id` | `int` (PK, auto-increment) | Unique order identifier |
| `medical_supply_id` | `int` (FK → medical_supply.id) | The supply being deducted |
| `quantity` | `Decimal` | Quantity removed from stock |
| `user_uuid` | `str` | ID of the user who created the order |
| `warehouse` | `str` | Warehouse where stock is deducted |
| `notes` | `str \| None` | Optional notes |
| `created_at` | `datetime` | Auto-generated creation timestamp |

**Stock is always computed** as `SUM(inbound_order.quantity) - SUM(outbound_order.quantity)` per `medical_supply_id + warehouse`. It is never stored as a column.

---

## Security

- **JWT stateless** — no sessions or cookies
- **Passwords hashed** with bcrypt — never stored in plain text
- **JWT token** signed with HS256; contains `sub` (user_id), `iat` and `exp`
- **Configurable expiration** via `ACCESS_TOKEN_EXPIRE_MINUTES` env var
- **Role-based access** — restricted by `admin`, `manager` or `user`
- **All business routes protected** — only `/health`, `/auth/login`, `POST /auth/forgot-password`, `POST /auth/reset-password` and `POST /users` are public
- **Single-use reset tokens** — stored as SHA-256 hash, invalidated after first use or expiration
- **Anti-enumeration** — `POST /auth/forgot-password` always returns 200, whether the email exists or not
- **401** for unauthenticated requests; **403** for unauthorized access; **409** for conflicts (duplicate email/SKU)
- **Global exception handler** — all unhandled exceptions return a generic 500 with no stack trace exposure

---

## Prerequisites

- Python 3.14+
- [uv](https://docs.astral.sh/uv/) (package manager, recommended) or `pip`
- Node.js 20+ and npm (only needed if also running frontends)
- A Supabase PostgreSQL instance (for inventory module)

> **New Codespace from scratch:** see the [Initial Setup](#initial-setup-new-codespace) section below if this is your first time opening the repository.

## Initial Setup (New Codespace)

If you opened this repository for the first time, follow these steps before running the API:

### 1. Verify tools

```bash
python3 --version   # must be 3.14+
uv --version        # must respond without error
```

If `uv` is not installed:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
source "$HOME/.local/bin/env"
```

### 2. Install dependencies (workspace Python)

```bash
# From the monorepo root
cd /workspaces/luemartinezro-ai-engineering-company-project-monorepo
uv sync
```

### 3. Configure environment variables

Create `services/api/.env` with the following:

```bash
# services/api/.env
DATABASE_URL=postgresql+psycopg2://postgres.<project>:<password>@aws-2-us-east-1.pooler.supabase.com:6543/postgres
JWT_SECRET_KEY=your-secret-key
ACCESS_TOKEN_EXPIRE_MINUTES=30
```

### 4. Seed the databases

TinyDB is auto-created on first run. To seed test data:

```bash
# Seed suppliers (TinyDB)
uv run --package api python seed.py

# Seed inventory (Supabase PostgreSQL) — 10 supplies, 10 inbound, 5 outbound orders
uv run --package api python seed_inventory.py
```

> `seed_inventory.py` is idempotent — it checks if data already exists before inserting.

### 5. Verify the API starts

```bash
cd services/api
uv run --package api uvicorn app.main:app --reload --port 8000
```

Then open http://localhost:8000/health — should respond `{"status": "ok", "version": "0.2.0"}`.

---

## How to Run

### Development (with auto-reload)

```bash
cd services/api
uv run --package api uvicorn app.main:app --reload --port 8000
```

Interactive documentation at:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Full Auth Flow (verification)

```bash
# 1. Register a user
curl -s -X POST "http://localhost:8000/users" \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@healthcore.com","password":"secret123","role":"admin","name":"Admin User","phone":"+1-512-000-0000","address":"1100 Trinity St, Austin TX"}'

# 2. Login (get token)
curl -s -X POST "http://localhost:8000/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@healthcore.com","password":"secret123"}'

# 3. Use the token on a protected route
TOKEN="<token-from-step-2>"
curl -s http://localhost:8000/auth/me \
  -H "Authorization: Bearer $TOKEN" | python3 -m json.tool

# 4. Without token → 401
curl -s -o /dev/null -w "HTTP %{http_code}" http://localhost:8000/clinics
# → 401
```

## Full Password Reset Flow

```
                 ┌──────────────────┐
                 │   User forgets    │
                 │   their password  │
                 └────────┬─────────┘
                          │
                          ▼
  ┌──────────────────────────────────────┐
  │  POST /auth/forgot-password         │  ← always returns 200
  │  { "email": "user@healthcore.com" } │
  └────────────┬─────────────────────────┘
               │
               ▼
  ┌──────────────────────────────────────┐
  │  1. A random token is generated     │
  │  2. Stored as SHA-256 hash          │
  │     in reset_tokens table           │
  │  3. Email sent with link:           │
  │     /auth/reset-password?token=...  │
  │     (or simulated in console if no  │
  │      RESEND_API_KEY is configured)  │
  └────────────┬─────────────────────────┘
               │
               ▼
  ┌──────────────────────────────────────┐
  │  POST /auth/reset-password          │
  │  {                                   │
  │    "token": "<from-email>",         │
  │    "new_password": "new123"         │
  │  }                                   │
  └────────────┬─────────────────────────┘
               │
               ▼
  ┌──────────────────────────────────────┐
  │  1. Token hash is verified          │
  │  2. Expiration and usage checked    │
  │  3. Password is updated             │
  │  4. Token is marked as used         │
  └────────────┬─────────────────────────┘
               │
               ▼
  ┌──────────────────────────────────────┐
  │  Login with new password            │
  │  POST /auth/login                    │
  │  { "email": "user@healthcore.com",  │
  │    "password": "new123" }           │
  └──────────────────────────────────────┘
               │
               ▼
  ┌──────────────────────────────────────┐
  │  (Optional) Change password         │
  │  while authenticated                │
  │  POST /auth/change-password         │
  │  Authorization: Bearer <token>      │
  │  {                                   │
  │    "current_password": "new123",    │
  │    "new_password": "other456"       │
  │  }                                   │
  └──────────────────────────────────────┘
```

### Full Flow Test (curl)

```bash
# 1. Register a user (if not exists)
curl -s -X POST "http://localhost:8000/users" \
  -H "Content-Type: application/json" \
  -d '{"email":"test@healthcore.com","password":"secret123","role":"admin","name":"Test User","phone":"+1-512-000-0000","address":"1100 Trinity St, Austin TX"}'

# 2. Request password reset (always returns 200)
curl -s -X POST "http://localhost:8000/auth/forgot-password" \
  -H "Content-Type: application/json" \
  -d '{"email":"test@healthcore.com"}'

# 3. Find the simulated token in server logs
#    (when RESEND_API_KEY is not configured)
#    Look in uvicorn output for a line like:
#    INFO: Simulated email to test@healthcore.com: http://localhost:3001/auth/reset-password?token=<TOKEN>

# 4. Use the token to reset the password
curl -s -X POST "http://localhost:8000/auth/reset-password" \
  -H "Content-Type: application/json" \
  -d '{"token":"<TOKEN-FROM-STEP-3>","new_password":"new456"}'

# 5. Login with the new password
curl -s -X POST "http://localhost:8000/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"email":"test@healthcore.com","password":"new456"}'

# 6. (Optional) Change password while authenticated
TOKEN=$(curl -s -X POST "http://localhost:8000/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"email":"test@healthcore.com","password":"new456"}' \
  | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

curl -s -X POST "http://localhost:8000/auth/change-password" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"current_password":"new456","new_password":"final789"}'

# 7. Verify the used token no longer works (should return 400)
curl -s -o /dev/null -w "HTTP %{http_code}" -X POST "http://localhost:8000/auth/reset-password" \
  -H "Content-Type: application/json" \
  -d '{"token":"<TOKEN-FROM-STEP-3>","new_password":"other123"}'
# → 400
```

## Quick Tests (protected endpoints)

```bash
# Health check (public)
curl http://localhost:8000/health

# Get token first
TOKEN=$(curl -s -X POST "http://localhost:8000/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@healthcore.com","password":"secret123"}' \
  | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

# List clinics (protected)
curl http://localhost:8000/clinics \
  -H "Authorization: Bearer $TOKEN" | python3 -m json.tool

# Clinics in the UK (protected)
curl http://localhost:8000/clinics/country/GB \
  -H "Authorization: Bearer $TOKEN" | python3 -m json.tool

# Compliance KPIs (protected)
curl http://localhost:8000/departments/compliance/kpis \
  -H "Authorization: Bearer $TOKEN" | python3 -m json.tool

# List inventory products (protected — requires Supabase connection)
curl http://localhost:8000/inventory/products \
  -H "Authorization: Bearer $TOKEN" | python3 -m json.tool

# Create an inbound order (protected)
curl -s -X POST "http://localhost:8000/inventory/orders/inbound" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"medical_supply_id": 1, "quantity": 100, "warehouse": "austin_north"}'
```

---

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `DATABASE_URL` | Supabase PostgreSQL connection string (with `+psycopg2` driver) | `""` |
| `JWT_SECRET_KEY` | Secret key for signing JWTs | `change-me-in-production` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | JWT token validity in minutes | `30` |
| `JWT_ALGORITHM` | JWT signing algorithm | `HS256` |
| `TINYDB_PATH` | Path to TinyDB JSON file | `./data/tinydb.json` |
| `CORS_ORIGINS` | Allowed CORS origins | `*` |
| `RESEND_API_KEY` | Resend API Key for transactional emails | `""` (no key: emails are simulated in console) |
| `RESET_TOKEN_EXPIRE_MINUTES` | Reset token validity in minutes | `30` |
| `API_TITLE` | FastAPI application title | `HealthCore Central API` |
| `API_DESCRIPTION` | FastAPI application description | `...` |
| `API_VERSION` | FastAPI application version | `0.3.0` |

**Note on DATABASE_URL:** SQLAlchemy 2.1+ defaults to the `psycopg` v3 driver. Use the `+psycopg2` scheme in the URL (e.g. `postgresql+psycopg2://...`) to ensure the `psycopg2` driver is used.

---

## Business Data

Data comes from multiple sources:
- **`CONTEXT.md`** at the monorepo root: clinics, departments, operational metrics.
- **`Company-BRIEFING.md`** at the monorepo root: initial suppliers, categories, allowed statuses.
- **Supabase PostgreSQL** (inventory module): medical supplies, inbound/outbound orders.

### Initial Suppliers (12)

| Supplier                    | Country | Categories                       | Rate     | Status    |
|-----------------------------|---------|----------------------------------|----------|-----------|
| MedSupply Texas LLC         | US      | Medical Supplies                 | $250.00  | active    |
| PharmaCare Solutions        | US      | Pharmaceuticals                  | $480.00  | active    |
| HealthTech Equipment        | US      | Medical Equipment                | $1,200.00 | active   |
| CloudMed IT Services        | UK      | IT Services                      | $350.00  | active    |
| OfficePro Admin Supplies    | US      | Administrative                   | $85.00   | active    |
| UK Pharma Distributors      | UK      | Pharmaceuticals                  | $420.00  | active    |
| GlobalScan Imaging          | US      | Medical Equipment, IT Services   | $950.00  | suspended |
| London Medical Supplies     | UK      | Medical Supplies                 | $195.00  | active    |
| Atlantic Healthcare IT      | US      | IT Services                      | $600.00  | active    |
| CleanCare Administrative    | UK      | Administrative                   | $65.00   | suspended |
| Florida Pharma Group        | US      | Pharmaceuticals                  | $510.00  | active    |
| Manchester MedEquipment     | UK      | Medical Equipment                | $875.00  | active    |

**User and profile data** is stored exclusively in **TinyDB** (`users` and `profiles` tables within `data/tinydb.json`).  
**Inventory data** is stored in **Supabase PostgreSQL** (`medical_supply`, `inbound_order`, `outbound_order` tables).

---

## Testing

The test suite uses **SQLite in-memory** engine overrides to test inventory endpoints in complete isolation, and **in-memory TinyDB** (MemoryStorage) for auth/user tests.

```bash
# Run the full test suite from services/api/
uv run --package api python3 -m pytest tests/ -v

# Run only inventory tests
uv run --package api python3 -m pytest tests/backoffice/test_inventory.py -v

# Run with coverage
uv run --package api python3 -m pytest tests/ --cov=app
```

### Test structure

| Test file | Tests | Description |
|-----------|-------|-------------|
| `tests/backoffice/test_inventory.py` | 23 | Full inventory CRUD, stock computation, auth protection |
| `tests/backoffice/test_suppliers.py` | 15 | Supplier CRUD, filtering, status transitions |
| `tests/backoffice/test_incidents.py` | — | Incident management |

All 76+ tests pass with 0 failures.

---

## Documentation

- `docs/ARCHITECTURE_PROPOSAL.md` — Detailed architecture proposal (modular monolith, layers, technical decisions)
- `CONTEXT.md` — Full HealthCore briefing
- `memory-bank/` — Project brief, technical context and progress
- `prompt33.md` — Inventory Management implementation specifications

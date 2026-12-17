# HealthCore Central API

> **Ruta:** `services/api/`  
> API centralizada de HealthCore, construida con FastAPI + **doble base de datos** (TinyDB para auth + Supabase PostgreSQL para inventario/órdenes).

---

## Propósito

Proporcionar una API unificada que exponga datos de pacientes, citas, facturación, clínicas, personal, **proveedores** y **gestión de inventario** de HealthCore, consumiendo desde los sistemas EHR existentes y sirviendo a los frontends (web pública, backoffice, talent pipeline tracker).

---

## Stack

| Componente         | Tecnología                                                              |
|--------------------|-------------------------------------------------------------------------|
| Framework          | **FastAPI** (Python 3.14+)                                              |
| Base de datos Auth | **TinyDB** (JSON embebido — usuarios, perfiles, reset tokens)           |
| Base de datos Negocio | **Supabase PostgreSQL** (SQLModel/SQLAlchemy — inventario, órdenes)  |
| ORM                | **SQLModel 0.0.51** (SQLAlchemy 2.1 + Pydantic v2)                     |
| Validación         | **Pydantic v2** con Enums, field validators, modelos separados I/O      |
| Documentación      | Swagger UI (OpenAPI) en `/docs`                                         |
| Ejecución          | `uv run --package api uvicorn app.main:app --reload`                    |

---

## Arquitectura: Monolito modular con doble base de datos

La API sigue una **arquitectura en capas** dentro de un **monolito modular**. La autenticación y gestión de usuarios usan TinyDB (JSON embebido), mientras que el módulo de inventario usa **Supabase PostgreSQL** con SQLModel.

```
┌─────────────────────────────────────────────────────────────────────────┐
│                           FASTAPI APPLICATION                           │
├─────────────────────────────────────────────────────────────────────────┤
│                          main.py (composición)                          │
│  ┌──────────────────────────────────────────────────────────────────┐   │
│  │                         CAPA ROUTER                               │   │
│  │   (Contratos HTTP, validación, dependencias de seguridad)         │   │
│  │                                                                   │   │
│  │  /auth   /users   /profiles   /clinics   /departments             │   │
│  │  /suppliers   /incidents   /inventory                             │   │
│  └────────────────────────┬─────────────────────────────────────────┘   │
│                           │                                             │
│  ┌────────────────────────▼─────────────────────────────────────────┐   │
│  │                        CAPA SERVICE                               │   │
│  │    (Reglas de negocio, transiciones, coordinación)                │   │
│  │                                                                   │   │
│  │  AuthService  UserService  ProfileService                         │   │
│  └────────────────────────┬─────────────────────────────────────────┘   │
│                           │                                             │
│  ┌────────────────────────▼─────────────────────────────────────────┐   │
│  │                      CAPA REPOSITORY                              │   │
│  │    (Persistencia — TinyDB para User/Profile, SQLModel para Inventario) │
│  │                                                                   │   │
│  │  UserRepository  ProfileRepository                                │   │
│  └────────────────────────┬─────────────────────────────────────────┘   │
│                           │                                             │
│  ┌────────────────────────▼─────────────────────────────────────────┐   │
│  │                  CAPA INFRAESTRUCTURA / CORE                      │   │
│  │   (Seguridad, configuración, errores, conexiones a BD)           │   │
│  │                                                                   │   │
│  │  settings.py  security.py  errors.py  tinydb.py  inventory.py     │   │
│  └──────────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────────┘

         ┌───────────────────────────────────┐
         │          PERSISTENCIA              │
         │                                   │
         │  TinyDB ── users.json             │
         │        ── profiles.json           │
         │        ── reset_tokens.json       │
         │                                   │
         │  Supabase Pg ── medical_supply   │
         │              ── inbound_order     │
         │              ── outbound_order    │
         │                                   │
         │  Memoria ── clinics, depts        │
         └───────────────────────────────────┘
```

### Capas

| Capa | Responsabilidad |
|------|----------------|
| **Router** | Valida contratos HTTP, aplica dependencias (`get_current_user`), invoca servicios y mapea respuestas |
| **Service** | Contiene las reglas de negocio: hashing de contraseñas, verificación de duplicados, autorización por rol |
| **Repository** | Operaciones CRUD contra TinyDB o SQLModel; encapsula el acceso a datos |
| **Core** | Configuración tipada (`settings.py`), seguridad JWT y bcrypt (`security.py`), excepciones reutilizables (`errors.py`), conexiones a BD (`tinydb.py`, `inventory.py`) |

### Arquitectura de doble base de datos

| Base de datos     | Propósito                          | Tecnología                      |
|-------------------|------------------------------------|---------------------------------|
| **TinyDB**        | Usuarios, perfiles, reset tokens   | JSON embebido (archivo)         |
| **Supabase PG**   | Insumos médicos, órdenes de entrada, órdenes de salida | SQLModel / SQLAlchemy 2.1 + psycopg2 |

### Flujo de autenticación

```
Cliente                      API (FastAPI)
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
  │                             │     └── verifica is_active
  │                             ├── (ruta protegida continúa con sesión Supabase)
  │  ◄───────────────────────   │
  │  200 OK + datos inventario  │
```

---

## Estructura del proyecto

```
services/api/
├── .env                          # Variables de entorno local
├── .env.example                  # Plantilla de variables de entorno
├── main.py                       # Compatibilidad: reexporta app.main:app
├── seed.py                       # Carga inicial de proveedores
├── seed_inventory.py             # Carga inicial de insumos médicos (Supabase PG)
├── pyproject.toml                # Proyecto Python (uv)
├── README.md                     # Este archivo
├── data/
│   └── tinydb.json               # Base de datos TinyDB (auto-creada)
└── app/
    ├── __init__.py
    ├── main.py                   # Composición: CORS, routers, health check
    ├── database.py               # Persistencia y consultas de proveedores
    ├── data.py                   # Datos en memoria (clínicas, departamentos)
    │
    ├── core/                     # ▲ Capa transversal
    │   ├── __init__.py
    │   ├── settings.py           # Config tipada (pydantic-settings + .env)
    │   ├── security.py           # bcrypt, JWT create/decode, get_current_user
    │   ├── errors.py             # Helpers HTTPException (401, 403, 404, 409)
    │   └── inventory.py          # Conexión asíncrona a Supabase PostgreSQL + session
    │
    ├── db/                       # ▲ Capa de persistencia
    │   ├── __init__.py
    │   └── tinydb.py             # Singleton TinyDB + get_table()
    │
    ├── modules/                  # ▲ Módulos de negocio (Router → Service → Repository)
    │   ├── auth/                 # Autenticación JWT + password reset
    │   │   ├── schemas.py        # LoginRequest, TokenResponse, AuthMeResponse,
    │   │   │                     # ForgotPasswordRequest/Response,
    │   │   │                     # ResetPasswordRequest/Response,
    │   │   │                     # ChangePasswordRequest/Response
    │   │   ├── service.py        # Lógica de login + forgot/reset/change password
    │   │   ├── router.py         # POST /auth/login, GET /auth/me,
    │   │   │                     # POST /auth/forgot-password,
    │   │   │                     # POST /auth/reset-password,
    │   │   │                     # POST /auth/change-password
    │   │   ├── email.py          # Envío de emails transaccionales (Resend)
    │   │   └── repository.py     # ResetTokenRepository (TinyDB: reset_tokens)
    │   │
    │   ├── users/                # Gestión de credenciales
    │   │   ├── schemas.py        # UserCreate, UserUpdate, UserResponse, UserRole
    │   │   ├── repository.py     # TinyDB: insert, get, update, delete
    │   │   ├── service.py        # CRUD + hash + validaciones + auto-creación perfil
    │   │   └── router.py         # POST/GET/PUT/DELETE /users
    │   │
    │   ├── profiles/             # Perfiles vinculados 1:1 a usuarios
    │   │   ├── schemas.py        # ProfileCreate, ProfileUpdate, ProfileResponse
    │   │   ├── repository.py     # TinyDB: operaciones por user_id
    │   │   ├── service.py        # Lógica de perfil + auto-creación
    │   │   └── router.py         # GET/PUT /profiles/me
    │   │
    │   └── inventory/            # ▲ NUEVO: Gestión de inventario (Supabase PG)
    │       ├── __init__.py
    │       ├── schemas.py        # Pydantic: MedicalSupplyCreate/Update, InboundOrderCreate, OutboundOrderCreate
    │       ├── models.py         # SQLModel: MedicalSupply, InboundOrder, OutboundOrder
    │       ├── service.py        # Lógica de stock calculado, registro de órdenes
    │       └── router.py         # CRUD /inventory/products + /inventory/orders
    │
    ├── models/                   # Schemas compartidos (legacy)
    │   ├── __init__.py
    │   └── schemas.py            # ClinicLocation, Department, HealthResponse
    │
    └── routers/                  # Routers legacy (ahora protegidos)
        ├── __init__.py
        ├── clinics.py            # Endpoints protegidos con Depends(get_current_user)
        ├── departments.py        # Endpoints protegidos con Depends(get_current_user)
        └── suppliers.py          # CRUD de proveedores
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

### Perfiles

| Método | Ruta | Auth | Descripción |
|--------|------|------|-------------|
| `GET` | `/profiles/me` | ✅ | Perfil del usuario autenticado |
| `PUT` | `/profiles/me` | ✅ | Actualizar nombre, teléfono y dirección |

### Clínicas (protegidas)

| Método | Ruta | Auth | Descripción |
|--------|------|------|-------------|
| `GET` | `/clinics` | ✅ | Listar todas las clínicas (9 US + 3 UK) |
| `GET` | `/clinics/{id}` | ✅ | Detalle de una clínica |
| `GET` | `/clinics/country/{country}` | ✅ | Clínicas por país (`US` / `GB`) |

### Departamentos (protegidos)

| Método | Ruta | Auth | Descripción |
|--------|------|------|-------------|
| `GET` | `/departments` | ✅ | Listar departamentos con responsables y KPIs |
| `GET` | `/departments/{id}` | ✅ | Detalle de un departamento |
| `GET` | `/departments/{id}/kpis` | ✅ | KPIs de un departamento |

### Inventario (protegido — Supabase PostgreSQL)

| Método | Ruta | Auth | Descripción |
|--------|------|------|-------------|
| `GET` | `/inventory/products` | ✅ | Listar todos los insumos médicos |
| `POST` | `/inventory/products` | ✅ | Crear un nuevo insumo (SKU único) |
| `GET` | `/inventory/products/{id}` | ✅ | Obtener un insumo por ID |
| `PUT` | `/inventory/products/{id}` | ✅ | Actualizar un insumo |
| `POST` | `/inventory/products/{product_id}/inbound` | ✅ | Registrar orden de entrada (aumenta stock) |
| `POST` | `/inventory/products/{product_id}/outbound` | ✅ | Registrar orden de salida (reduce stock) |
| `GET` | `/inventory/orders` | ✅ | Listar órdenes (filtro opcional por tipo: `inbound`/`outbound` y `product_id`) |

---

## Modelo de datos

### User (TinyDB — tabla `users`)

| Campo | Tipo | Descripción |
|-------|------|-------------|
| `id` | `int` | Doc ID asignado por TinyDB |
| `email` | `str` | Email único del usuario |
| `hashed_password` | `str` | Hash bcrypt de la contraseña |
| `role` | `str` | `admin` / `manager` / `user` |
| `is_active` | `bool` | Estado de la cuenta |
| `created_at` | `str` | ISO 8601 timestamp de creación |

### Profile (TinyDB — tabla `profiles`)

| Campo | Tipo | Descripción |
|-------|------|-------------|
| `id` | `int` | Doc ID asignado por TinyDB |
| `user_id` | `int` | FK al ID del usuario en TinyDB |
| `name` | `str` | Nombre visible |
| `phone` | `str` | Teléfono de contacto |
| `address` | `str` | Dirección postal |

### Reset Token (TinyDB — tabla `reset_tokens`)

| Campo | Tipo | Descripción |
|-------|------|-------------|
| `id` | `int` | Doc ID asignado por TinyDB |
| `user_id` | `int` | FK al ID del usuario en TinyDB |
| `token_hash` | `str` | Hash SHA-256 del token (no se almacena en texto plano) |
| `expires_at` | `str` | ISO 8601 timestamp de expiración |
| `used` | `bool` | `false` por defecto; se marca `true` tras el primer uso |

### MedicalSupply (SQLModel — Supabase PostgreSQL)

| Campo | Tipo | Descripción |
|-------|------|-------------|
| `id` | `int` (autogenerado) | Identificador único |
| `sku` | `str` (único) | Código SKU del insumo (ej. `GAUZE-4X4`) |
| `name` | `str` | Nombre descriptivo del insumo |
| `description` | `str` (opcional) | Descripción detallada |
| `category` | `str` | Categoría (ej. `Wound Care`, `PPE`, `Diagnostic`) |
| `unit` | `str` | Unidad de medida (ej. `box`, `unit`, `roll`) |
| `minimum_stock` | `int` | Stock mínimo para alertas |
| `unit_price` | `Decimal` | Precio unitario |
| `is_active` | `bool` | Si el insumo está activo |
| `created_at` | `datetime` | Fecha de creación |
| `updated_at` | `datetime` | Fecha de última actualización |

> **Nota:** `current_stock` no se almacena directamente. Se calcula como `SUM(quantity de órdenes inbound) - SUM(quantity de órdenes outbound)`.

### InboundOrder (SQLModel — Supabase PostgreSQL)

| Campo | Tipo | Descripción |
|-------|------|-------------|
| `id` | `int` (autogenerado) | Identificador único |
| `product_id` | `int` | FK a MedicalSupply |
| `quantity` | `int` | Cantidad recibida |
| `received_by` | `str` | Persona que recibe |
| `notes` | `str` (opcional) | Notas adicionales |
| `created_at` | `datetime` | Fecha de recepción |

### OutboundOrder (SQLModel — Supabase PostgreSQL)

| Campo | Tipo | Descripción |
|-------|------|-------------|
| `id` | `int` (autogenerado) | Identificador único |
| `product_id` | `int` | FK a MedicalSupply |
| `quantity` | `int` | Cantidad despachada |
| `issued_by` | `str` | Persona que despacha |
| `notes` | `str` (opcional) | Notas adicionales |
| `created_at` | `datetime` | Fecha de despacho |

---

## Seguridad

- **JWT stateless** — no se usan sesiones ni cookies
- **Contraseñas hasheadas** con bcrypt — nunca se almacenan en texto plano
- **Token JWT** firmado con HS256; contiene `sub` (user_id), `iat` y `exp`
- **Expiración configurable** mediante variable de entorno `ACCESS_TOKEN_EXPIRE_MINUTES`
- **Protección por rol** — acceso restringido según `admin`, `manager` o `user`
- **Todas las rutas de negocio protegidas** — solo `/health`, `/auth/login`, `POST /auth/forgot-password`, `POST /auth/reset-password` y `POST /users` son públicas
- **Reset tokens de un solo uso** — se almacenan como hash SHA-256 y se invalidan tras el primer uso o expiración
- **Anti-enumeración** — `POST /auth/forgot-password` siempre retorna 200, tanto si el email existe como si no
- **401** para solicitudes no autenticadas; **403** para acceso no autorizado; **409** para conflictos (email duplicado)
- **Manejador global de excepciones** — errores de integridad en Supabase (SKU duplicado) retornan 409 con mensaje descriptivo

---

## Prerrequisitos

- Python 3.14+
- [uv](https://docs.astral.sh/uv/) (gestor de paquetes)
- Acceso a Supabase PostgreSQL (la URL debe configurarse en `DATABASE_URL`)

---

## Cómo ejecutar

```bash
# 1. Ir al directorio de la API
cd services/api

# 2. Configurar variables de entorno
cp .env.example .env
# Editar .env con los valores deseados
# Asegúrate de incluir DATABASE_URL para Supabase PostgreSQL

# 3. Instalar dependencias (con uv)
uv sync

# 4. Iniciar servidor
uv run --package api uvicorn app.main:app --reload --port 8000
```

La documentación interactiva estará disponible en:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

### Carga inicial de datos de inventario

```bash
# Poblar la base de datos con insumos médicos de ejemplo
uv run --package api python seed_inventory.py
```

La documentación interactiva estará disponible en:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

---

## Flujo completo de autenticación (verificación)

```bash
# 1. Registrar un usuario
curl -s -X POST "http://localhost:8000/users" \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@healthcore.com","password":"secret123","role":"admin","name":"Admin User","phone":"+1-512-000-0000","address":"1100 Trinity St, Austin TX"}'

# 2. Iniciar sesión (obtener token)
curl -s -X POST "http://localhost:8000/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@healthcore.com","password":"secret123"}'

# 3. Usar el token en una ruta protegida
TOKEN="<token-del-paso-2>"
curl -s http://localhost:8000/auth/me \
  -H "Authorization: Bearer $TOKEN" | python3 -m json.tool

# 4. Sin token → 401
curl -s -o /dev/null -w "HTTP %{http_code}" http://localhost:8000/clinics
# → 401
```

---

---

## Flujo completo de reset de contraseña

```
                 ┌──────────────────┐
                 │   Usuario olvida  │
                 │   su contraseña   │
                 └────────┬─────────┘
                          │
                          ▼
  ┌──────────────────────────────────────┐
  │  POST /auth/forgot-password         │  ← siempre retorna 200
  │  { "email": "user@healthcore.com" } │
  └────────────┬─────────────────────────┘
               │
               ▼
  ┌──────────────────────────────────────┐
  │  1. Se genera un token aleatorio    │
  │  2. Se almacena como hash SHA-256   │
  │     en tabla reset_tokens           │
  │  3. Se envía email con enlace:      │
  │     /auth/reset-password?token=...  │
  │     (o se simula en consola si no   │
  │      hay RESEND_API_KEY configurada)│
  └────────────┬─────────────────────────┘
               │
               ▼
  ┌──────────────────────────────────────┐
  │  POST /auth/reset-password          │
  │  {                                   │
  │    "token": "<del-email>",          │
  │    "new_password": "nueva123"       │
  │  }                                   │
  └────────────┬─────────────────────────┘
               │
               ▼
  ┌──────────────────────────────────────┐
  │  1. Se verifica el hash del token   │
  │  2. Se comprueba que no haya        │
  │     expirado ni sido usado          │
  │  3. Se actualiza la contraseña      │
  │  4. Se marca el token como usado    │
  └────────────┬─────────────────────────┘
               │
               ▼
  ┌──────────────────────────────────────┐
  │  Login con nueva contraseña         │
  │  POST /auth/login                    │
  │  { "email": "user@healthcore.com",  │
  │    "password": "nueva123" }         │
  └──────────────────────────────────────┘
               │
               ▼
  ┌──────────────────────────────────────┐
  │  (Opcional) Cambiar contraseña      │
  │  estando autenticado                │
  │  POST /auth/change-password         │
  │  Authorization: Bearer <token>      │
  │  {                                   │
  │    "current_password": "nueva123",  │
  │    "new_password": "otra456"        │
  │  }                                   │
  └──────────────────────────────────────┘
```

### Prueba del flujo completo (curl)

```bash
# 1. Registrar un usuario (si no existe)
curl -s -X POST "http://localhost:8000/users" \
  -H "Content-Type: application/json" \
  -d '{"email":"test@healthcore.com","password":"secret123","role":"admin","name":"Test User","phone":"+1-512-000-0000","address":"1100 Trinity St, Austin TX"}'

# 2. Solicitar reset de contraseña (siempre retorna 200)
curl -s -X POST "http://localhost:8000/auth/forgot-password" \
  -H "Content-Type: application/json" \
  -d '{"email":"test@healthcore.com"}'

# 3. Buscar el token simulado en los logs del servidor
#    (cuando RESEND_API_KEY no está configurada)
#    Buscar en la salida de uvicorn una línea como:
#    INFO: Simulated email to test@healthcore.com: http://localhost:3001/auth/reset-password?token=<TOKEN>

# 4. Usar el token para resetear la contraseña
curl -s -X POST "http://localhost:8000/auth/reset-password" \
  -H "Content-Type: application/json" \
  -d '{"token":"<TOKEN-DEL-PASO-3>","new_password":"nueva456"}'

# 5. Login con la nueva contraseña
curl -s -X POST "http://localhost:8000/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"email":"test@healthcore.com","password":"nueva456"}'

# 6. (Opcional) Cambiar contraseña estando autenticado
TOKEN=$(curl -s -X POST "http://localhost:8000/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"email":"test@healthcore.com","password":"nueva456"}' \
  | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

curl -s -X POST "http://localhost:8000/auth/change-password" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"current_password":"nueva456","new_password":"final789"}'

# 7. Verificar que el token usado ya no funciona (debe retornar 400)
curl -s -o /dev/null -w "HTTP %{http_code}" -X POST "http://localhost:8000/auth/reset-password" \
  -H "Content-Type: application/json" \
  -d '{"token":"<TOKEN-DEL-PASO-3>","new_password":"otra123"}'
# → 400
```

## Pruebas rápidas

```bash
# Health check (público)
curl http://localhost:8000/health

# Obtener token primero
TOKEN=$(curl -s -X POST "http://localhost:8000/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@healthcore.com","password":"secret123"}' \
  | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

# Listar clínicas (protegido)
curl http://localhost:8000/clinics \
  -H "Authorization: Bearer $TOKEN" | python3 -m json.tool

# Clínicas en Reino Unido (protegido)
curl http://localhost:8000/clinics/country/GB \
  -H "Authorization: Bearer $TOKEN" | python3 -m json.tool

# KPIs de Compliance (protegido)
curl http://localhost:8000/departments/compliance/kpis \
  -H "Authorization: Bearer $TOKEN" | python3 -m json.tool

# --- Inventario (requiere DATABASE_URL configurada y seed_inventory.py ejecutado) ---

# Listar insumos médicos
curl http://localhost:8000/inventory/products \
  -H "Authorization: Bearer $TOKEN" | python3 -m json.tool

# Crear un insumo
curl -s -X POST "http://localhost:8000/inventory/products" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "sku": "GAUZE-4X4",
    "name": "Gauze 4x4",
    "description": "Sterile gauze 4x4 inches",
    "category": "Wound Care",
    "unit": "box",
    "minimum_stock": 10,
    "unit_price": 5.99
  }' | python3 -m json.tool

# Registrar orden de entrada (aumenta stock)
PRODUCT_ID=1
curl -s -X POST "http://localhost:8000/inventory/products/$PRODUCT_ID/inbound" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"quantity": 100, "received_by": "Admin", "notes": "Initial stock"}' | python3 -m json.tool

# Registrar orden de salida (reduce stock)
curl -s -X POST "http://localhost:8000/inventory/products/$PRODUCT_ID/outbound" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"quantity": 5, "issued_by": "Nurse John", "notes": "Floor restock"}' | python3 -m json.tool

# Listar órdenes
curl "http://localhost:8000/inventory/orders" \
  -H "Authorization: Bearer $TOKEN" | python3 -m json.tool

# SKU duplicado → 409
curl -s -o /dev/null -w "HTTP %{http_code}" -X POST "http://localhost:8000/inventory/products" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"sku": "GAUZE-4X4", "name": "Duplicate", "category": "Wound Care", "unit": "box", "minimum_stock": 1, "unit_price": 1.0}'
# → 409
```

---

## Variables de entorno

| Variable | Descripción | Valor por defecto |
|----------|-------------|-------------------|
| `JWT_SECRET_KEY` | Clave secreta para firmar JWT | `change-me-in-production` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Minutos de validez del token | `30` |
| `JWT_ALGORITHM` | Algoritmo de firma JWT | `HS256` |
| `TINYDB_PATH` | Ruta al archivo JSON de TinyDB | `./data/tinydb.json` |
| `CORS_ORIGINS` | Orígenes permitidos (CORS) | `*` |
| `RESEND_API_KEY` | API Key de Resend para envío de emails transaccionales | `""` (sin clave: los emails se simulan en consola) |
| `RESET_TOKEN_EXPIRE_MINUTES` | Minutos de validez del token de reset de contraseña | `30` |
| `DATABASE_URL` | URL de conexión a Supabase PostgreSQL (usar esquema `postgresql+psycopg2://`) | — |

> **Nota:** `DATABASE_URL` debe usar el esquema `postgresql+psycopg2://` (no `postgresql://`) porque SQLAlchemy 2.1 usa psycopg v3 por defecto, y la conexión requiere explícitamente psycopg2.

---

## Datos de negocio

Todos los datos servidos por la API provienen de `CONTEXT.md` en la raíz del monorepo:
- 12 clínicas (9 US, 3 UK) con direcciones, teléfonos y horarios reales
- 7 departamentos con responsables, KPIs y problemas documentados
- Métricas operativas (no-show rate, denial rate, tiempo de contratación, etc.)

Los datos de **usuarios y perfiles** se almacenan exclusivamente en **TinyDB** (tablas `users` y `profiles` dentro de `data/tinydb.json`).

---

## Testing

El conjunto de pruebas consta de **76 tests** que cubren autenticación, CRUD de usuarios/perfiles, datos de negocio e inventario.

```bash
# Ejecutar todos los tests
cd services/api
uv run pytest -v

# Tests específicos de inventario (23 tests)
uv run pytest tests/backoffice/test_inventory.py -v

# Tests de autenticación
uv run pytest tests/test_auth.py -v

# Con cobertura
uv run pytest --cov=app -v
```

### Tests de inventario

Los 23 tests del módulo de inventario verifican:

| Test | Descripción |
|------|-------------|
| `test_list_products_empty` | Listar productos cuando no hay ninguno |
| `test_create_product` | Crear un insumo médico válido |
| `test_create_product_duplicate_sku` | SKU duplicado → 409 |
| `test_get_product` | Obtener insumo por ID |
| `test_get_product_not_found` | ID inexistente → 404 |
| `test_update_product` | Actualizar nombre y precio |
| `test_update_product_not_found` | Actualizar ID inexistente → 404 |
| `test_inbound_order` | Registrar orden de entrada (aumenta stock) |
| `test_inbound_order_product_not_found` | Entrada con producto inexistente → 404 |
| `test_outbound_order` | Registrar orden de salida (reduce stock) |
| `test_outbound_order_product_not_found` | Salida con producto inexistente → 404 |
| `test_list_orders_empty` | Listar órdenes cuando no hay ninguna |
| `test_list_orders_after_transactions` | Listar órdenes después de movimientos |
| `test_list_orders_filter_by_type` | Filtrar órdenes por tipo (inbound/outbound) |

---

## Documentación

- `docs/ARCHITECTURE_PROPOSAL.md` — Propuesta de arquitectura detallada (monolito modular, capas, decisiones técnicas)
- `CONTEXT.md` — Briefing completo de HealthCore
- `memory-bank/` — Project brief, technical context y progreso
# HealthCore Central API

> **Ruta:** `services/api/`  
> API centralizada de HealthCore, construida con FastAPI + TinyDB + JWT Auth.

---

## Propósito

Proporcionar una API unificada que exponga datos de pacientes, citas, facturación, clínicas, personal y **proveedores (suppliers)** de HealthCore, consumiendo desde los sistemas EHR existentes y sirviendo a los frontends (web pública, backoffice, talent pipeline tracker).

---

## Stack

| Componente         | Tecnología                                       |
|--------------------|--------------------------------------------------|
| Framework          | **FastAPI** (Python 3.11+)                       |
| Base de datos      | **TinyDB** (JSON embebido, migración a Postgres planificada) |
| Validación         | **Pydantic v2** con Enums, field validators y modelos separados input/response |
| Documentación      | Swagger UI (OpenAPI) en `/docs`                  |
| Ejecución          | `uv run --package api uvicorn app.main:app --reload` |

---

## Arquitectura: Monolito modular por capas

La API sigue una **arquitectura en capas** dentro de un **monolito modular**, donde cada dominio de negocio vive en su propio módulo con separación clara de responsabilidades.

```
┌─────────────────────────────────────────────────────────────┐
│                     FASTAPI APPLICATION                      │
├─────────────────────────────────────────────────────────────┤
│                     main.py (composición)                     │
│  ┌─────────────────────────────────────────────────────────┐ │
│  │                    ROUTER LAYER                          │ │
│  │  (Contratos HTTP, validación, dependencias de seguridad) │ │
│  │                                                          │ │
│  │  /auth     /users    /profiles   /clinics   /departments │ │
│  └────────────────────────┬────────────────────────────────┘ │
│                           │                                  │
│  ┌────────────────────────▼────────────────────────────────┐ │
│  │                   SERVICE LAYER                          │ │
│  │   (Reglas de negocio, transiciones, coordinación)        │ │
│  │                                                          │ │
│  │  AuthService  UserService  ProfileService                │ │
│  └────────────────────────┬────────────────────────────────┘ │
│                           │                                  │
│  ┌────────────────────────▼────────────────────────────────┐ │
│  │                 REPOSITORY LAYER                         │ │
│  │   (Persistencia — TinyDB para User/Profile)              │ │
│  │                                                          │ │
│  │  UserRepository  ProfileRepository                       │ │
│  └────────────────────────┬────────────────────────────────┘ │
│                           │                                  │
│  ┌────────────────────────▼────────────────────────────────┐ │
│  │              INFRASTRUCTURE / CORE LAYER                 │ │
│  │   (Seguridad, configuración, errores, base de datos)    │ │
│  │                                                          │ │
│  │  settings.py  security.py  errors.py  tinydb.py          │ │
│  └─────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────┘

         ┌──────────────────────────────┐
         │        PERSISTENCIA          │
         │                              │
         │  TinyDB ── users.json        │
         │        ── profiles.json      │
         │                              │
         │  Memoria ── clinics, depts   │
         └──────────────────────────────┘
```

### Capas

| Capa | Responsabilidad |
|------|----------------|
| **Router** | Valida contratos HTTP, aplica dependencias (`get_current_user`), invoca servicios y mapea respuestas |
| **Service** | Contiene las reglas de negocio: hashing de contraseñas, verificación de duplicados, autorización por rol |
| **Repository** | Operaciones CRUD contra TinyDB; encapsula el acceso a datos |
| **Core** | Configuración tipada (`settings.py`), seguridad JWT y bcrypt (`security.py`), excepciones reutilizables (`errors.py`), instancia de TinyDB (`tinydb.py`) |

### Flujo de autenticación

```
Cliente                    API (FastAPI)
  │                           │
  │  POST /auth/login         │
  │  {email, password}        │
  │ ───────────────────────►  │
  │                           ├── AuthService.authenticate()
  │                           │     ├── UserRepository.get_by_email()
  │                           │     └── bcrypt.checkpw()
  │                           ├── create_access_token(subject=user_id)
  │  ◄─────────────────────── │
  │  {access_token,           │
  │   token_type: "bearer"}   │
  │                           │
  │  GET /clinics             │
  │  Authorization:           │
  │  Bearer <token>           │
  │ ───────────────────────►  │
  │                           ├── Depends(get_current_user)
  │                           │     ├── decode_access_token()
  │                           │     ├── UserRepository.get_by_id()
  │                           │     └── verifica is_active
  │                           ├── (ruta protegida continúa)
  │  ◄─────────────────────── │
  │  200 OK + datos           │
```

---

## Estructura del proyecto

```
services/api/
├── .env                          # Variables de entorno local
├── .env.example                  # Plantilla de variables de entorno
├── main.py                       # Compatibilidad: reexporta app.main:app
├── seed.py                       # Carga inicial de proveedores
├── pyproject.toml                # Proyecto Python (uv)
├── README.md                     # Este archivo
├── data/
│   ├── tinydb.json               # Usuarios y perfiles (auto-creada)
│   └── suppliers.json            # Proveedores (auto-creada)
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
    │   └── errors.py             # Helpers HTTPException (401, 403, 404, 409)
    │
    ├── db/                       # ▲ Capa de persistencia
    │   ├── __init__.py
    │   ├── cli.py                # CLI: uv run init-db
    │   └── tinydb.py             # Singleton TinyDB + init_db() + get_table()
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
    │   └── profiles/             # Perfiles vinculados 1:1 a usuarios
    │       ├── schemas.py        # ProfileCreate, ProfileUpdate, ProfileResponse
    │       ├── repository.py     # TinyDB: operaciones por user_id
    │       ├── service.py        # Lógica de perfil + auto-creación
    │       └── router.py         # GET/PUT /profiles/me
    │
    ├── models/                   # Schemas compartidos (legacy)
    │   ├── __init__.py
    │   ├── schemas.py            # ClinicLocation, Department, HealthResponse
    │   └── suppliers.py          # Supplier schemas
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

### Inventario de suministros médicos (protegido)

| Método | Ruta | Auth | Descripción |
|--------|------|------|-------------|
| `GET` | `/inventory/products` | ✅ | Listar productos con `current_stock` y `min_stock` |
| `GET` | `/inventory/products/{id}` | ✅ | Detalle de un producto (404 si no existe) |
| `POST` | `/inventory/orders/inbound` | ✅ | Registrar entrada (suma stock, 201) |
| `POST` | `/inventory/orders/outbound` | ✅ | Registrar salida (resta stock; 400 si el stock es insuficiente) |
| `GET` | `/inventory/orders` | ✅ | Historial de pedidos (más recientes primero) |

`seed.py` carga productos iniciales en la tabla TinyDB `inventory_products` si está vacía.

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
| `token_hash` | `str` | SHA-256 hash del token (no se almacena en texto plano) |
| `expires_at` | `str` | ISO 8601 timestamp de expiración |
| `used` | `bool` | `false` por defecto; se marca `true` tras el primer uso |

---

## Seguridad

- **JWT stateless** — no se usan sesiones ni cookies
- **Contraseñas hasheadas** con bcrypt — nunca se almacenan en texto plano
- **Token JWT** firmado con HS256; contiene `sub` (user_id), `iat` y `exp`
- **Expiración configurable** mediante variable de entorno `ACCESS_TOKEN_EXPIRE_MINUTES`
- **Protección por rol** — acceso restringido según `admin`, `manager` o `user`
- **Todas las rutas de negocio protegidas** — solo `/health`, `/auth/login`, `POST /auth/forgot-password`, `POST /auth/reset-password` y `POST /users` son públicas
- **Reset tokens de un solo uso** — se almacenan como SHA-256 hash y se invalidan tras el primer uso o expiración
- **Anti-enumeración** — `POST /auth/forgot-password` siempre retorna 200, tanto si el email existe como si no
- **401** para solicitudes no autenticadas; **403** para acceso no autorizado; **409** para conflictos (email duplicado)

---

## Prerrequisitos

- Python 3.14+
- [uv](https://docs.astral.sh/uv/) (gestor de paquetes, recomendado) o `pip`
- Node.js 20+ y npm (necesarios solo si ejecutas también los frontends)

> **Codespace nuevo desde cero:** consulta la sección [Preparación inicial](#preparación-inicial) abajo si es tu primera vez abriendo el repositorio.

## Preparación inicial (Codespace nuevo)

Si abriste este repositorio por primera vez, sigue estos pasos antes de ejecutar la API:

### 1. Verifica las herramientas

```bash
python3 --version   # debe ser 3.14+
uv --version        # debe responder sin error
```

Si `uv` no está instalado:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
source "$HOME/.local/bin/env"
```

### 2. Instala las dependencias (workspace Python)

```bash
# Desde la raíz del monorepo
cd /workspaces/luemartinezro-ai-engineering-company-project-monorepo
uv sync
```

### 3. (Opcional) Inicializa la base de datos local

Si arrancas la API por primera vez, la base de datos TinyDB se crea automáticamente. Para sembrar datos de prueba:

```bash
# Desde services/api/
cd services/api
uv run python seed.py
```

O bien:

```bash
# Desde la raíz
uv run --package api python seed.py
```

### 4. Verifica que la API arranca

```bash
cd services/api
uv run --package api uvicorn app.main:app --reload --port 8000
```

Luego abre http://localhost:8000/health — debe responder `{"status": "ok", "version": "0.2.0"}`.

---

## Cómo ejecutar

### En desarrollo (con recarga automática)

```bash
cd services/api
uv run --package api uvicorn app.main:app --reload --port 8000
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
  │  2. Se almacena como SHA-256 hash   │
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

## Pruebas rápidas (endpoints legacy - ahora protegidos)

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

---

## Datos de negocio

Los datos provienen de dos fuentes:
- **`CONTEXT.md`** en la raíz del monorepo: clínicas, departamentos, métricas operativas.
- **`Company-BRIEFING.md`** en la raíz del monorepo: proveedores iniciales, categorías, estados permitidos.

### Proveedores iniciales (12)

| Proveedor                   | País  | Categorías                        | Tarifa  | Estado     |
|-----------------------------|-------|-----------------------------------|---------|------------|
| MedSupply Texas LLC         | US    | Medical Supplies                  | $250.00 | active     |
| PharmaCare Solutions        | US    | Pharmaceuticals                   | $480.00 | active     |
| HealthTech Equipment        | US    | Medical Equipment                 | $1,200.00 | active   |
| CloudMed IT Services        | UK    | IT Services                       | $350.00 | active     |
| OfficePro Admin Supplies    | US    | Administrative                    | $85.00  | active     |
| UK Pharma Distributors      | UK    | Pharmaceuticals                   | $420.00 | active     |
| GlobalScan Imaging          | US    | Medical Equipment, IT Services    | $950.00 | suspended  |
| London Medical Supplies     | UK    | Medical Supplies                  | $195.00 | active     |
| Atlantic Healthcare IT      | US    | IT Services                       | $600.00 | active     |
| CleanCare Administrative    | UK    | Administrative                    | $65.00  | suspended  |
| Florida Pharma Group        | US    | Pharmaceuticals                   | $510.00 | active     |
| Manchester MedEquipment     | UK    | Medical Equipment                 | $875.00 | active     |

Los datos de **usuarios y perfiles** se almacenan exclusivamente en **TinyDB** (tablas `users` y `profiles` dentro de `data/tinydb.json`).

---

## Documentación

- `docs/ARCHITECTURE_PROPOSAL.md` — Propuesta de arquitectura detallada (monolito modular, capas, decisiones técnicas)
- `CONTEXT.md` — Briefing completo de HealthCore
- `memory-bank/` — Project brief, technical context y progreso

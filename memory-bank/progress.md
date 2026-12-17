# Progress — HealthCore Digital

> Estado actual del desarrollo, decisiones recientes y próximos pasos.
> Actualizado: 2026-12-17

---

## 🟢 Leyenda

- ✅ Completado
- 🔄 En progreso
- ⬜ Pendiente
- ❌ Bloqueado

---

## Hito 1: Web Pública Corporativa ✅

**Objetivo:** Sitio web bilingüe profesional con landing page y formulario de contacto para pacientes.

### Deliverables

| Archivo | Descripción | Estado |
|---------|-------------|--------|
| `uis/website/app/page.tsx` y `app/es/page.tsx` | Landing pages en inglés y español (rutas `/` y `/es`) | ✅ |
| `uis/website/app/application/page.tsx` y `app/es/application/page.tsx` | Formularios de consulta demo bilingües | ✅ |
| `uis/website/app/utilities/page.tsx` y `app/es/utilities/page.tsx` | Showcase bilingüe de utilidades del Hito 2 | ✅ |
| `index.html`, `index.es.html`, `application.html`, `application.es.html` | Archivos HTML de la raíz eliminados tras migrar sus funciones a Next.js | ✅ |

### Decisiones tomadas
- (Histórica, supersedida) Tailwind CSS vía CDN para estilos; el estándar vigente exige Next.js para todo frontend (ver `techContext.md` y `.agents/rules/frontend-nextjs.md`).
- Archivos separados por idioma (no toggle JS)
- Schema.org structured data para SEO
- Validación con mensajes localizados por idioma
- Migración completada: el sitio público soportado ahora es `uis/website` (Next.js App Router); el formulario solo valida en el navegador y no envía ni persiste datos.
- El showcase de utilidades en `/utilities` y `/es/utilities` reutiliza los modelos y funciones de `src/`, incluyendo claims, citas sin asistencia, búsquedas, CME, validaciones y umbrales.

### Ver más
- [README_MILESTONE1.md](../README_MILESTONE1.md)

---

## Hito 2: Modelos de Dominio ✅

**Objetivo:** Interfaces TypeScript para las entidades de negocio de HealthCore.

### Deliverables

| Archivo | Descripción | Estado |
|---------|-------------|--------|
| `src/types/models.ts` | Interfaces: Claim, Appointment, Clinician, Location | ✅ |
| `src/utils/collections.ts` | Utilidades de colecciones | ✅ |
| `src/utils/search.ts` | Utilidades de búsqueda | ✅ |
| `src/utils/validations.ts` | Validaciones reutilizables | ✅ |
| `src/utils/transformations.ts` | Transformaciones de datos | ✅ |
| `packages/shared/types/index.ts` | Tipos base compartidos | ✅ |

### Tipos definidos
- `ServiceType`, `ClaimStatus`, `DenialReason`, `AppointmentStatus`
- `ClinicianRole`, `CMEStatus`
- Interfaces: `ClinicLocation`, `Clinician`, `PatientAppointment`, `InsuranceClaim`, `CMERecord`

---

## Hito 3: Talent Pipeline Tracker ✅

**Objetivo:** Frontend Next.js para gestión de candidatos (campaña Executive Assistant).

### Deliverables

| Componente | Estado |
|-----------|--------|
| `uis/talent-pipeline-tracker/` | ✅ Aplicación Next.js completa |
| Candidate List con búsqueda y filtros | ✅ |
| Candidate Detail con edición inline | ✅ |
| Notas internas (CRUD) | ✅ |
| Formulario de registro de candidatos | ✅ |
| Manejo de estados: loading, error, empty | ✅ |

### API consumida
- `https://playground.4geeks.com/tracker/api/v1`

### Fix de navegación y API (2026-11-07)

- El enlace Careers ahora deriva el puerto 3003 en Codespaces, usa localhost en desarrollo local y permite `NEXT_PUBLIC_TALENT_TRACKER_URL` como override.
- El cliente del tracker usa la URL oficial como fallback cuando `NEXT_PUBLIC_API_URL` no está configurada. La API respondió y reportó 103 candidatos; no se añadieron datos dummy.
- Los hooks de candidatos, detalle y notas reflejan la petición vigente, cancelan respuestas obsoletas y permiten reintentos sin actualizaciones síncronas desde efectos.
- Verificados builds de website y tracker, rutas HTTP `/, /utilities, /es/utilities` y `/`, y el enlace Careers en el HTML servido.

---

## Hito 4: Gestión de Proveedores (Supplier Directory) ✅

**Objetivo:** Backend API REST + Frontend Next.js para el directorio de proveedores de HealthCore, permitiendo CRUD con filtros por país, categoría y estado.

### Deliverables — Backend (FastAPI + TinyDB)

| Archivo | Descripción | Estado |
|---------|-------------|--------|
| `services/api/pyproject.toml` | Configuración uv con dependencias declaradas | ✅ |
| `services/api/app/models/suppliers.py` | Schemas Pydantic v2: enums, modelos Create/Response/Document | ✅ |
| `services/api/app/database.py` | Wrapper TinyDB: suppliers_table, count, is_empty | ✅ |
| `services/api/seed.py` | Carga inicial de 12 proveedores (idempotente) | ✅ |
| `services/api/app/routers/suppliers.py` | Router con 6 endpoints CRUD + filtros | ✅ |
| `services/api/app/main.py` | Entrypoint FastAPI con router registrado | ✅ |

### Deliverables — Frontend (Next.js + Tailwind)

| Archivo | Descripción | Estado |
|---------|-------------|--------|
| `uis/backoffice/app/suppliers/page.tsx` | Página de directorio de proveedores | ✅ |
| `uis/backoffice/app/layout.tsx` | Navbar con enlace "Suppliers" | ✅ |

### Modelo de datos

| Campo | Tipo | Validación |
|-------|------|------------|
| `id` | `int` (auto-generado) | — |
| `name` | `string` | Obligatorio |
| `country` | `string` | Solo `US` o `UK` |
| `categories` | `list[SupplierCategory]` | 5 categorías válidas (ver abajo) |
| `rate` | `float` | Debe ser > 0 |
| `status` | `SupplierStatus` | `active` o `suspended` |
| `updated_at` | `datetime` (UTC) | Auto-asignado al crear y al actualizar rate |

### Categorías de proveedor

| Categoría | Descripción |
|-----------|-------------|
| `MEDICAL_SUPPLIES` | Suministros médicos |
| `PHARMACEUTICALS` | Productos farmacéuticos |
| `MEDICAL_EQUIPMENT` | Equipamiento médico |
| `IT_SERVICES` | Servicios de TI |
| `ADMINISTRATIVE` | Servicios administrativos |

### Endpoints de la API

| Método | Ruta | Descripción |
|--------|------|-------------|
| `POST` | `/suppliers` | Crear nuevo proveedor (201) |
| `GET` | `/suppliers` | Listar proveedores (filtros opcionales: `country`, `category`, `status`) |
| `GET` | `/suppliers/{id}` | Obtener proveedor por ID (404 si no existe) |
| `PATCH` | `/suppliers/{id}/rate` | Actualizar rate (422 si <= 0) |
| `PATCH` | `/suppliers/{id}/status` | Cambiar estado (solo `active`/`suspended`) |
| `DELETE` | `/suppliers/{id}` | Eliminar proveedor (204) |

### Seed data (12 proveedores iniciales)

- **8 activos**: MedSupply Texas LLC (US), PharmaCare Solutions (US), HealthTech Equipment (US), CloudMed IT Services (UK), OfficePro Admin Supplies (US), UK Pharma Distributors (UK), London Medical Supplies (UK), Atlantic Healthcare IT (US), Florida Pharma Group (US), Manchester MedEquipment (UK)
- **2 suspendidos US**: GlobalScan Imaging, CleanCare Administrative
- **2 suspendidos UK**: (incluidos en los 12 totales)

### Funcionalidades del frontend

- Tabla completa con todos los proveedores
- Filtros por país (US/UK) y categoría
- Formulario de registro modal/inline
- Edición inline de rate (con confirmación vía input numérico)
- Botones de toggle de estado (active/suspended) con confirmación
- Eliminación con confirmación
- Codificación visual: fondo gris para suspendidos, badges verde/rojo para estado
- Indicadores de carga (disabled state durante operaciones)

### Pruebas realizadas
- ✅ Listar todos los proveedores (GET /suppliers)
- ✅ Filtros por país y categoría
- ✅ GET por ID y 404 para IDs inexistentes
- ✅ POST crea con 201 y validación 422
- ✅ PATCH rate actualiza y registra timestamp
- ✅ PATCH rate inválido devuelve 422
- ✅ PATCH status cambia correctamente
- ✅ PATCH status inválido devuelve 422
- ✅ DELETE devuelve 204 con confirmación
- ✅ DELETE en ID inexistente devuelve 404
- ✅ Seed idempotente (se salta si ya hay datos)
- ✅ Compilación frontend exitosa (Next.js build)

### Decisiones técnicas
- TinyDB como base de datos embebida (sin servidor externo)
- Pydantic v2 para doble validación (API input + seed)
- `uv run python seed.py` para cargar datos iniciales
- `window.confirm` no es estándar → se usa `confirm()` nativo de JS
- Edición inline de rate en lugar de `window.prompt` (no estándar)
- Tailwind CSS via PostCSS (configuración existente del backoffice)

---

## Infraestructura de agente ✅

### Banco de memoria (`memory-bank/`)

| Archivo | Estado |
|---------|--------|
| `memory-bank/projectbrief.md` | ✅ Descripción del negocio, objetivos, organigrama |
| `memory-bank/techContext.md` | ✅ Stack, ADRs, restricciones, paleta cromática |
| `memory-bank/progress.md` | ✅ Estado actual del desarrollo |

### Configuración de agente (`.agents/`)

| Archivo | Estado |
|---------|--------|
| `.agents/rules/tailwind-cdn.md` | ✅ Regla: Tailwind CDN, sin CSS propio, sin estilos inline |
| `.agents/skills/website-audit/SKILL.md` | ✅ Skill: auditoría de páginas web (6 checks, criterios de aceptación) |

### Documentación raíz

| Archivo | Estado |
|---------|--------|
| `AGENTS.md` | ✅ Protocolo de 6 pasos, lectura obligatoria, zonas protegidas |

### Frontend `uis/`

| Proyecto | Estado |
|---------|--------|
| `uis/website/` | ✅ Landing pages (EN/ES) + formularios (EN/ES) migradas desde raíz |
| `uis/backoffice/` | ✅ Dashboard Next.js con KPIs reales de CONTEXT.md |

### Backend `services/`

| Proyecto | Estado |
|---------|--------|
| `services/api/` | ✅ FastAPI funcional — 7 endpoints verificados |

---

## Incident Analyzer (HealthCore) ✅

**Objetivo:** procesar el CSV de incidencias de pacientes (`data/incidents-healthcore.csv`) y producir el resumen de métricas definido en el BRIEFING.

### Deliverables

| Archivo | Descripción | Estado |
|---------|-------------|--------|
| `services/api/app/analyzer.py` | Lógica compartida: carga tolerante a delimitador, validación, métricas | ✅ |
| `scripts/analyze.py` | CLI: reporte formateado + export a `data/results.csv` | ✅ |
| `services/api/app/routers/incidents.py` | `POST /api/incidents/analyze`, `GET /api/incidents/results/export` | ✅ |
| `uis/backoffice/app/incidents/page.tsx` | Página de subida y visualización del análisis | ✅ |
| `data/incidents-healthcore.csv` | Input normalizado a comas (estándar del BRIEFING) | ✅ |
| `data/results.csv` | Output separado por comas (`metric,value,percentage`) | ✅ |

### Fix: verificación de CSV con delimitadores (2026-10-28)

- **Problema:** el parser estaba fijado a tabulaciones (`delimiter="\t"`). Los CSV separados por comas se leían como una sola columna → todos los registros marcados inválidos → reporte en 0.
- **Solución:** detección automática de delimitador con `try-except` (`csv.Sniffer` + fallbacks), mapeo de columnas por nombre de cabecera y reconstrucción de filas separadas por espacios (ancladas en el esquema).
- **Resultado:** acepta comas, tabulaciones y espacios; los tres formatos producen los valores exactos del BRIEFING (100 / 94 válidos / 6 inválidos, avg 3.58).
- **Input corregido:** se eliminó una columna fantasma inicial y se convirtió de tabs a comas.

### Reubicación de archivos CSV (2026-11-07)

- Los archivos de entrada y salida se mantienen en `data/`; el CLI usa esas rutas por defecto y acepta una ruta de entrada opcional.
- Verificada la salida del análisis: 100 registros, 94 válidos, 6 inválidos y promedio de satisfacción 3.58.

## Consolidación estructural (2026-11-07)

- `services/api/app/main.py` es la única aplicación FastAPI; `services/api/main.py` queda como reexportación de compatibilidad.
- El seeder y el router utilizan los módulos de proveedores bajo `app/`; se retiraron los módulos planos duplicados.
- La gestión de proveedores queda concentrada en `uis/backoffice`; se eliminó `uis/application` y las copias estáticas del sitio dentro de `uis/backoffice/public/`.
- Se conservan las páginas heredadas de `uis/website/` y `src/`; se eliminó el scaffold `services/api/src/api/` y `pyproject.toml` configura `uv_build` para empaquetar el módulo `app`.
- Python se administra desde un workspace `uv` raíz con `services/api/` como miembro y un único `uv.lock`; se retiraron el lock anidado, `requirements.txt`, la metadata Node vacía y el paquete Python raíz de plantilla.
- `uv lock --check`, `uv sync`, el build del wheel de API, `/health`, `/openapi.json` y el análisis del CSV pasaron. Las apps Next.js mantienen sus propios proyectos npm.

## Backoffice: autenticación, perfil y enlaces dinámicos (2026-11-20)

- Añadida ruta `/auth/register` para crear cuentas estándar mediante `POST /users`; no se envía rol desde el cliente. Login y registro se enlazan entre sí y la navegación ofrece acceso a ambos sin sesión.
- La navegación cliente consulta `sessionStorage` solo después de hidratar, evitando que el estado del token cambie el HTML inicial. Añade enlaces de perfil/cambio de contraseña y cierre de sesión cuando hay token.
- Añadida `/account/profile`: consulta `GET /profiles/me` al entrar; guarda con `PUT`, actualiza el estado con su respuesta y vuelve a consultar `GET` para confirmar los datos sin recarga.
- Los enlaces a la web pública usan `NEXT_PUBLIC_WEBSITE_URL` o derivan el puerto 3002 para localhost/Codespaces. La derivación del API de Codespaces ya reemplaza cualquier sufijo de puerto, no solo 3000.
- Validación: `npm run build` completó incluyendo registro/perfil. `npm run lint` sigue bloqueado por un error circular en la configuración ESLint/`eslint-config-next` existente. El reporte inicial no indicó ruta ni mensaje exacto de hidratación; se eliminó el posible mismatch de auth de navegación, pero la causa histórica debe confirmarse con el mensaje de consola original.

---

## Hito 5: Backoffice — Gestión de inventario ✅ (2026-12-17)

- **Dominio:** "productos" = suministros médicos (`name`, `sku`, `unit`, `category`, `supplier`, `min_stock`, `current_stock`). El BRIEFING no define entidad de producto; decisión confirmada con el desarrollador. `supplier` es el nombre (string) de un proveedor sembrado, no un FK.
- **Backend:** `services/api/app/models/inventory.py`, `app/routers/inventory.py` (prefijo `/inventory`, todo protegido con `get_current_user`). Tablas TinyDB `inventory_products` e `inventory_orders`. Salida con stock insuficiente → 400 con `detail` legible. `user_uuid` = id entero del usuario como string (no hay UUID en el modelo de usuario). Seed de 7 productos en `seed.py`. Tests: `tests/test_inventory.py` (6 ✅; requiere `uv sync --all-groups`).
- **Frontend:** `uis/backoffice/lib/inventory.ts` centraliza las llamadas (Bearer de `sessionStorage`, `ApiError` con el `detail` de la API, 401 → limpia token y redirige a `/login`). No usa `authFetch` porque éste oculta el mensaje de la API. Override opcional `NEXT_PUBLIC_INVENTORY_API_URL`; por defecto usa el proxy `/api/healthcore`.
- **Rutas:** `/backoffice/inventory/products` (umbrales: 0 rojo, ≤ `min_stock` ámbar, resto verde), `/backoffice/inventory/orders/inbound`, `/backoffice/inventory/orders/outbound` (stock disponible reactivo, aviso cliente si cantidad > stock, 400 inline bajo cantidad), `/backoffice/inventory/orders` (solo lectura). Protección vía `ClientLayout`/`AuthGuard` existentes.
- **Validación:** `npx tsc --noEmit` limpio. ESLint sigue bloqueado por el error circular de configuración existente.

---

## Hito 3: Testing Infrastructure ✅

**Objetivo:** Implementar pytest tests unitarios para autenticación (AUTH-088), backoffice (API-042) y Jest tests para utilidades frontend (FE-019).

### Deliverables

| Archivo | Descripción | Estado |
|---------|-------------|--------|
| `TESTING.md` | Guía completa de testing con casos, cobertura y cómo ejecutar | ✅ |
| `services/api/tests/conftest.py` | Fixtures compartidas con TinyDB in-memory, TestClient, usuarios y datos semilla | ✅ |
| `services/api/tests/auth/test_login.py` | 5 tests: login success, inactive, invalid password, nonexistent, empty | ✅ |
| `services/api/tests/auth/test_auth_me.py` | 4 tests: authenticated, no token, invalid token, expired token | ✅ |
| `services/api/tests/auth/test_forgot_password.py` | 3 tests: known email, unknown email (no enumeration), invalid email | ✅ |
| `services/api/tests/auth/test_reset_password.py` | 4 tests: valid token, token reuse, invalid token, short password | ✅ |
| `services/api/tests/auth/test_change_password.py` | 4 tests: success, wrong current, short new, unauthenticated | ✅ |
| `services/api/tests/backoffice/test_suppliers.py` | 16 tests: CRUD + validaciones (country, rate, status, name) | ✅ |
| `services/api/tests/backoffice/test_incidents.py` | 17 tests: CRUD + lifecycle transitions + summary | ✅ |
| `uis/backoffice/__tests__/validateClaim.test.ts` | 9 tests: business rules para validateClaim | ✅ |
| `uis/backoffice/__tests__/calculateDenialRate.test.ts` | 5 tests: denial rate calculation | ✅ |
| `uis/backoffice/__tests__/findClaimById.test.ts` | 7 tests: linear search edge cases | ✅ |

### Resultados de cobertura

| Módulo | Cobertura |
|--------|-----------|
| `app.modules.auth.router` | 100% |
| `app.modules.auth.service` | 98% |
| `app.modules.auth.repository` | 97% |
| `app.modules.auth.schemas` | 100% |
| `app.core.security` | 92% |
| `app.routers.suppliers` | 81% |
| `app.routers.incident_manager` | 96% |
| `app.models.suppliers` | 95% |
| `app.models.incident` | 100% |
| `app.db.incidents` | 82% |

### Resumen de tests

- **53** pytest tests (API) — todos pasando
- **21** Jest tests (frontend) — todos pasando
- **Total: 74 tests**

### Decisiones técnicas
- TinyDB `MemoryStorage` (clase, no instancia) para aislamiento por test
- Fixtures `autouse` para resetear DB antes de cada test
- TestClient de FastAPI (httpx subyacente) para test HTTP sin servidor real
- ts-jest + next/jest para compilar TypeScript en tests frontend
- Import paths relativos desde backoffice `__tests__/` hasta `src/` raíz

---

## Infraestructura y configuración de despliegue

| Entregable | Estado |
|------------|--------|
| [docs/DEPLOYMENT.md](../docs/DEPLOYMENT.md) | Borrador completado; pendiente de revisión y aprobación del CTO |

- Incluye detalles de configuración de servidor, base de datos, dominios, SSL, entorno y despliegue continuo.
- Define roles y permisos, copias de seguridad, monitoreo y escalado.
- Verificados enlaces locales y cierre de bloques Markdown. No se implementó código ni se aprobaron nuevos ADRs.

---

## Propuesta de arquitectura de backend

| Entregable | Estado |
|------------|--------|
| [docs/ARCHITECTURE_PROPOSAL.md](../docs/ARCHITECTURE_PROPOSAL.md) | Borrador documental completado; pendiente de revisión y aprobación del CTO |

- Requisitos definidos por `prompt.md`; `CONTEXT-company.md` aporta contexto, sin ejecutar sus solicitudes del Talent Pipeline Tracker.
- Recomienda monolito modular FastAPI en capas, dominios, contratos API, separación frontend/backend, persistencia, autorización y auditoría.
- Incluye investigación oficial de FastAPI y Next.js, riesgos, evolución y decisiones pendientes.
- Verificados cobertura de requisitos, enlaces locales y cierre de bloques Markdown. No se implementó código ni se aprobaron nuevos ADRs.

---

## Próximos pasos previstos

1. **Mantenimiento del banco de memoria:**
   - Actualizar `progress.md` cada vez que el proyecto evolucione
   - Reflejar nuevas decisiones de arquitectura en `techContext.md`

2. **Nuevas features (módulos siguientes):**
   - Implementar agentes de IA en `agents/`
   - Crear skills reutilizables en `skills/`
   - Conectar MCP servers en `mcps/`
   - Automatizar flujos con n8n en `workflows/`

---

## Notas y decisiones registradas

| Fecha | Decisión |
|-------|----------|
| 2026-10-28 | **Fix Incident Analyzer:** parser de CSV tolerante a delimitador (comas/tabs/espacios) con detección automática + mapeo por nombre de columna; input `data/incidents-healthcore.csv` normalizado a comas; `data/results.csv` regenerado. |
| 2026-10-26 | **Fix backoffice:** la URL de la API (`http://localhost:8000` hardcodeada) se reemplazó por resolución dinámica en `uis/backoffice/lib/api.ts` + override `NEXT_PUBLIC_API_URL`. Funciona en local, Codespaces y despliegues (ADR-007). |
| 2026-10-14 | Borrador de propuesta de arquitectura backend creado en `docs/ARCHITECTURE_PROPOSAL.md`; nuevas decisiones pendientes de aprobación, sin cambios al backend |
| 2026-10-02 | Creación del banco de memoria (`memory-bank/`) con contexto de negocio, técnico y progreso |
| 2026-10-02 | Separación de configuración de agente (`.agents/`) vs código de producto (`agents/`, `skills/`) |
| 2026-10-02 | ADR-001 a ADR-006 documentados en techContext.md |
| 2026-10-02 | Paleta cromática HealthCore formalizada con clases `brand-50` a `brand-800` |
| 2026-10-02 | Migración completa de website a `uis/website/` con estructura bilingüe |
| 2026-10-02 | Creación de `uis/backoffice/` con dashboard de KPIs departamentales |
| 2026-10-02 | Creación y verificación de `services/api/` con 7 endpoints funcionales |
| 2026-10-02 | Fix: import `clinices` → `clinics` en main.py |
| 2026-10-02 | Fix: fuentes Geist → Google Inter en backoffice layout |
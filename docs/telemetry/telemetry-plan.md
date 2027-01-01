# Telemetry Plan — HealthCore Centralized Incident Manager

> **Document status:** Design document (pre-instrumentation)  
> **Target system:** HealthCore Central API (`services/api`) + Backoffice (`uis/backoffice`)  
> **Author:** HealthCore Digital Team  
> **Date:** 2027-01-01

---

## Table of Contents

1. [Scope and objectives](#1-scope-and-objectives)
2. [Mandatory metrics (from BRIEFING)](#2-mandatory-metrics-from-briefing)
3. [Application flow map](#3-application-flow-map)
4. [Exhaustive event catalogue](#4-exhaustive-event-catalogue)
5. [Event envelope design](#5-event-envelope-design)
6. [Delivery strategy](#6-delivery-strategy)
7. [Throttle and debounce strategy](#7-throttle-and-debounce-strategy)
8. [Risks and exclusions](#8-risks-and-exclusions)
9. [Appendix — Glossary](#9-appendix--glossary)

---

## 1. Scope and objectives

### 1.1 What this plan covers

This telemetry plan identifies every instrumentation opportunity in the HealthCore Centralized Incident Manager application — **the FastAPI backend and the Next.js backoffice** — including its authentication module, incident management lifecycle, supplier directory, CSV analysis workflow, and user profile management.

The plan covers:

- **Business/operational events** — incident creation, status transitions, validation outcomes, summary views, CSV analysis.
- **Authentication events** — login attempts, registration, password changes, session expiry.
- **Performance events** — API response times (server-side).
- **Frontend events** — navigation patterns, workflow abandonment, uncaught errors.
- **Supplier management events** — supplier CRUD operations and rate/status updates.

### 1.2 What this plan does NOT cover

- **Patient-identifying data.** HealthCore operates under HIPAA (USA) and UK GDPR. Telemetry events must **never** contain patient names, dates of birth, medical record numbers, contact details, or free-text incident descriptions/titles. See [Risks and exclusions](#8-risks-and-exclusions).
- **Raw request/response bodies.** Telemetry captures metadata (route, status code, duration) — never the payload body, query parameters that may contain PII, or headers that contain credentials.
- **External integrations.** The EHR systems, billing platforms, and patient portals referenced in the BRIEFING are outside the scope of this telemetry plan. They will need their own plans when HealthCore instruments them.
- **Infrastructure-level telemetry.** CPU, memory, disk I/O, and network metrics are expected to be covered by a separate infrastructure monitoring tool (e.g. CloudWatch, Datadog).

### 1.3 Guiding principle

Every event in this catalogue satisfies the golden rule:

> **"We capture `[event_type]` because we need to know `[hypothesis]`, which allows us to make the decision `[concrete decision]`."**

If an event cannot complete that sentence, it is excluded.

---

## 2. Mandatory metrics (from BRIEFING)

The Company BRIEFING defines the following mandatory requirements. These form the **floor** of this telemetry plan — every single one must be instrumentable from the events designed below.

### 2.1 Incident traceability (James Osei — CTO)

| Requirement | How telemetry addresses it |
|---|---|
| Record what failed, when, at which clinic, and how long it took to resolve | `incident_created`, `incident_status_changed` with branch, category, and timestamps |
| Technology-failure history traceable by time and location | `incident_created` + `incident_status_changed` for `it_system` category events |

### 2.2 Audit readiness (Claire Whitfield — Chief Compliance Officer)

| Requirement | How telemetry addresses it |
|---|---|
| Query incidents by type and date to respond to regulatory audits | All incident events carry `category`, `timestamp`, and `branch` for filtering |
| Compliance breach filter must be immediate to implement | `compliance_breach` category is a first-class field — no text mining needed |

### 2.3 Clinical operations visibility (Dr. Marcus Reid — Director of Clinical Operations)

| Requirement | How telemetry addresses it |
|---|---|
| Know whether any clinic is accumulating clinical or equipment incidents | Aggregate `incident_created` by `branch` + `category` (`clinical_equipment`, `patient_experience`) |

### 2.4 Executive visibility (Dr. Sandra Okonkwo — CEO)

| Requirement | How telemetry addresses it |
|---|---|
| Count of critical open incidents across the network, broken down by country | `incident_created` with status tracking; country derived from `branch` field using the briefing's clinic-to-country mapping |

> ⚠️ **Note on "critical":** The BRIEFING does not define a severity/priority field for incidents. The current data model has no `critical` or `severity` attribute. Until HealthCore defines severity levels, the plan suggests using `compliance_breach` category as a proxy for high-priority incidents, with the explicit understanding that this is an approximation. A severity field should be added in a future iteration.

### 2.5 Seed data validation

The seed script's expected output (94 valid records with the distributions listed in the BRIEFING) serves as an **acceptance test** for the data pipeline, not as runtime telemetry. No telemetry events are needed for the seed process itself, but the `incident_analysis_uploaded` and `incident_analysis_exported` events cover the CSV analysis workflow that operations teams use to validate data.

---

## 3. Application flow map

### 3.1 Incident management flow (primary)

```
┌──────────────────┐     ┌──────────────────┐     ┌───────────────────┐     ┌─────────────────────┐
│ 1. User accesses  │────>│ 2. Authenticate   │────>│ 3. View incident   │────>│ 4. Create / filter  │
│    backoffice     │     │    (login page)   │     │    list/dashboard  │     │    / view incident  │
└──────────────────┘     └──────────────────┘     └───────────────────┘     └─────────────────────┘
                                                                                      │
                                                                                      ▼
┌──────────────────┐     ┌──────────────────┐     ┌───────────────────┐     ┌─────────────────────┐
│ 8. Summary/export│<────│ 7. Resolve /      │<────│ 6. Process         │<────│ 5. Incident creation │
│    reporting     │     │    discard        │     │    (in_progress)   │     │    (with validation) │
└──────────────────┘     └──────────────────┘     └───────────────────┘     └─────────────────────┘
```

### 3.2 Instrumentation points in the flow

| # | Point | Event(s) | Description |
|---|---|---|---|
| 1 | Login attempt | `login_succeeded`, `login_failed` | Track authentication outcomes |
| 2 | Session validated | `session_validated` | Every authenticated API call validates the JWT |
| 3 | Incident list viewed | `incident_list_filtered` | User queries the incident list with filters |
| 4 | Incident detail viewed | `incident_detail_viewed` | User opens a single incident record |
| 5a | Incident creation submitted | `incident_created` | Successful incident creation |
| 5b | Incident validation failed | `incident_validation_failed` | Server rejects the creation (missing/invalid fields) |
| 5c | Status transition rejected | `incident_transition_rejected` | Invalid lifecycle transition attempted |
| 6 | Status transition | `incident_status_changed` | Valid status change (open → in_progress, etc.) |
| 7 | Summary viewed | `incident_summary_viewed` | Aggregated metrics requested |
| 8 | CSV analysis uploaded | `incident_analysis_uploaded` | CSV file uploaded for analysis |

### 3.3 Direct stock / data modification — HealthCore equivalent

The prompt's challenge describes an inventory system where "stock cannot be modified directly." HealthCore's analogous constraint is:

> **Incident status and data cannot be modified outside the defined lifecycle. Direct database writes, invalid status transitions, and attempts to edit incident fields after creation are rejected by the system.**

Therefore, the telemetry includes:
- `incident_transition_rejected` — an invalid status transition was attempted via the API
- `incident_validation_failed` — input validation failed during creation (analogous to a "rejected modification")

---

## 4. Exhaustive event catalogue

### 4.1 Legend

| Column | Meaning |
|---|---|
| **Class** | `M` = mandatory (from BRIEFING), `O` = identified opportunity |
| **Category** | Business, Authentication, Performance, Errors, Navigation, Supplier |
| **Stream/Batch** | S = stream (seconds), B = batch (periodic) |
| **PII** | Whether the event payload contains or could contain PII |

### 4.2 Business / Incident Management events

| # | Event type | Class | Cat. | S/B | PII | Hypothesis | Decision |
|---|---|---|---|---|---|---|---|
| E01 | `incident_created` | M | Business | S | No | We need to know how many incidents are created per day, by category, origin, and branch, and how those counts trend over time | Allocate support and compliance resources; identify clinics accumulating incidents |
| E02 | `incident_status_changed` | M | Business | S | No | We need to know how long incidents spend in each status and whether resolution times meet SLA expectations | Adjust staffing, escalate overdue cases, and refine SLAs by category |
| E03 | `incident_validation_failed` | O | Business | S | No | We need to know which fields users most frequently submit incorrectly, and whether certain categories or origins produce more validation errors | Improve form UX, provide better defaults, and add field-level guidance |
| E04 | `incident_transition_rejected` | O | Business | S | No | We need to know whether invalid status transitions are attempted programmatically or by confused users | Detect API abuse, improve UI feedback, and refine the workflow UX |
| E05 | `incident_list_filtered` | O | Navigation | B | No | We need to know which filter dimensions (status, category, branch, origin) operators use most frequently | Optimize the filter UI, pre-load common views, and identify unused filter dimensions for removal |
| E06 | `incident_detail_viewed` | O | Navigation | B | No | We need to know how often incident records are reviewed and whether certain incidents receive disproportionate attention | Surface high-attention incidents to management; optimize detail page performance |
| E07 | `incident_summary_viewed` | O | Business | B | No | We need to know whether the summary endpoint is used and what operational cadence it supports | Invest in dashboard improvements if usage is high; deprecate if unused |
| E08 | `incident_analysis_uploaded` | O | Business | S | Yes* | We need to know how frequently CSV analyses are run, how large the files are, and whether the uploads succeed or fail | Plan capacity for the analysis pipeline; improve error messaging on failures |
| E09 | `incident_analysis_exported` | O | Business | B | No | We need to know how often analysis results are exported | Determine whether the native dashboard needs to replace CSV workflows |

*\* `incident_analysis_uploaded` has a risk of CSV contents in memory. The telemetry event must capture only metadata (file size, row count, success/failure) — never the file contents or any extracted data. See §8.*

### 4.3 Authentication events

| # | Event type | Class | Cat. | S/B | PII | Hypothesis | Decision |
|---|---|---|---|---|---|---|---|
| E10 | `login_succeeded` | O | Auth | S | No | We need to know how many successful logins occur per day, per user, to establish a usage baseline | Detect anomalous access patterns and measure active user adoption |
| E11 | `login_failed` | O | Auth | S | No | We need to know how many failed login attempts occur per day and whether they are concentrated on specific accounts | Detect brute-force attacks, trigger account lockout, and report on login UX issues |
| E12 | `user_registered` | O | Auth | S | Yes* | We need to know how many new accounts are created per day and whether registration is trending up or down | Plan support capacity, detect bulk account creation, and measure product growth |
| E13 | `password_reset_requested` | O | Auth | S | No | We need to know how many password resets are requested per day | Identify whether users are struggling with login; improve the login or password UX |
| E14 | `password_reset_completed` | O | Auth | S | No | We need to know what percentage of reset requests result in a successful password change | Identify friction in the reset flow |
| E15 | `password_changed` | O | Auth | S | No | We need to know how often authenticated users change their passwords | Detect account-takeover remediation patterns |
| E16 | `session_expired` | O | Auth | S | No | We need to know how many sessions expire and whether users are being interrupted mid-workflow | Adjust session TTL; add session-renewal UX |
| E17 | `session_validated` | O | Auth | B | No | We need to know the volume of authenticated requests by endpoint | Plan API capacity and identify the most-used authenticated routes |

*\* `user_registered` captures the new user's opaque ID (not email, not password). The raw email is stored in the user database, not in telemetry. See §8.*

### 4.4 Supplier management events

| # | Event type | Class | Cat. | S/B | PII | Hypothesis | Decision |
|---|---|---|---|---|---|---|---|
| E18 | `supplier_created` | O | Business | S | No | We need to know how many suppliers are added and which categories/countries they serve | Plan procurement capacity and identify gaps in the supplier network |
| E19 | `supplier_status_changed` | O | Business | S | No | We need to know how often suppliers are suspended or reactivated | Detect supplier reliability issues and monitor procurement risk |
| E20 | `supplier_rate_updated` | O | Business | S | No | We need to know how often contract rates change and by how much | Identify pricing trends and renegotiation cycles |
| E21 | `supplier_list_filtered` | O | Navigation | B | No | We need to know which supplier filters operators use most | Optimize supplier directory UX |

### 4.5 Performance events

| # | Event type | Class | Cat. | S/B | PII | Hypothesis | Decision |
|---|---|---|---|---|---|---|---|
| E22 | `api_request_completed` | O | Perf | B | No | We need to know which API routes have the highest latency and error rates | Target performance improvements; identify failing endpoints before users report them |
| E23 | `api_request_failed` | O | Perf | S | No | We need to know immediately if an API route is failing at an elevated rate | Trigger alerts, page on-call engineers, and prevent cascading failures |

### 4.6 Frontend / Error events

| # | Event type | Class | Cat. | S/B | PII | Hypothesis | Decision |
|---|---|---|---|---|---|---|---|
| E24 | `frontend_error_occurred` | O | Errors | S | No | We need to know which uncaught errors users encounter in the browser | Prioritize frontend fixes; identify browser/OS-specific bugs |
| E25 | `navigation_section_viewed` | O | Nav | B | No | We need to know which backoffice sections operators visit most and how they move between them | Improve navigation layout; deprecate unused sections |
| E26 | `workflow_abandoned` | O | Nav | S | No | We need to know which multi-step workflows (e.g. incident creation, supplier creation) are started but not completed | Identify UX friction points and simplify or guide the completion of abandoned flows |

### 4.7 Catalogue summary

| Category | Mandatory | Identified | Total |
|---|---|---|---|
| Business / Incident Management | 2 | 7 | 9 |
| Authentication | 0 | 8 | 8 |
| Supplier Management | 0 | 4 | 4 |
| Performance | 0 | 2 | 2 |
| Frontend / Errors / Navigation | 0 | 3 | 3 |
| **Total** | **2** | **24** | **26** |

**Categories covered:** 5 — Business/Incident Management, Authentication, Supplier Management, Performance, Frontend/Errors/Navigation.

---

## 5. Event envelope design

### 5.1 Standard envelope (every event)

Every telemetry event MUST include these fields:

```json
{
  "eventId": "uuid-v4",
  "timestamp": "2027-01-01T12:00:00.000Z",
  "sessionId": "uuid-v4 | null",
  "userId": "string | null",
  "event_type": "string (entity_action format)",
  "schemaVersion": "1.0",
  "requestId": "uuid-v4 | null",
  "properties": { }
}
```

| Field | Type | Required | Description |
|---|---|---|---|
| `eventId` | string (UUID v4) | Yes | Unique identifier for the event. Generated at the producer. |
| `timestamp` | string (ISO 8601) | Yes | When the event occurred, UTC. Precision to milliseconds. |
| `sessionId` | string (UUID v4) or null | Yes | Browser session identifier. Null for server-side-only events. |
| `userId` | string or null | Yes | Opaque HealthCore user identifier. Null for unauthenticated contexts. Never an email, SSN, or patient ID. |
| `event_type` | string | Yes | Dot-separated `entity.action` taxonomy (e.g. `incident.created`). |
| `schemaVersion` | string | Yes | Schema version string (semver). All events in this plan use `"1.0"`. |
| `requestId` | string (UUID v4) or null | Yes | Correlation ID propagated from frontend → backend (via header) → telemetry. Joins frontend and backend events for the same request. |
| `properties` | object | Yes | Event-specific properties. MUST only contain keys defined in the per-event allowlist. |

### 5.2 Schema design principles

1. **Allowlist only.** Every event's `properties` object is restricted to an explicit set of permitted keys. Undefined keys are silently dropped before emission.
2. **No PII in properties.** If the event is marked as containing PII-sensitive data, the relevant fields are either excluded or anonymised/hashed.
3. **No free text.** `description`, `title`, `notes`, or any free-text fields from the application are never included in telemetry events.
4. **Consistent naming.** All boolean fields are prefixed with `is_` or `has_`. All timestamps use ISO 8601. All numeric durations are in milliseconds.

### 5.3 Per-event schemas

For each event, the table below defines the **property allowlist**. The actual JSON Schema definitions are in [`event-schemas.json`](./event-schemas.json).

#### E01 — `incident.created`

| Property | Type | Req. | Description | Sensitive |
|---|---|---|---|---|
| `category` | string | Yes | Incident category code (from BRIEFING allowed values) | No |
| `origin` | string | Yes | Origin code: `customer`, `branch`, `internal` | No |
| `branch` | string | Yes | Branch code (from BRIEFING allowed values). Use `central` when not clinic-specific. | No |
| `country` | string | Yes | Derived country: `US` or `UK`. Derived from branch via BRIEFING mapping. | No |

All other incident creation fields (title, description) are deliberately excluded from telemetry.

#### E02 — `incident.status_changed`

| Property | Type | Req. | Description | Sensitive |
|---|---|---|---|---|
| `incidentId` | string | Yes | Opaque incident identifier | No |
| `fromStatus` | string | Yes | Previous status value | No |
| `toStatus` | string | Yes | New status value | No |
| `category` | string | Yes | Incident category | No |
| `branch` | string | Yes | Branch code | No |
| `country` | string | Yes | Derived country | No |
| `durationInStatusMs` | number | No | Milliseconds the incident spent in the previous status (available when server calculates it) | No |

#### E03 — `incident.validation_failed`

| Property | Type | Req. | Description | Sensitive |
|---|---|---|---|---|
| `failedFields` | array[string] | Yes | List of field names that failed validation | No |
| `errorCount` | integer | Yes | Number of validation errors | No |
| `category` | string | No | Submitted category (if provided) | No |
| `origin` | string | No | Submitted origin (if provided) | No |
| `branch` | string | No | Submitted branch (if provided) | No |

The submitted values themselves (title, description text) are NOT captured — only metadata about which fields failed.

#### E04 — `incident.transition_rejected`

| Property | Type | Req. | Description | Sensitive |
|---|---|---|---|---|
| `incidentId` | string | Yes | Opaque incident identifier | No |
| `fromStatus` | string | Yes | Current status | No |
| `requestedStatus` | string | Yes | The status that was requested but rejected | No |
| `reason` | string | Yes | Machine-readable rejection reason code (e.g. `"final_state"`, `"invalid_transition"`) | No |

#### E05 — `incident.list_filtered`

| Property | Type | Req. | Description | Sensitive |
|---|---|---|---|---|
| `filtersApplied` | object | Yes | Key-value map of filter field → filter value. Empty object if no filters. | No |
| `resultCount` | integer | Yes | Number of incidents returned | No |

#### E06 — `incident.detail_viewed`

| Property | Type | Req. | Description | Sensitive |
|---|---|---|---|---|
| `incidentId` | string | Yes | Opaque incident identifier | No |
| `category` | string | Yes | Incident category | No |
| `branch` | string | Yes | Branch code | No |
| `status` | string | Yes | Current status | No |

#### E07 — `incident.summary_viewed`

| Property | Type | Req. | Description | Sensitive |
|---|---|---|---|---|
| — | — | — | No additional properties. The event itself records that a summary was fetched. | — |

#### E08 — `incident.analysis_uploaded`

| Property | Type | Req. | Description | Sensitive |
|---|---|---|---|---|
| `fileSizeBytes` | integer | Yes | Size of the uploaded CSV file | No |
| `rowCount` | integer | No | Number of rows detected in the CSV | No |
| `validCount` | integer | No | Number of valid records | No |
| `invalidCount` | integer | No | Number of invalid records | No |
| `isSuccess` | boolean | Yes | Whether the analysis completed successfully | No |
| `errorCode` | string | No | Machine-readable error code if analysis failed | No |

File contents, extracted patient IDs, scores, or any PII are NEVER captured.

#### E09 — `incident.analysis_exported`

| Property | Type | Req. | Description | Sensitive |
|---|---|---|---|---|
| `format` | string | Yes | Export format (e.g. `"csv"`) | No |

#### E10 — `login.succeeded`

| Property | Type | Req. | Description | Sensitive |
|---|---|---|---|---|
| `userId` | string | Yes | Opaque user identifier | No |
| `role` | string | No | User role at login time (if available) | No |

#### E11 — `login.failed`

| Property | Type | Req. | Description | Sensitive |
|---|---|---|---|---|
| `reason` | string | Yes | Failure reason: `"invalid_credentials"`, `"account_locked"`, `"rate_limited"` | No |

The email/username attempted is NEVER captured. This prevents telemetry from becoming a leaked credential vector.

#### E12 — `user.registered`

| Property | Type | Req. | Description | Sensitive |
|---|---|---|---|---|
| `userId` | string | Yes | Opaque user identifier assigned by the system | Yes* |
| `country` | string | No | Derived from registration context (IP geolocation or clinic association) | No |

*\* `userId` is an opaque system identifier — not an email or patient ID. It is considered low-sensitivity but should be treated as internal data.*

#### E13 — `password_reset.requested`

| Property | Type | Req. | Description | Sensitive |
|---|---|---|---|---|
| `hasAccount` | boolean | Yes | Always `true` — the API returns success regardless | No |

The email address is NEVER captured. This prevents telemetry from leaking whether an email is registered (defeating the API's enumeration protection).

#### E14 — `password_reset.completed`

| Property | Type | Req. | Description | Sensitive |
|---|---|---|---|---|
| `userId` | string | Yes | Opaque user identifier | No |
| `isSuccess` | boolean | Yes | Whether the reset succeeded | No |

#### E15 — `password.changed`

| Property | Type | Req. | Description | Sensitive |
|---|---|---|---|---|
| `userId` | string | Yes | Opaque user identifier | No |
| `isSuccess` | boolean | Yes | Whether the change succeeded | No |

#### E16 — `session.expired`

| Property | Type | Req. | Description | Sensitive |
|---|---|---|---|---|
| `userId` | string | No | Opaque user identifier (may be null if token is already invalid) | No |
| `reason` | string | Yes | `"token_expired"`, `"token_invalid"`, `"logged_out"` | No |

#### E17 — `session.validated`

| Property | Type | Req. | Description | Sensitive |
|---|---|---|---|---|
| `route` | string | Yes | API route pattern (e.g. `/api/incidents/summary`). Path parameters replaced with `:param`. | No |
| `method` | string | Yes | HTTP method: `GET`, `POST`, `PATCH` | No |
| `statusCode` | integer | Yes | HTTP response status code | No |

#### E18 — `supplier.created`

| Property | Type | Req. | Description | Sensitive |
|---|---|---|---|---|
| `supplierId` | integer | Yes | Opaque supplier identifier | No |
| `country` | string | Yes | Country code: `US` or `UK` | No |
| `categories` | array[string] | Yes | List of supplier categories | No |
| `initialStatus` | string | Yes | Initial status (`active` or `suspended`) | No |

#### E19 — `supplier.status_changed`

| Property | Type | Req. | Description | Sensitive |
|---|---|---|---|---|
| `supplierId` | integer | Yes | Opaque supplier identifier | No |
| `fromStatus` | string | Yes | Previous status | No |
| `toStatus` | string | Yes | New status | No |

#### E20 — `supplier.rate_updated`

| Property | Type | Req. | Description | Sensitive |
|---|---|---|---|---|
| `supplierId` | integer | Yes | Opaque supplier identifier | No |
| `previousRate` | number | Yes | Previous contracted rate | No |
| `newRate` | number | Yes | New contracted rate | No |
| `changePercent` | number | No | Percentage change ((new - previous) / previous × 100) | No |

#### E21 — `supplier.list_filtered`

| Property | Type | Req. | Description | Sensitive |
|---|---|---|---|---|
| `filtersApplied` | object | Yes | Key-value map of filters (e.g. `{"country": "US"}`) | No |
| `resultCount` | integer | Yes | Number of suppliers returned | No |

#### E22 — `api.request_completed`

| Property | Type | Req. | Description | Sensitive |
|---|---|---|---|---|
| `route` | string | Yes | API route pattern (path params replaced with `:param`) | No |
| `method` | string | Yes | HTTP method | No |
| `statusCode` | integer | Yes | HTTP response status code | No |
| `durationMs` | integer | Yes | Server-side processing time in milliseconds | No |

#### E23 — `api.request_failed`

| Property | Type | Req. | Description | Sensitive |
|---|---|---|---|---|
| `route` | string | Yes | API route pattern | No |
| `method` | string | Yes | HTTP method | No |
| `statusCode` | integer | Yes | HTTP response status code | No |
| `durationMs` | integer | Yes | Server-side processing time in milliseconds | No |
| `errorType` | string | No | Machine-readable error type (e.g. `"validation_error"`, `"not_found"`, `"internal_error"`) | No |

#### E24 — `frontend.error_occurred`

| Property | Type | Req. | Description | Sensitive |
|---|---|---|---|---|
| `errorClass` | string | Yes | Error class/name (e.g. `"TypeError"`, `"SyntaxError"`) | No |
| `message` | string | Yes | Error message (sanitised — no URLs, no user input) | No |
| `component` | string | No | Component or page where the error occurred (e.g. `"NewIncidentPage"`) | No |
| `url` | string | No | Page URL path at the time of the error (path only — no query params) | No |
| `browserInfo` | string | No | Browser user-agent summary (e.g. `"Chrome 120"`) | No |

Full stack traces and raw error objects are NOT captured. The `message` field is truncated to 200 characters and filtered to exclude any text that may contain PII.

#### E25 — `navigation.section_viewed`

| Property | Type | Req. | Description | Sensitive |
|---|---|---|---|---|
| `section` | string | Yes | Backoffice section identifier: `"dashboard"`, `"incidents"`, `"new_incident"`, `"suppliers"`, `"profile"`, `"change_password"`, `"public_site"` | No |
| `referrer` | string | No | Previous section navigated from (for flow analysis) | No |
| `isAuthenticated` | boolean | Yes | Whether the user was authenticated when viewing this section | No |

#### E26 — `workflow.abandoned`

| Property | Type | Req. | Description | Sensitive |
|---|---|---|---|---|
| `workflowType` | string | Yes | Workflow identifier: `"new_incident"`, `"new_supplier"`, `"change_password"`, `"registration"` | No |
| `abandonmentPoint` | string | Yes | Step at which the user left the workflow (e.g. `"form_started"`, `"form_field_completed"`, `"submission_attempt"`) | No |
| `timeSpentMs` | integer | No | Time spent in the workflow before abandonment | No |

---

## 6. Delivery strategy

For each event, we decide whether it should be processed as **stream** (seconds-level visibility, immediate alerting possible) or **batch** (periodic processing, aggregated reporting).

| Event | Mode | Justification |
|---|---|---|
| `incident.created` | **Stream** | Operations and compliance need to see new incidents as they happen — especially `compliance_breach` and `it_system` categories, which may require immediate escalation. |
| `incident.status_changed` | **Stream** | Time-to-resolution tracking starts when status changes occur. Stream processing enables real-time SLA dashboards. |
| `incident.validation_failed` | **Stream** | A sudden spike in validation failures may indicate a frontend bug or an API misconfiguration. Quick detection needed. |
| `incident.transition_rejected` | **Stream** | Unexpected rejected transitions, especially in patterns suggesting API abuse, need immediate detection. |
| `incident.list_filtered` | **Batch** | Usage-pattern analysis does not require real-time decisions. A daily batch is sufficient. |
| `incident.detail_viewed` | **Batch** | Trend analysis for content consumption. No operational urgency. |
| `incident.summary_viewed` | **Batch** | Same as above — aggregated views do not need streaming. |
| `incident.analysis_uploaded` | **Stream** | Users expect feedback after uploading a CSV. Stream processing enables immediate success/failure response tracking. |
| `incident.analysis_exported` | **Batch** | Export counts feed capacity planning; no real-time need. |
| `login.succeeded` | **Stream** | Authentication events feed security monitoring. Unusual login patterns should trigger alerts. |
| `login.failed` | **Stream** | Brute-force detection requires real-time streaming. A batch delay could allow an ongoing attack to continue undetected. |
| `user.registered` | **Stream** | New account creation triggers downstream provisioning (e.g. welcome email). Stream processing enables immediate action. |
| `password_reset.requested` | **Stream** | High reset volumes may indicate a phishing campaign or account-recovery abuse. |
| `password_reset.completed` | **Batch** | Success rate analysis for the reset flow. No immediate action required. |
| `password.changed` | **Stream** | Account-takeover detection. If a user's password is changed from an unusual location, alert. |
| `session.expired` | **Batch** | Expired-session counts feed session-TTL tuning. No real-time need. |
| `session.validated` | **Batch** | Request-volume analysis. Aggregated hourly or daily. |
| `supplier.created` | **Stream** | Supplier directory changes affect procurement immediately. |
| `supplier.status_changed` | **Stream** | A supplier suspension may affect active procurement orders. |
| `supplier.rate_updated` | **Batch** | Rate changes feed procurement analytics. A daily batch suffices. |
| `supplier.list_filtered` | **Batch** | Usage analysis only — no real-time decision needed. |
| `api.request_completed` | **Batch** | Latency percentiles and error rates are computed over windows (e.g. p99 over 5 minutes). Streaming each individual request is wasteful. |
| `api.request_failed` | **Stream** | Elevated error rates need immediate alerting. Each 5xx or 4xx can be counted in a sliding window and alerted on. |
| `frontend.error_occurred` | **Stream** | Client-side errors degrade user experience. Stream processing enables rapid detection and fix prioritization. |
| `navigation.section_viewed` | **Batch** | Usage analytics — no urgency. Daily processing is sufficient. |
| `workflow.abandoned` | **Stream** | A spike in abandonment may indicate a recent deployment broke the UX. Fast detection reduces revenue/user friction impact. |

---

## 7. Throttle and debounce strategy

The following events occur at high frequency and require throttling or debouncing to prevent telemetry overload:

### 7.1 `navigation.section_viewed`

- **Strategy:** Debounce per session.
- **Rule:** Emit at most one event per section per 30-second window per session. If a user navigates between the same two sections repeatedly, only the first visit in each 30-second window is recorded.
- **Rationale:** Navigation events are high-frequency (browser route changes) but low-value per individual occurrence. Debouncing preserves trend data while reducing volume by 90%+.

### 7.2 `api.request_completed`

- **Strategy:** Server-side sampling + aggregation.
- **Rule:** For low-traffic routes (< 100 req/min), emit one event per request. For high-traffic routes (>= 100 req/min), sample at 10% (emit 1 in 10) and emit a periodic aggregated count event every 60 seconds.
- **Rationale:** Individual request data is not valuable above a threshold — the p50/p95/p99 latency distribution matters more than individual datapoints.

### 7.3 `session.validated`

- **Strategy:** Aggregated count only.
- **Rule:** Do NOT emit individual validation events. Instead, emit a single event every 5 minutes per route with total count, p50/p95/p99 duration, and error count.
- **Rationale:** Session validation happens on every authenticated request and would dominate the telemetry volume without providing marginal value per event.

### 7.4 `frontend.error_occurred`

- **Strategy:** Deduplication window.
- **Rule:** If the same `errorClass` + `message` combination occurs more than 5 times in a 60-second window for the same session, suppress further events until the window resets.
- **Rationale:** Loop errors or repeated UI failures can generate thousands of events per minute. Deduplication preserves the signal while preventing telemetry flooding.

### 7.5 `incident.list_filtered`

- **Strategy:** Debounce per session + filter combination.
- **Rule:** Emit at most one event per unique set of filters per 60-second window per session.
- **Rationale:** Users often toggle filters rapidly during exploratory analysis. The debounce prevents a burst of near-identical events.

---

## 8. Risks and exclusions

### 8.1 Events considered and discarded

| Candidate event | Discarded? | Reason |
|---|---|---|
| `incident.created` — capture title/description | **Excluded** | The title and description fields may contain patient-identifying data entered by users despite the warning. Risk outweighs value. |
| `incident_imported` (from seed CSV) | **Excluded** | The CSV seed is a one-time data migration, not a recurring operational flow. No ongoing telemetry value. |
| `email.sent` (password reset email) | **Excluded** | Email delivery is handled by a third-party service (Resend). Telemetry would require async callbacks and adds cost/complexity with limited actionable insight. The `password_reset.requested` event provides sufficient signal. |
| `user.logged_out` | **Excluded** | Logout is an explicit user action; the session is invalidated client-side. The `session.expired` event with `reason: "logged_out"` covers this adequately. |
| `clinic.viewed` / `department.viewed` | **Excluded** | These endpoints are called by the dashboard on page load. They are covered by `api.request_completed` and `navigation.section_viewed` (dashboard). |
| `incident.list_sorted` | **Excluded** | Sorting is a transient UI interaction with limited business value. The `incident.list_filtered` event captures the more meaningful query-dimension usage. |
| `page_scrolled` / `element_clicked` | **Excluded** | Granular interaction tracking introduces PII risk (mouse tracking, form field focus) and high volume with unclear decision value. |

### 8.2 Data not captured (privacy and compliance)

The following data types are **never** included in telemetry events:

1. **Patient-identifying data.** No patient names, dates of birth, medical record numbers, contact details, or any data that could identify a patient — even in aggregated form.
2. **Free-text incident content.** The `title` and `description` fields of incidents are never emitted. These fields are explicitly warned in the UI as "do not enter patient-identifying data," but telemetry must assume users may ignore that warning.
3. **Email addresses.** No email addresses are captured in telemetry. `userId` uses opaque system identifiers.
4. **Passwords or tokens.** No credentials, JWT tokens, reset tokens, or session tokens are captured.
5. **IP addresses.** No client IP addresses are captured. Session-level geolocation (for country derivation) must be done separately by the backend at login time and stored in the session, not in telemetry.
6. **Raw CSV contents.** The CSV analysis upload event captures only metadata (file size, row counts). The actual file contents, extracted records, and satisfaction scores are never included.
7. **Full stack traces.** Frontend error telemetry captures a sanitised message and error class — never the full stack trace, which could contain file paths, function names, or logged variables with PII.

### 8.3 Critical definitions — open items

| Issue | Status | Action required |
|---|---|---|
| "Critical" incident not defined | ⚠️ Open | The BRIEFING asks for "critical incident" counts but does not define a severity field. Currently `compliance_breach` category is used as a proxy. The team should add a `severity` field and define thresholds. |
| Country derivation from branch | ✅ Defined | The country derivation uses the BRIEFING's clinic-to-country mapping. `central` is treated as `US`. |
| Session ID propagation | ⚠️ Open | The frontend needs to generate and propagate a `sessionId` via a cookie or header. The `requestId` must be generated on the frontend for each request and passed as a header. These mechanisms must be designed before instrumentation. |

### 8.4 Cost and volume considerations

| Event | Est. daily volume | Est. monthly volume | Notes |
|---|---|---|---|
| `incident.created` | ~50 | ~1,500 | Low volume per clinic per day |
| `incident.status_changed` | ~100 | ~3,000 | Each incident may transition 2-3 times |
| `login.succeeded` | ~400 | ~12,000 | ~200 employees, avg 2 logins/day |
| `login.failed` | ~40 | ~1,200 | Expected low failure rate |
| `api.request_completed` | ~10,000 | ~300,000 | Every authenticated API call (sampled) |
| `navigation.section_viewed` | ~2,000 | ~60,000 | Debounced to 1 per 30s/section |
| `session.validated` | **Aggregated** | ~8,640 | 1 aggregated event per 5 min (288/day) |

Total estimated volume: **~12,000 events/day** after throttling. This is well within the free tiers of most telemetry platforms (PostHog, Segment, Snowplow).

---

## 9. Appendix — Glossary

| Term | Definition |
|---|---|
| **Allowlist** | The explicit set of permitted property keys for an event. Any key not in the allowlist is silently dropped before emission. |
| **Batch** | Telemetry processing mode where events are collected and processed periodically (hourly, daily). Suitable for non-urgent analytics. |
| **Branch** | HealthCore's operational reporting unit for a clinic or clinic group. Defined in the BRIEFING with 14 allowed values. |
| **Category** | Incident classification field with 9 allowed values (e.g. `clinical_equipment`, `compliance_breach`). |
| **Country** | Derived from the branch field using the BRIEFING's clinic-to-country mapping. |
| **Debounce** | A rate-limiting technique where duplicate events are suppressed if they occur within a defined time window. |
| **Event envelope** | The standard set of fields that every telemetry event must include, regardless of event type. |
| **Origin** | The source of an incident report: `customer`, `branch`, or `internal`. |
| **PII** | Personally Identifiable Information — any data that could identify a natural person. Protected by HIPAA (USA) and UK GDPR. |
| **Sampling** | A rate-limiting technique where only a fraction of events (e.g. 1 in 10) are captured, reducing volume while preserving statistical representativeness. |
| **Schema version** | A semver string identifying the schema version of the event. Bumped when the property allowlist changes. |
| **Stream** | Telemetry processing mode where events are available within seconds of occurrence. Required for alerting and real-time dashboards. |
| **Throttle** | A hard limit on the number of events of a given type per time window. |
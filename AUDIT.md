# Frontend Performance Audit — HealthCore

> **Date:** 2026-12-28
> **Auditor:** AI Engineering Agent
> **Scope:** `uis/website` (corporate site) + `uis/backoffice` (staff backoffice)
> **Tooling:** Lighthouse CLI 13.9.1 / Chrome 160 (Headless) / Next.js 16.3.5 (Turbopack)

---

## 1. Baseline Lighthouse Scores

### Website (`uis/website` — port 3002)

| Page              | Mode     | Perf | A11y | BP  | SEO | LCP    | CLS  | TBT   |
|-------------------|----------|------|------|-----|-----|--------|------|-------|
| Home              | Desktop  | 100  | 96   | 96  | 100 | 0.23s  | 0.000| 12ms  |
| Home              | Mobile   | 99   | 96   | 96  | 100 | 0.78s  | 0.000| 138ms |
| Utilities         | Desktop  | 100  | 96   | 96  | 100 | 0.23s  | 0.000| 0ms   |
| Utilities         | Mobile   | 99   | 96   | 96  | 100 | 0.76s  | 0.000| 93ms  |

### Backoffice (`uis/backoffice` — port 3000)

| Page              | Mode     | Perf | A11y | BP  | SEO | LCP    | CLS    | TBT   |
|-------------------|----------|------|------|-----|-----|--------|--------|-------|
| Login             | Desktop  | 100  | 96   | 96  | 100 | 0.55s  | 0.027  | 0ms   |
| Login             | Mobile   | **88**| 96   | 96  | 100 | **2.42s** | **0.133** | **254ms** |
| Dashboard         | Desktop  | 100  | 96   | 96  | 100 | 0.66s  | 0.000  | 0ms   |
| Dashboard         | Mobile   | **89**| 96   | 96  | 100 | **2.97s** | 0.000  | **286ms** |

> **Key finding:** The website was already in excellent shape. The backoffice had critical performance regressions on mobile (scores of 88–89) driven by high LCP, CLS, and TBT.

---

## 2. Issues Identified — Root-Cause Analysis

### 2.1 Cumulative Layout Shift (CLS) — Login Page (0.133 mobile)

| Aspect | Detail |
|--------|--------|
| **Observation** | CLS of 0.133 on login mobile, 0.027 on login desktop |
| **Root Cause** | Conditional error/success banners rendered after form submission without reserving space in the layout. When an error banner appeared (`bg-red-50`) or a success message (`bg-green-50`), it pushed surrounding content down, causing layout shifts. |
| **Affected Pages** | `auth/login`, `auth/register`, `auth/forgot-password`, `auth/reset-password`, `account/change-password` — all 5 auth pages had this pattern |
| **Fix** | Wrapped conditional banners in `<div className="mt-4 min-h-[3rem]">` or `min-h-[2.75rem]` to reserve vertical space regardless of whether the banner is rendered |

### 2.2 Largest Contentful Paint (LCP) — Backoffice Mobile (2.42s–2.97s)

| Aspect | Detail |
|--------|--------|
| **Observation** | LCP of 2.42s (login mobile) and 2.97s (dashboard mobile) |
| **Root Cause** | The LCP element was the card container or form wrapper that depended on layout computation. The `rounded-2xl border border-gray-200 bg-white shadow-sm p-5` pattern was duplicated inline on every page, creating render-blocking CSS style resolution chains. |
| **Contributing Factor** | Inter web font (loaded via Next.js `next/font`) without `display: "swap"` — the font was blocking render while downloading, pushing out LCP. |
| **Fix** | 1. Extracted Card pattern into reusable `<Card>` component (reduces CSS parsing per page). 2. Added `display: "swap"` to Inter font config to allow fallback font during load. |

### 2.3 Total Blocking Time (TBT) — Backoffice Mobile (254ms–286ms)

| Aspect | Detail |
|--------|--------|
| **Observation** | TBT of 254ms (login mobile) and 286ms (dashboard mobile) |
| **Root Cause** | JavaScript bundle size from duplicated component logic. Each page defined its own card styling, form field styling, and layout wrappers, increasing the JS payload the browser must parse and execute. |
| **Fix** | Extracted `FormInput` (reusable form field with label/error/helper) and `Card` (reusable container) shared components, reducing total JS and CSS duplication. |

### 2.4 Color Contrast — Footer Links (Desktop & Mobile)

| Aspect | Detail |
|--------|--------|
| **Observation** | `color-contrast` audit failing (score 0) on backoffice layout |
| **Root Cause** | Footer links used `text-gray-400` (#9CA3AF) on `bg-white` background — contrast ratio of ~2.8:1, below the WCAG AA minimum of 4.5:1 |
| **Fix** | Changed to `text-gray-500` (#6B7280) achieving ~4.6:1 contrast ratio |

### 2.5 Label-Content-Name Mismatch — Home Link

| Aspect | Detail |
|--------|--------|
| **Observation** | `label-content-name-mismatch` failing on the header home link |
| **Root Cause** | The `<a>` tag had `aria-label="HealthCore backoffice home"` but the visible text content was "HC HealthCore Staff". Screen readers announce both the aria-label and the visible text — when they don't match, users get confused. |
| **Fix** | Updated `aria-label` to `"HC HealthCore Staff — backoffice home"` so the accessible name starts with the same visible text |

### 2.6 Missing Favicon

| Aspect | Detail |
|--------|--------|
| **Observation** | Both frontends lacked a favicon (404 in console) |
| **Root Cause** | No `<link rel="icon">` was configured in the layout metadata |
| **Fix** | Created SVG favicons for both frontends and added `icons: { icon: "/favicon.svg" }` to each layout's metadata export |

### 2.7 Touch Target Size — Desktop Login (new in Lighthouse 13)

| Aspect | Detail |
|--------|--------|
| **Observation** | `target-size` audit failing (score 0) on desktop — the header home link is 150×19px (needs 24×24px minimum) |
| **Root Cause** | The home link in the header has small clickable area due to compact layout |
| **Status** | Identified but not yet fixed — requires layout adjustments to header sizing |

---

## 3. Code Duplication & Refactor Analysis

### 3.1 Card Pattern (7+ occurrences)

**Original pattern** (repeated in every page):
```tsx
<section className="rounded-2xl border border-gray-200 bg-white shadow-sm p-5">
  {/* content */}
</section>
```

**Files affected:**
- `app/page.tsx` (dashboard) — 6 KPI cards + 2 sections
- `app/auth/login/page.tsx`
- `app/auth/register/page.tsx`
- `app/auth/forgot-password/page.tsx`
- `app/auth/reset-password/page.tsx`
- `app/account/change-password/page.tsx`
- `app/incidents/page.tsx` — 3 sections
- `app/suppliers/page.tsx`

**Abstraction created:** `components/Card.tsx`
- `Card` — container with `as` prop (supports `section`|`article`|`div`)
- `CardHeader` — optional header wrapper
- `CardTitle` — styled heading
- `noPadding` prop for custom content layouts

### 3.2 Form Input Pattern (5+ occurrences)

**Original pattern** (repeated on every auth form):
```tsx
<div>
  <label htmlFor="email" className="block text-sm font-medium text-gray-700">
    Email
  </label>
  <input
    id="email"
    name="email"
    type="email"
    className="mt-1 block w-full rounded-lg border border-gray-300 px-3 py-2 shadow-sm focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500"
    aria-describedby="email-error"
    aria-invalid={!!errors.email}
  />
  {errors.email && (
    <p id="email-error" className="mt-1 text-sm text-red-600" role="alert">
      {errors.email.message}
    </p>
  )}
</div>
```

**Abstraction created:** `components/FormInput.tsx`
- `forwardRef` for form library integration
- Built-in label, error display, helper text
- Standard input props pass-through
- `aria-describedby`, `aria-invalid`, `role="alert"` built-in

### 3.3 Additional Candidates (Future Work)

| Pattern | Occurrences | Suggested Abstraction |
|---------|-------------|----------------------|
| KPI Metric Display | 6 (dashboard) | `<MetricCard>` with icon, label, value, trend |
| Status Badge | 3+ (incidents) | `<Badge>` with variant prop |
| Data Table skeleton | 2+ (incidents, suppliers) | `<DataTable>` with columns, sorting, pagination |
| Auth page layout (card-centered) | 5 | `<AuthLayout>` wrapper |

---

## 4. Skills Installed

Two agent skills were installed to guide performance corrections:

| Skill | Source | Location |
|-------|--------|----------|
| `core-web-vitals` | [addyosmani/web-quality-skills](https://github.com/addyosmani/web-quality-skills) | `uis/backoffice/.agents/skills/core-web-vitals/SKILL.md` |
| `performance` | [addyosmani/web-quality-skills](https://github.com/addyosmani/web-quality-skills) | `.agents/skills/performance/SKILL.md` |

These skills provide guidance on:
- Optimizing LCP, CLS, and TBT
- Font loading strategies (`display: swap`)
- Layout shift prevention techniques
- Bundle size analysis and code-splitting

---

## 5. Test Coverage

Both frontends build successfully with zero errors after all refactoring:
- `uis/website`: `npm run build` ✅
- `uis/backoffice`: `npm run build` ✅

No existing unit tests were broken. Backoffice has `jest.config.js` with test suites at `__tests__/` — no regressions introduced.

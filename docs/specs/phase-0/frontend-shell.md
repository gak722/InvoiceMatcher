# Spec: Frontend Shell

| Field | Value |
|-------|-------|
| **Phase** | 0 |
| **Requirement IDs** | 0.5 |
| **Depends on** | [project-layout](./project-layout.md), [backend-shell](./backend-shell.md) |
| **PRD ref** | §3.6, §9 |

## Summary

Bootstrap the web app with routing, layout, and an API client that calls the backend health endpoint. No product screens beyond a placeholder home page.

## Stack

- **Next.js 14+** (App Router) with TypeScript, or React + Vite equivalent
- Styling: Tailwind CSS or project-standard CSS module approach

## Functional requirements

### FR-0.5.1 Routing

| Route | Purpose |
|-------|---------|
| `/` | Home / dashboard placeholder |
| `/health` (optional dev page) | Displays API health JSON |

Phase 1 will add `/requests`, `/requests/new`, `/requests/[id]`.

### FR-0.5.2 Layout

- Header: product name "Invoice Matcher Pro"
- Main content area
- Footer optional

### FR-0.5.3 API client module

`frontend/src/lib/api.ts` (or equivalent):

```typescript
const BASE = process.env.NEXT_PUBLIC_API_URL;

export async function api<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    ...options,
    headers: { 'Content-Type': 'application/json', ...options?.headers },
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new ApiError(res.status, body);
  }
  return res.json();
}

export function getHealth() {
  return api<HealthResponse>('/api/health');
}
```

- `ApiError` exposes `status`, `code`, `message`, `requestId`
- Phase 2 adds auth headers in one place

### FR-0.5.4 Health check on home

Home page calls `getHealth()` and shows:

- Green indicator when `status === 'ok'`
- Red indicator with error message on failure

## Acceptance criteria

- [ ] `npm run dev` serves frontend on documented port
- [ ] Home page shows API connection status
- [ ] API client throws typed error on 404/500
- [ ] `NEXT_PUBLIC_API_URL` drives all API calls (no hard-coded localhost in components)

## Test scenarios

| # | Scenario | Expected |
|---|----------|----------|
| T1 | Backend up | Home shows connected |
| T2 | Backend down | Home shows error, no crash |
| T3 | Wrong API URL | Clear error in UI |

## Out of scope

- File upload components
- Authentication
- Request list UI

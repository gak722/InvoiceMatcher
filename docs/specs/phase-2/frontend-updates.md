# Spec: Frontend Updates (Phase 2)

| Field | Value |
|-------|-------|
| **Phase** | 2 |
| **Requirement IDs** | 2.6.1–2.6.4 |
| **Depends on** | [auth](./auth.md), [background-processing](./background-processing.md), [notifications](./notifications.md) |
| **PRD ref** | §2, §3.6 |

## Summary

Add login flow, attach auth to API client, show async analysis progress, and hide actions by role.

## Routes

| Route | Access |
|-------|--------|
| `/login` | Public |
| `/` | Authenticated |
| `/requests/*` | Authenticated |
| `/admin/users` | Admin only |

## Functional requirements

### FR-2.6.1 Authentication UI

- Login form: email, password
- Store token in memory + `httpOnly` cookie OR `localStorage` (document security tradeoff)
- API client attaches `Authorization: Bearer {token}` on all requests
- 401 response → redirect to `/login`
- Logout clears token and redirects
- Protected route wrapper: redirect unauthenticated users

### FR-2.6.2 Analysis progress

- Replace blocking spinner with progress bar from `analysis-status`
- Show phase label: "Parsing PDFs…", "Reconciling…"
- Disable Run Analysis while job in progress

### FR-2.6.3 Notifications

- Integrate [notifications](./notifications.md) toast on complete/fail

### FR-2.6.4 Role-based UI

| Element | admin | analyst | viewer |
|---------|-------|---------|--------|
| New Request | ✓ | ✓ | hidden |
| Upload zones | ✓ | ✓ | hidden |
| Run Analysis | ✓ | ✓ | hidden |
| Delete | ✓ | hidden | hidden |
| Export | ✓ | ✓ | ✓ |
| Admin Users link | ✓ | hidden | hidden |

Hide rather than disable where possible (cleaner UX).

## Admin users page (minimal)

- Table: email, role, created_at
- Dropdown to change role
- No create user UI required (use seed/CLI) unless time permits

## Acceptance criteria

- [ ] Cannot access dashboard without login
- [ ] Analyst sees no Delete button
- [ ] Progress bar reaches 100% on success
- [ ] Token expiry handled gracefully

## Test scenarios

| # | Scenario | Expected |
|---|----------|----------|
| T1 | Login as viewer | No upload UI |
| T2 | Login as admin | Delete visible |
| T3 | Token expired mid-session | Redirect login |

## Out of scope

- Registration page
- Profile settings

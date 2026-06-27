# Spec: Authentication & Authorization

| Field | Value |
|-------|-------|
| **Phase** | 2 |
| **Requirement IDs** | 2.5.1–2.5.6 |
| **Depends on** | Phase 0 [backend-shell](../phase-0/backend-shell.md) |
| **PRD ref** | §2, §4, §7 |

## Summary

Add user accounts with three roles. Protect all `/api/*` routes except health and auth endpoints.

## Roles

| Role | Permissions |
|------|-------------|
| **admin** | All actions + delete requests + user management |
| **analyst** | Create request, upload, analyze, view, export — no delete |
| **viewer** | List, view detail, download files, export results — read only |

## Data model

### `users`

| Column | Type |
|--------|------|
| `id` | UUID PK |
| `email` | VARCHAR UNIQUE |
| `password_hash` | VARCHAR |
| `role` | ENUM `admin`, `analyst`, `viewer` |
| `created_at` | TIMESTAMPTZ |
| `updated_at` | TIMESTAMPTZ |

### `requests.created_by`

- FK → `users.id`, set on `POST /api/requests`
- Phase 2: all users see all requests (no tenant filter)
- Optional query `?mine=true` for future multi-tenant

## API contract

### POST /api/auth/login

```json
{ "email": "user@example.com", "password": "..." }
```

**Response 200:**
```json
{
  "access_token": "...",
  "token_type": "bearer",
  "expires_in": 3600,
  "user": { "id": "...", "email": "...", "role": "analyst" }
}
```

Or HTTP-only session cookie — document chosen approach.

### POST /api/auth/logout

Invalidate token/session.

### GET /api/auth/me

Current user profile.

### Admin: GET /api/users

List users (admin only).

### Admin: PATCH /api/users/{id}

```json
{ "role": "viewer" }
```

### Seed

CLI or migration seed: one admin user for initial login.

## Authorization matrix

| Endpoint | admin | analyst | viewer |
|----------|-------|---------|--------|
| POST /api/requests | ✓ | ✓ | ✗ |
| POST uploads | ✓ | ✓ | ✗ |
| POST analyze | ✓ | ✓ | ✗ |
| GET list/detail/results | ✓ | ✓ | ✓ |
| GET export/* | ✓ | ✓ | ✓ |
| DELETE request | ✓ | ✗ | ✗ |
| GET/PATCH /api/users | ✓ | ✗ | ✗ |

Return **403** `FORBIDDEN` when role insufficient.

## Security

- Passwords: bcrypt or argon2
- JWT: signed, short expiry + refresh optional
- Rate limit login: 5 attempts / minute / IP (basic)

## Acceptance criteria

- [ ] Unauthenticated `GET /api/requests` → 401
- [ ] Viewer cannot POST analyze → 403
- [ ] Analyst cannot DELETE → 403
- [ ] `created_by` set on new requests
- [ ] Seed admin can log in

## Test scenarios

| # | Scenario | Expected |
|---|----------|----------|
| T1 | Login valid user | 200 + token |
| T2 | Wrong password | 401 |
| T3 | Viewer upload | 403 |

## Out of scope

- OAuth / SSO
- Organization multi-tenancy
- Password reset email

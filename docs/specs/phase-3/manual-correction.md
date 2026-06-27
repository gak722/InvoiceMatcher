# Spec: Manual Order ID Correction

| Field | Value |
|-------|-------|
| **Phase** | 3 |
| **Requirement IDs** | 3.2.1–3.2.4 |
| **Depends on** | Phase 1 [pdf-parsing](../phase-1/pdf-parsing.md), Phase 2 [auth](./../phase-2/auth.md) |
| **PRD ref** | §3.2, §11 Ph3 |

## Summary

Allow analysts and admins to correct extracted order IDs on PDF pages and re-run reconciliation without losing manual edits.

## User stories

- As an **Analyst**, I want to fix a misread order ID so reconciliation results are accurate.

## Schema extension

Add to `pdf_pages` (migration in Phase 2 if pre-added):

| Column | Type |
|--------|------|
| `corrected_order_id` | VARCHAR nullable |
| `corrected_by` | UUID FK → users nullable |
| `corrected_at` | TIMESTAMPTZ nullable |
| `is_manually_reviewed` | BOOLEAN default false |

**Effective order ID** for reconciliation:
```
effective_id = corrected_order_id ?? extracted_order_id
```

## API contract

### PATCH /api/requests/{requestId}/pages/{pageId}

**Auth:** admin, analyst

```json
{
  "corrected_order_id": "OD123456789012345678"
}
```

Or clear correction:
```json
{ "corrected_order_id": null }
```

**Validation:**
- Must match `(?:OD|0D)\d{18}` or return 400 `INVALID_ORDER_ID`
- Page must belong to request

**Response 200:**
```json
{
  "id": "...",
  "page_number": 4,
  "extracted_order_id": "ODwrong...",
  "corrected_order_id": "OD123456789012345678",
  "effective_order_id": "OD123456789012345678",
  "is_manually_reviewed": true,
  "corrected_by": "...",
  "corrected_at": "..."
}
```

### POST /api/requests/{requestId}/analyze

**New query param:** `mode=full` (default) | `mode=reconcile_only`

| Mode | Behavior |
|------|----------|
| `full` | Re-parse all PDFs (overwrites `extracted_order_id`; preserves `corrected_order_id`) |
| `reconcile_only` | Skip parse; recompute results using effective IDs |

## Frontend

- On PDF pages list (post-analyze): show extracted ID, edit icon
- Inline edit or modal with pattern hint
- Badge "Manually corrected" on row
- After save: prompt "Re-run reconciliation?" → `reconcile_only`

## Acceptance criteria

- [ ] Correcting ID changes extra/missing counts after reconcile_only
- [ ] Viewer cannot PATCH → 403
- [ ] Invalid pattern rejected
- [ ] full re-parse keeps manual correction

## Test scenarios

| # | Scenario | Expected |
|---|----------|----------|
| T1 | Fix wrong ID on extra page | Extra count decreases |
| T2 | Clear correction | Reverts to extracted |
| T3 | reconcile_only | No pdfplumber re-run |

## Out of scope

- Bulk edit multiple pages
- OCR-assisted correction

# Spec: Frontend — File Explorer (MVP)

| Field | Value |
|-------|-------|
| **Phase** | 1 |
| **Requirement IDs** | 1.8.1–1.8.9 |
| **Depends on** | All Phase 1 API specs |
| **PRD ref** | §3.4, §3.6, §9, §10 |

## Summary

Web UI for the full MVP workflow: dashboard, new request wizard, request detail with sections, sync analyze, results tabs, export, and delete.

## Routes

| Route | Screen |
|-------|--------|
| `/` | Dashboard — request list |
| `/requests/new` | New request wizard |
| `/requests/[id]` | Request detail / explorer |

## Screen specs

### Dashboard (FR-1.8.1)

- Grid or list with folder icon per request
- Columns: name (or truncated id), date, status badge, PDF count, View button
- Empty state: "No requests yet" + **New Request** CTA
- **New Request** navigates to `/requests/new`

### New Request wizard (FR-1.8.2)

Steps (single page or stepper):

1. **Name** (optional) + **Create** → calls `POST /api/requests`
2. **Order file** — drag-and-drop zone; accepts `.csv`, `.xlsx`, `.xls`
3. **Invoice PDFs** — multi-file drag-and-drop
4. **Done** — link to request detail

- Show upload progress per file
- Validate file types client-side before upload
- On success → redirect to `/requests/[id]`

### Request detail (FR-1.8.3–1.8.9)

**Header:** request name/id, status badge, actions:

| Action | Behavior |
|--------|----------|
| Run Analysis | Disabled if missing order or PDFs; shows spinner until POST analyze returns |
| Delete | Confirmation modal → DELETE → redirect to dashboard |

**Sections** (tabs or sidebar):

#### Order Data (FR-1.8.4)
- Table preview: first 100 rows from `order_rows` (new API or embed in detail)
- **Download** → `GET .../orders`

#### Invoice PDFs (FR-1.8.5)
- Table: name, size, page count, upload date
- **Download** per row

#### Analysis Results (FR-1.8.7–1.8.8)
- Visible after `has_results` or post-analyze
- Tab **Missing Order IDs:** paginated table, **Export CSV**
- Tab **Extra PDF Pages:** table with order id, file, page number, **Export ZIP**

### Run Analysis (FR-1.8.6)

- Full-page or inline blocking loader with message "Analyzing…"
- On success: refresh detail, show summary counts, switch to Results tab
- On error: toast with API error message

## API additions (if needed)

### GET /api/requests/{id}/orders/preview

```json
{
  "columns": ["Order Id", "Customer"],
  "rows": [ { "Order Id": "OD...", "Customer": "..." } ],
  "total_rows": 1523,
  "preview_limit": 100
}
```

## UI requirements

- Drag-and-drop upload zones
- Status badges: `uploaded`, `processing`, `completed`, `error` (color-coded)
- Responsive layout (usable at 1280px and 768px)
- Loading and error states on all async actions

## Acceptance criteria

- [ ] E2E: create → upload order → upload PDFs → analyze → see results → export both files
- [ ] Delete with confirmation removes request from dashboard
- [ ] Analyze button disabled when prerequisites missing
- [ ] Invalid order file shows server error message

## Test scenarios

| # | Scenario | Expected |
|---|----------|----------|
| T1 | New user flow | Completes without devtools |
| T2 | Analyze during processing | UI shows loading |
| T3 | Delete cancel | Request remains |

## Out of scope

- Login (Phase 2)
- PDF thumbnails (Phase 3)
- Tree panel left/right layout polish (Phase 3)

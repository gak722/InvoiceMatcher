# Spec: UI Polish & File Explorer

| Field | Value |
|-------|-------|
| **Phase** | 3 |
| **Requirement IDs** | 3.5.1–3.5.3 |
| **Depends on** | Phase 1 [frontend-explorer](../phase-1/frontend-explorer.md), Phase 3 preview/report specs |
| **PRD ref** | §9 |

## Summary

Refine the file-explorer layout per PRD, consolidate exports into a dropdown, and improve empty/error states and accessibility.

## Layout (FR-3.5.1)

### Request detail — two-panel explorer

**Left panel (tree):**
```
📁 Request #550e8400… (or user name)
  📄 Order Data
  📄 Invoice PDFs
  📊 Analysis Results
    ❌ Missing Orders
    📄 Extra Pages
```

- Clicking node loads content in right panel
- Expand/collapse Analysis Results when `has_results`
- Active node highlighted

**Right panel:** context content (existing tables, previews, editors)

### Dashboard polish
- Folder icons consistent with detail tree
- Status badges with accessible labels (`aria-label`)

## Export dropdown (FR-3.5.2)

Single **Export Results** button with menu:

| Item | Action |
|------|--------|
| Missing orders (CSV) | `export/missing?format=csv` |
| Missing orders (Excel) | `export/missing?format=xlsx` |
| Extra pages (ZIP) | `export/extra?format=zip` |
| Extra pages (PDF) | `export/extra?format=pdf` |
| Full report (PDF) | `export/report?format=pdf` |
| Full report (HTML) | `export/report?format=html` |

Disabled when no results; individual items disabled when count is zero.

## Empty & error states (FR-3.5.3)

| State | Message / action |
|-------|------------------|
| No requests | CTA to create first request |
| No PDFs uploaded | Hint to upload before analyze |
| No analysis yet | Explain Run Analysis |
| Zero missing | "All orders found in PDFs" |
| Zero extra | "No extra PDF pages" |
| Request error status | Show `error_message` + retry analyze |
| Network error | Retry button |

## Accessibility

- Keyboard navigation for tree and tabs
- Focus visible on interactive elements
- Form labels associated with inputs
- Color contrast WCAG AA for badges and text
- Upload zones accessible via file input + keyboard

## Acceptance criteria

- [ ] Tree navigation matches PRD hierarchy
- [ ] Export dropdown contains all formats
- [ ] Empty states documented above implemented
- [ ] axe-core or Lighthouse a11y scan: no critical issues on primary flows

## Test scenarios

| # | Scenario | Expected |
|---|----------|----------|
| T1 | Keyboard-only navigation | Can run full flow |
| T2 | Zero missing tab | Positive empty state |
| T3 | Export menu | All links work |

## Out of scope

- Full design system / Figma handoff
- Internationalization (i18n)

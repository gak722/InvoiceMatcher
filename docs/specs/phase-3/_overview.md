# Phase 3 — Enhanced UX & Reporting (Overview)

| Field | Value |
|-------|-------|
| **Duration** | 3–4 weeks |
| **Depends on** | Phase 2 complete |
| **Blocks** | — (v1.0 complete) |

## Goal

Improve review workflow with PDF previews and manual ID correction, deliver stakeholder-ready reports, persist audit logs, and harden for production.

## Feature specs (implement in order)

1. [audit-analytics](./audit-analytics.md) — persistence first (instrument other features)
2. [pdf-preview](./pdf-preview.md)
3. [manual-correction](./manual-correction.md)
4. [reporting](./reporting.md)
5. [ui-polish](./ui-polish.md)
6. [production-hardening](./production-hardening.md)

## Out of scope

- OCR, ERP integration, multi-tenant orgs, email/webhooks

## Exit criteria

- [ ] Manual ID correction + re-reconcile updates results
- [ ] Extra pages preview in browser; combined PDF export
- [ ] Report suitable for finance handoff
- [ ] Admin views audit trail per request
- [ ] Phase 1 & 2 user stories pass with auth

## Definition of done

v1.0 complete when this phase exit criteria and [development_phases.md](../development_phases.md) project DoD are met.

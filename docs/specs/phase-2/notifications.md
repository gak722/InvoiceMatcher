# Spec: In-App Notifications

| Field | Value |
|-------|-------|
| **Phase** | 2 |
| **Requirement IDs** | 2.2.1–2.2.2 |
| **Depends on** | [background-processing](./background-processing.md) |
| **PRD ref** | §3.6 |

## Summary

Notify the user when background analysis completes or fails, using polling and toast/banner UI.

## User stories

- As an **Analyst**, I want a notification when analysis finishes so I do not have to watch the progress bar.

## Functional requirements

### FR-2.2.1 Completion notification

When `analysis-status` transitions to `completed` or `failed`:

- Show toast: "Analysis complete — 3 missing, 1 extra" or "Analysis failed: {message}"
- If user is on request detail page, auto-refresh results section
- Optional: browser tab title flash `(!)` while tab inactive

### FR-2.2.2 Polling lifecycle

- Poll `GET /api/requests/{id}/analysis-status` every 2s while status ∈ `queued`, `parsing`, `reconciling`
- Stop polling on `completed`, `failed`, or component unmount
- Clear interval on route navigation (no memory leak)
- Max poll duration: 30 minutes then show "Taking longer than expected" with manual refresh

### FR-2.2.3 Global notification (optional)

If user navigates away during analysis:

- Dashboard shows badge on request row when analysis completes (requires `analysis_completed_at` or poll list)
- Or: poll only on detail page (simpler MVP for Phase 2)

**Phase 2 minimum:** notification on request detail page.

## UI components

- `AnalysisProgressBar` — percent from status payload
- `useAnalysisPoller(requestId)` hook — encapsulates poll/stop logic
- Toast library or simple banner component

## Acceptance criteria

- [ ] Progress bar updates during analysis
- [ ] Toast on success with summary counts
- [ ] Toast on failure with error message
- [ ] Navigating away stops polling (verify no network spam in devtools)

## Test scenarios

| # | Scenario | Expected |
|---|----------|----------|
| T1 | Stay on page until done | Toast + results visible |
| T2 | Navigate away mid-run | Polling stops |
| T3 | Failed analysis | Error toast |

## Out of scope

- Email notifications
- Webhooks
- Push notifications

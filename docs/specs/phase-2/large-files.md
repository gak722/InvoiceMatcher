# Spec: Large File Handling

| Field | Value |
|-------|-------|
| **Phase** | 2 |
| **Requirement IDs** | 2.3.1–2.3.2 |
| **Depends on** | Phase 1 upload specs |
| **PRD ref** | §3.2, §4 |

## Summary

Support uploads approaching size limits via streaming/chunked upload and maintain efficient bulk DB import at 50k rows.

## User stories

- As an **Analyst**, I want to upload large PDF batches without timeouts.

## Functional requirements

### FR-2.3.1 Chunked / streaming upload

**Trigger:** Implement when single-request multipart uploads fail near limits (e.g. 50 MB PDF, 10 MB Excel).

**Approach options (pick one):**

| Option | Description |
|--------|-------------|
| A | Multipart upload with increased server timeout + streaming write to storage |
| B | TUS resumable upload protocol |
| C | Presigned S3 multipart (requires S3 spec) |

**Minimum for Phase 2:**

- API streams request body to storage without loading full file in memory
- Nginx/proxy `client_max_body_size` documented
- Upload timeout ≥ 5 minutes for large PDFs

### FR-2.3.2 Bulk order import

- Keep batch insert from Phase 1
- Add benchmark test: 50k rows < 60s
- If slow: `COPY` (Postgres) or larger batch size

## API changes (if chunked)

### POST /api/requests/{id}/pdfs/chunked (optional)

Document only if implemented; otherwise streaming on existing endpoint is sufficient.

## Acceptance criteria

- [ ] 49 MB PDF uploads successfully
- [ ] 50k row CSV imports within target time
- [ ] Memory usage during upload does not exceed 2× file size (streaming)

## Test scenarios

| # | Scenario | Expected |
|---|----------|----------|
| T1 | 45 MB PDF | Success |
| T2 | 50k rows | Import < 60s |
| T3 | Concurrent 3 uploads | No corruption |

## Out of scope

- 100 MB PDF (PRD performance mentions 100 MB — document as stretch or increase limit with streaming)

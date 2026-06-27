# Spec: S3 Object Storage

| Field | Value |
|-------|-------|
| **Phase** | 2 |
| **Requirement IDs** | 2.4.1–2.4.3 |
| **Depends on** | Phase 0 [storage](../phase-0/storage.md) |
| **PRD ref** | §3.1, §4, §12 |

## Summary

Implement production S3 storage backend using the Phase 0 abstraction. Local disk remains default for development.

## Functional requirements

### FR-2.4.1 S3 backend

Env vars:

| Variable | Purpose |
|----------|---------|
| `STORAGE_BACKEND` | `s3` in staging/prod |
| `AWS_ACCESS_KEY_ID` | Credentials |
| `AWS_SECRET_ACCESS_KEY` | Credentials |
| `AWS_REGION` | e.g. `us-east-1` |
| `S3_BUCKET` | Bucket name |
| `S3_PREFIX` | Optional key prefix |

Use `boto3` (Python) or `@aws-sdk/client-s3` (Node).

### FR-2.4.2 Download security

- Bucket is **private** (block public access)
- Downloads proxied through API (`GET .../orders`, `GET .../pdfs/{id}/download`) — API reads from S3 and streams
- Alternative: short-lived presigned URLs generated server-side for downloads only (document if used)

### FR-2.4.3 Path compatibility

Keys identical to local layout:
```
requests/{request_id}/orders/{filename}
requests/{request_id}/pdfs/{filename}
requests/{request_id}/extra_pages/error_{order_id}.pdf
```

Worker must read PDFs from S3 (download to temp file for pdfplumber if needed).

## Migration

- New uploads in staging go to S3
- Optional script to copy local `data/storage` → S3 for existing dev data
- No key format change between backends

## Acceptance criteria

- [ ] `STORAGE_BACKEND=s3` passes storage round-trip tests
- [ ] Full workflow works on staging with S3
- [ ] `STORAGE_BACKEND=local` still works for dev
- [ ] Bucket has no public read policy

## Test scenarios

| # | Scenario | Expected |
|---|----------|----------|
| T1 | Upload + download via API | Correct bytes |
| T2 | Worker analyze on S3-stored PDFs | Completes |
| T3 | Delete request | S3 objects removed |

## Out of scope

- Cross-region replication
- Glacier lifecycle policies

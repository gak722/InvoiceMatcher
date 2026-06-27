# Spec: File Storage Abstraction

| Field | Value |
|-------|-------|
| **Phase** | 0 |
| **Requirement IDs** | 0.4 |
| **Depends on** | [project-layout](./project-layout.md) |
| **PRD ref** | §12 |

## Summary

Introduce a storage interface with a working local-disk implementation and an S3 stub. All file paths follow PRD conventions so Phase 1+ never hard-code filesystem logic in business code.

## Functional requirements

### FR-0.4.1 Storage interface

Required methods:

```typescript
// Conceptual interface — adapt to Python Protocol or TS interface
interface StorageBackend {
  put(key: string, data: Buffer | ReadableStream, contentType?: string): Promise<void>;
  get(key: string): Promise<Buffer | ReadableStream>;
  delete(key: string): Promise<void>;
  exists(key: string): Promise<boolean>;
  list(prefix: string): Promise<string[]>;
}
```

Factory selects implementation from `STORAGE_BACKEND` env (`local` | `s3`).

### FR-0.4.2 Path conventions

| Asset | Key pattern |
|-------|-------------|
| Order file | `requests/{request_id}/orders/{filename}` |
| Invoice PDF | `requests/{request_id}/pdfs/{filename}` |
| Extra page PDF | `requests/{request_id}/extra_pages/error_{order_id}.pdf` |

Helper functions build keys; callers pass `request_id` and filename only.

### FR-0.4.3 Local disk implementation

- Root: `STORAGE_LOCAL_PATH` (default `./data/storage`)
- Create directories on `put` if missing
- `delete` removes file; `list` returns keys under prefix (relative to root)
- Path traversal prevented: reject keys containing `..`

### FR-0.4.4 S3 stub

- Class exists with same interface
- Methods raise `NotImplementedError` or log warning until Phase 2
- Or: no-op `put`/`get` with clear error message directing to use `local`

## Acceptance criteria

- [ ] Unit test: put → exists → get → delete round-trip on local backend
- [ ] Keys with `..` rejected
- [ ] `list("requests/{id}/")` returns uploaded keys
- [ ] Business code imports only `StorageBackend`, not `fs`/`boto3` directly

## Test scenarios

| # | Scenario | Expected |
|---|----------|----------|
| T1 | Put file at valid key | Readable at same key |
| T2 | Key `../../etc/passwd` | Rejected |
| T3 | `STORAGE_BACKEND=s3` in Phase 0 | Stub fails clearly or documented skip |

## Out of scope

- Signed URLs
- Multipart upload
- S3 full implementation (Phase 2)

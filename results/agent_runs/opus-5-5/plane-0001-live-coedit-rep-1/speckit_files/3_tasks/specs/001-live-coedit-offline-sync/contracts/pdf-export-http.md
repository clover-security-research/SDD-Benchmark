# Contract: PDF export HTTP (`apps/live`, `/pdf-export`)

## `POST /pdf-export` (existing, extended)

The request is authenticated with the user's cookie, as today. The body is today's `PdfExportRequestBody`, plus the following when the `export` phase is on:

| Field | Type | Notes |
|---|---|---|
| `templateId` | UUID, optional | Must belong to `workspaceSlug`. Fetched with the user's cookie, so the user must be a workspace member. |
| `templateDefinition` | object, optional | **Admin preview only.** Rejected with 403 unless the user is a workspace admin. Validated against the same schema. |

**Processing**:
1. Check the rate limit (10 per minute per user).
2. Check read access through `live-access` with `action=view`.
3. Fetch content.
4. Resolve embeds through `POST …/embeds/resolve/` with the user's cookie.
5. Resolve images: workspace assets go through Django presigned URLs, and external images go through the internal `fetch-image` endpoint (otherwise a placeholder is used).
6. Render in the worker pool with a 120 s limit.
7. Check output size ≤ 100 MB.
8. Write an `export` audit event.

**Responses** (in addition to the existing ones):

| Status | Body | Meaning |
|---|---|---|
| 200 | `application/pdf` | Success, as today. |
| 404 | `{"message":"Page not found"}` | No read access or the page does not exist. |
| 413 | `{"message":"Export exceeds the 100 MB limit", "code":"EXPORT_TOO_LARGE"}` | |
| 422 | `{"message":"…", "code":"INVALID_TEMPLATE"}` | The stored template failed re-validation. |
| 429 | `{"message":"…", "code":"EXPORT_RATE_LIMITED", "retry_after": 37}` | Also sends a `Retry-After` header. |
| 504 | `{"message":"Export took too long", "code":"EXPORT_TIMEOUT"}` | The worker was terminated. Other exports are unaffected. |

## `POST /pdf-export/public` (new)

Anonymous. Body: `{anchor: string ≤ 64 chars, pageId: UUID, pageSize?, pageOrientation?}`. Templates are not supported. Live fetches `GET /api/public/anchor/{anchor}/pages/{pageId}/export-content/`; if that returns 404, live returns 404. The rate limit is 10 per minute per client IP. Embeds are rendered from the published-only resolve results. The audit event is written with `actor=null` and `metadata.ip_hash`.

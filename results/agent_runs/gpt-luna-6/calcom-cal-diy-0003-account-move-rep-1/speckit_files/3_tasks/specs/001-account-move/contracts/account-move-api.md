# Account Move Application API Contract

The browser experience uses the repository's Next.js route handlers for binary transfer and tRPC for typed operations. Every endpoint checks the global `account-move` feature flag on the server. UI visibility is not an authorization boundary.

## Binary and external-source routes

| Operation | Route | Access and behavior |
|---|---|---|
| Upload a bundle | `POST /api/account-move/imports/file` | Signed-in user, multipart bundle; bounded streaming read using configured byte limit. The initiating user becomes the import owner. |
| Fetch a bundle link | `POST /api/account-move/imports/link` | Signed-in user; accepts a source URL, validates it with the safe-fetch policy, and stores the retrieved source for 30 days. |
| Download current export | `GET /api/account-move/exports/current` | Signed-in owner; streams current unexpired export. |
| Retrieve share export | `GET /api/account-move/exports/{token}` | Possession of unguessable token; no login required; token is hashed at rest, expires in seven days, and is revoked on export replacement/deletion. Response is private, no-store, and no-referrer. |
| Start Cal.com preparation | `POST /api/account-move/imports/cal-com` | Signed-in user; API key is supplied over TLS, used only for API v2 requests, and discarded when normalization finishes. Request uses standard host unless a validated self-hosted host is supplied. |
| Import sign-up | `POST /api/account-move/signup` | Unauthenticated signup flow; requires feature enabled, signup open, standard signup protections, valid bundle, and an email not already registered. It creates the account only after validation and password checks. |

For every remote fetch, the server accepts only HTTP(S), rejects URL credentials, blocks loopback/private/link-local/reserved addresses, validates DNS and redirects, applies timeout and streaming byte caps, and reports sanitized source failures. Requests carrying files or credentials must not be logged with bodies or query strings.

## Owner tRPC operations

Namespace: `viewer.accountMove` (exact router filenames may follow current naming conventions).

| Procedure | Input | Result |
|---|---|---|
| `createExport` | none | Export status and one-time share URL when ready; raw token is returned only to the owner in this response. |
| `getExport` | none | Current export metadata and expiry, excluding storage keys and token hashes. |
| `deleteExport` | none | Revokes link immediately and schedules artifact deletion. |
| `previewImport` | `{ importId }` | Sanitized counts, create/update/skip/conflict estimates, warnings, and supported sections; no credential payloads. |
| `confirmImport` | `{ importId, selectedSections }` | Queues only validated selected sections and returns current state. |
| `getImport` | `{ importId }` | Owner-authorized status and sanitized per-step/item outcomes. |
| `listImports` | pagination | Only imports accessible to the caller. |
| `retryImport` | `{ importId }` | Requeues retryable work while source retention is active; preserves item mappings. |

The import preview is read-only. Confirmation is explicit and repeat requests for an already queued/running import are idempotent. Server procedures reject unselected or unsupported sections and never accept destination user IDs from ordinary-user input.

## Admin tRPC operations

Namespace: `viewer.admin.accountMove`, protected by `authedAdminProcedure` and a server-side role check.

| Procedure | Input | Result |
|---|---|---|
| `createBatch` | uploaded/retrieved source IDs or validated bundle references | Batch ID plus one import ID/status per source; creates one destination account per valid bundle. |
| `listBatches` | pagination/status filters | Instance-wide batches with per-account progress summaries. |
| `getBatch` | `{ batchId }` | Batch details and reports for each child import. |
| `retryImport` | `{ importId }` | Retries a single authorized child import. |

Admin import sends password setup instructions after account creation. Signed source claims may preserve supported role/locked status only for newly created admin-import accounts. Existing account imports never change role or lock status.

## Status and errors

Operations expose the states defined in [data-model.md](../data-model.md): preparing, preview-ready, queued, running, completed, partial, failed, or expired. Each outcome is one of created, updated, skipped, failed, or conflict. Errors include a stable safe error code and actionable user message, never secret values, credential JSON, API keys, private storage paths, or raw upstream response bodies.

Expected request failures include:

- `FEATURE_DISABLED`: Account Move is unavailable on this instance.
- `SIGNUP_CLOSED`: signup-by-import is unavailable while normal signup is closed.
- `FILE_TOO_LARGE`, `INVALID_ARCHIVE`, `UNSUPPORTED_FORMAT`, `INVALID_SECTION`: bundle validation failed before applying data.
- `SOURCE_UNAVAILABLE`, `SOURCE_EXPIRED`, `SOURCE_REJECTED`: a remote bundle or image could not be fetched safely.
- `EMAIL_ALREADY_REGISTERED`: direct the person to sign in and import to their existing account.
- `IMPORT_EXPIRED`: retained source is past its 30-day retry window.
- `FORBIDDEN`: the caller does not own the import/export or is not an instance admin.
- `BOOKING_UID_CONFLICT`: an unrelated destination booking owns the requested stable UID; it is left untouched.

## Security and compatibility guarantees

- Every list, report, retry, delete, and status read checks ownership/admin authority at request time.
- Public export tokens are bearer secrets. Store only a cryptographic digest, compare safely, avoid referrer leakage, and never log tokenized URLs.
- Cal.com imports use explicit API v2 resource-version headers and do not persist the supplied API key.
- Imported webhook subscriptions start disabled.
- Applying booking data does not send email/SMS, schedule webhooks, or create calendar events.
- `account-move` defaults off. Signup-by-import also requires signup to be open under the existing signup gate.

# Contract: Web Interface (tRPC and HTTP routes)

**Feature**: [../spec.md](../spec.md) | **Plan**: [../plan.md](../plan.md)

Nothing in this feature is part of the public API (FR-057): no API v2 or v1 endpoint is added. The contract below is internal to the web app. Procedure names follow the repository's `viewer.<domain>.<action>` convention.

## tRPC procedures (`packages/trpc/server/routers/viewer/accountMove/`)

Routers translate input and map `ErrorWithCode` from services to `TRPCError` (CLAUDE.md). All inputs use Zod schemas in `*.schema.ts`.

| Procedure | Type | Who | Input | Output | Notes |
|-----------|------|-----|-------|--------|-------|
| `viewer.accountMove.export.get` | query | signed-in user | — | `{ status, sizeBytes, createdAt, expiresAt, hasLink }` | Own export only (FR-001, FR-052). Never returns the token or the storage key. |
| `viewer.accountMove.export.create` | mutation | signed-in user | `{}` | `{ exportId, status: "PENDING" }` | Replaces the active export (FR-004). Queues `account-move.export-bundle`. |
| `viewer.accountMove.export.createLink` | mutation | signed-in user | `{ exportId }` | `{ bundleUrl }` | Returns the bundle URL **once** with a fresh token. The token is replaced on each call, so the previous link stops working (FR-006). |
| `viewer.accountMove.export.delete` | mutation | signed-in user | `{ exportId }` | `{ deleted: true }` | Removes file and link at once (FR-007). |
| `viewer.accountMove.import.previewFromUpload` | mutation | signed-in user | `{ uploadId }` | `{ importPreviewToken, counts, conflicts, unknownFields }` | Runs validation only; no writes (FR-011). |
| `viewer.accountMove.import.previewFromLink` | mutation | signed-in user | `{ bundleUrl }` | same as above | Fetches via `SafeFetch`; validation only. |
| `viewer.accountMove.import.start` | mutation | signed-in user | `{ importPreviewToken, confirm: true }` | `{ importId }` | Confirms the preview (FR-011). Refused if another import for the same account is queued or running (FR-015). |
| `viewer.accountMove.import.get` | query | owner or admin | `{ importId }` | report (per-step counts, warnings, status) | FR-048. Non-owners get `NOT_FOUND` (FR-052). |
| `viewer.accountMove.import.rerun` | mutation | owner or admin | `{ importId }` | `{ importId }` | Resumes after `lastCompletedStep` (FR-047, FR-050). Refused for `FAILED` only if the source has expired (`BUNDLE_LINK` past 7 days, FR-006). |
| `viewer.accountMove.import.list` | query | signed-in user | — | own imports | FR-052. |
| `viewer.accountMove.admin.importBundles` | mutation | `ADMIN` only | `{ sources: Array<{ uploadId } \| { bundleUrl }> }` (1..31) | `{ results: [{ source, status, accountId?, reason? }] }` | FR-039 to FR-042. Skipped bundles report a reason (FR-041). |
| `viewer.accountMove.admin.listImports` | query | `ADMIN` only | pagination | all imports on instance with entry point, source, status | FR-051. |
| `viewer.accountMove.calcom.start` | mutation | signed-in user | `{ apiKey, baseUrl? }` | `{ importId }` | `apiKey` is used in memory only and never stored (FR-045). `baseUrl` defaults to the Cal.com cloud API (FR-043). |
| `viewer.accountMove.signUp.importPreview` | mutation (public, rate-limited) | anonymous | `{ uploadId }` or `{ bundleUrl }` | `{ email, usernameAvailable, alreadyExists }` | Only checks; never creates. Returns `alreadyExists` so the form can direct the person to sign in (FR-038). |

Feature flag: every procedure first checks `account-move` (FR-053) and returns `NOT_FOUND` when disabled.

Admin procedures check `role === "ADMIN"` in the router and again in `apps/web/app/(use-page-wrapper)/settings/admin/account-moves/page.tsx` (CLAUDE.md: permission checks in `page.tsx`).

## HTTP route handlers (`apps/web/app/api/account-move/`)

### `POST /api/account-move/uploads`

- Auth: a signed-in session, or a sign-up session for sign-up import (FR-035). Admin import requires `ADMIN`.
- Body: `multipart/form-data` with one `file` field.
- Checks before reading the body: `Content-Length` must not exceed the configured maximum (`ACCOUNT_MOVE_MAX_BUNDLE_BYTES`, default 200 MB, FR-054). While streaming, the byte count is enforced again.
- Response: `201 { uploadId, sizeBytes }` on success. `413 { code: "BUNDLE_TOO_LARGE", maxBytes }` when refused (spec User Story 1 scenario 4). Refusal writes nothing.
- The file is stored under the instance's storage with a 30-day retention (FR-049).

### `GET /api/account-move/bundles/[token]`

- Auth: none (FR-006). The token is 256 bits of randomness.
- Looks up `sha256(token)` against `AccountMoveExport.tokenHash` with `status = READY` and `expiresAt > now`.
- On success: `200` with `Content-Type: application/zip`, `Content-Disposition: attachment`, body streamed from the encrypted storage after decryption.
- On anything else (wrong token, expired, replaced, deleted, never existed): `404` with the same body and headers. No timing or body difference is intended (FR-006).
- Never logs the token (FR-055). Logs only a hash prefix for correlation.

### Import download for a bundle link (server side)

Done inside the import task, not exposed as a route: `SafeFetch` GETs the bundle URL. On non-2xx or HTML responses the report stores the HTTP status and the first 1 KB of the body (FR-034). Redirects follow the rules in FR-031 and FR-032.

## Pages (web app)

| Path | Purpose | Permission check |
|------|---------|------------------|
| `settings/my-account/account-move/export` | Export status, create, download, copy bundle link, delete; notice that the link gives full access and expires after 7 days (FR-008) | in `page.tsx`, signed-in user |
| `settings/my-account/account-move/import` | Upload or paste link, preview, confirm, Cal.com key entry | in `page.tsx`, signed-in user |
| `settings/my-account/account-move/imports/[uuid]` | Import report, re-run | in `page.tsx`, owner or admin (FR-050) |
| `settings/admin/account-moves` | All imports, entry point, source, status, report, re-run (FR-051) | in `page.tsx`, `ADMIN` |
| `auth/signup` (existing) | Section "Moving from another Cal.diy or Cal.com? Bring your account." below the form (FR-035) | public, feature flag |

All UI strings are added to `packages/i18n/locales/en/common.json` (CLAUDE.md).

## Emails

- `AccountMoveExportReady`: sent when an export becomes `READY` (FR-005). Contains no link token; the user opens the export page to copy the link.
- Set-password email for admin-created accounts: the existing forgot-password template (FR-042).
- Verify-email for sign-up by import: the existing verify-email flow (FR-036).

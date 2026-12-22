# Contract: HTTP Route Handlers (App Router)

**Location**: `apps/web/app/api/account-move/**/route.ts`. Handlers are thin. They authenticate, check the `account-move` flag, parse input with Zod, and call services from `@calcom/features/account-move/di/*.container`. Errors thrown as `ErrorWithCode` are mapped to HTTP status codes with `getHttpStatusCode`. All responses that are not file streams are JSON `{ message: <i18n key> , code?: <ErrorCode> }`.

Common to all routes:
- When the flag is off, responses are `404` (indistinguishable from "not found").
- `Cache-Control: no-store`.
- Request bodies are streamed. The handler never buffers more than one 4 MiB chunk.
- `export const runtime = "nodejs"`.

---

## GET `/api/account-move/bundle/{exportUid}/{token}` — public bundle link (FR-006, FR-008)

| Aspect | Contract |
|--------|----------|
| Auth | None. |
| Rate limit | `checkRateLimitAndThrowError({ rateLimitingType: "core", identifier: "account-move:bundle:" + piiHasher.hash(ip) })` |
| Success | `200`, `Content-Type: application/zip`, `Content-Disposition: attachment; filename="calmove-….calmove.zip"`, `Content-Length`, `Referrer-Policy: no-referrer`, `X-Content-Type-Options: nosniff`. The body is streamed from `AccountMoveFileChunk`. An `AccountExportDownload { via: "LINK", ipAddress, userAgent }` row is written before streaming starts. |
| Any failure (unknown uid, wrong token, expired, deleted, replaced, not ready, flag off) | `404 { "message": "account_move_link_not_valid" }`. The body and the timing are identical in every case (constant-time compare against a dummy hash for unknown uids). |
| Logging | The path is logged as `/api/account-move/bundle/{uid}/[redacted]`. |

## GET `/api/account-move/exports/{exportUid}/download` — owner download

| Aspect | Contract |
|--------|----------|
| Auth | Session (`getServerSession`). The export must have `userId === session.user.id`. If it does not, the response is `404`. |
| Success | Same as the public link, with `via: "OWNER"`. |

## POST `/api/account-move/uploads` — upload a bundle for import

| Aspect | Contract |
|--------|----------|
| Auth | Session. With `?context=admin`, the caller must have `role === "ADMIN"`; otherwise `403`. |
| Request | `Content-Type: application/zip` or `application/octet-stream`. Raw body (one bundle per request; the client sends admin batches as parallel requests). The `X-File-Name` header is optional and used for display only (sanitised, ≤ 255 characters). |
| Limits | `Content-Length` > cap → `413 { message: "account_move_bundle_too_large", limitBytes }`. Streaming also aborts at the cap. The first 4 bytes must be the ZIP magic, or the response is `415 account_move_not_a_bundle`. |
| Success | `201 { "fileId": "uuid", "sizeBytes": 123 }`. Creates an `AccountMoveFile { purpose: IMPORT_UPLOAD, ownerUserId: session.user.id, expiresAt: +30d }`. Nothing is analysed yet. The client then calls `viewer.accountMove.import.createDraft` or `viewer.admin.accountMoves.adminImport.createDrafts`. |
| Ownership | A `fileId` can only be used by the user who uploaded it. Services check `ownerUserId`. |

## POST `/api/account-move/signup/preview` — sign up by import, step 1 (US4)

| Aspect | Contract |
|--------|----------|
| Auth | None. |
| Gates (in order) | 1. Rate limit identical to sign-up: `identifier: "api:signup:" + piiHasher.hash(ip)`. 2. `checkCfTurnstileToken` (`cf-access-token` header). 3. Sign-up enabled (`NEXT_PUBLIC_DISABLE_SIGNUP` / `disable-signup` flag); if it is closed, the response is `403 { message: "signup_disabled" }`. 4. The `account-move` flag. |
| Request | Either a `multipart/form-data` field `bundle` (file), or JSON `{ "bundleUrl": "https://…" }`. |
| Fetch policy | `anonymous` context: **public destinations only**, with no trusted-source exception (FR-029). Blocked destinations return `400 { code: "AccountMoveFetchBlocked", message: "account_move_fetch_blocked_upload_instead" }`. |
| Processing | Analysis runs synchronously with a 60 s budget for the fetch plus a bounded parse (`maxDuration = 300`). The bundle is stored as `IMPORT_UPLOAD` / `IMPORT_PULLED` with `ownerUserId = null`. |
| Success | `200 { "previewToken": "<opaque 32B base64url>", "expiresAt": "ISO", "preview": ImportPreviewDto, "account": { "email": "…", "name": "…", "username": "chosen-or-alternative", "usernameWasTaken": true } }` |
| Existing email | `409 { code: "AccountMoveEmailExists", message: "account_move_signup_email_exists_sign_in" }`. Nothing is stored. |
| Invalid bundle | `422 { code: "AccountMoveInvalidBundle", message: "<i18n key>", details: [{ path, reason }] }` (≤ 20 details). |

## POST `/api/account-move/signup/confirm` — sign up by import, step 2

| Aspect | Contract |
|--------|----------|
| Auth / gates | Same gates as preview (rate limit, Turnstile, sign-up open, flag). |
| Request (JSON) | `{ "previewToken": string, "password": string (existing signup password rules), "username"?: string, "language"?: string }` |
| Behaviour | Re-checks that the email does not exist (`409` if it does), creates the user (`emailVerified: null`, `creationSource: WEBAPP`), applies the PROFILE allowlist, sends the **existing** email verification (`sendEmailVerification`), sets `targetUserId`, and confirms and queues the import. Apps are skipped, because no move code is accepted at sign-up in v1, and are reported as `reconnect_needed`. |
| Success | `201 { "importUid": "…", "redirectTo": "/auth/verify-email" \| "/bookings/upcoming" }`. The redirect follows the existing sign-up behaviour for the `email-verification` flag. |
| Errors | `410 account_move_preview_expired` when the token is expired or used; `409 AccountMoveEmailExists`; `422` for password or username validation. |

**Decision recorded**: v1 sign-up by import does not accept a move code. Accepting one would let an anonymous request plant OAuth tokens into a freshly created, unverified account. Users import apps afterwards with *Import into my account* (a re-run with the same bundle and the code), which is idempotent. This narrows US4 slightly. The spec's US4 acceptance scenarios do not mention apps.

## POST `/api/account-move/calcom` — Import from Cal.com (US6)

| Aspect | Contract |
|--------|----------|
| Auth | Session. |
| Request (JSON) | `{ "apiKey": string (≤ 512), "baseUrl"?: string (default env / `https://api.cal.com/v2`) }` |
| Why a route handler and not tRPC | It needs `maxDuration = 300` for paginated reads, and the key must be used only within this request (R6). |
| Behaviour | Validates `baseUrl` with `MoveFetchService` (`calcom` context: trusted sources allowed for signed-in users, metadata always blocked). Reads `/me`, `/schedules`, `/event-types` and `/bookings`, converts them to bundle v1, stores the result as `IMPORT_CALCOM`, and creates the draft import (`wayIn: CALCOM`, `status: PREVIEW_READY`, preview computed inline). The key is dropped when the request ends. Request and error logging uses `redactAccountMove`. |
| Success | `201 { "importUid": "…" }` and the client navigates to the preview page. |
| Errors | `401`/`403` from Cal.com → `400 { code: "AccountMoveCalComInvalidKey", message: "account_move_calcom_invalid_key" }`. Network errors → `502 { code: "AccountMoveCalComUnreachable", diagnostics: FetchDiagnosticsDto }` (no key, no headers). |

## GET `/api/cron/account-move-cleanup` — retention (internal cron)

Authenticated in the same way as the existing `apps/web/app/api/cron/*` routes (`CRON_API_KEY`). It calls `AccountMoveRetentionService.purgeExpired()` and returns `{ exportsExpired, importsPurged, filesDeleted }`.

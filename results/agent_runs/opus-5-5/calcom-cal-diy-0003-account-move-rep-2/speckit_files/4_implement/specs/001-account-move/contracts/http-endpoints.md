# Contract: HTTP Endpoints (App Router route handlers)

**Feature**: 001-account-move. All handlers live under `apps/web/app/api/` and are wrapped with `defaultResponderForAppDir`. When the `account-move` flag is off, every endpoint below returns `404 {"message":"Not found"}`.

Common rules:

- No handler logs a request URL with its query string, request headers, request bodies, tokens, move codes or API keys. Only `redactUrl()` output is logged.
- Error bodies use the standard `{ "message": string, "code"?: string }` shape produced by `HttpError` and `ErrorWithCode`.

---

## 1. Bundle link (download, no session)

`GET /api/account-move/bundle/{exportUid}?token={token}`

| Case | Response |
|---|---|
| Flag on, export `READY`, `now < expiresAt`, `sha256(token)` equals `tokenHash` (constant-time) | `200`, body = ZIP stream (chunks streamed in order) |
| Anything else: unknown UID, missing or wrong token, expired, `DELETED`/`PENDING`/`FAILED`, flag off | `404 {"message":"Not found"}`, the same body and timing class for every case |
| Rate limit exceeded (`core`, identifier `accountMove:bundle:{hash(ip)}`) | `429` |

Headers on `200`:

- `Content-Type: application/zip`
- `Content-Length`
- `Content-Disposition: attachment; filename="cal-account-<username>-<date>.zip"`
- `Cache-Control: no-store, private, max-age=0`
- `Pragma: no-cache`
- `Referrer-Policy: no-referrer`
- `X-Robots-Tag: noindex`
- `X-Content-Type-Options: nosniff`

The same `Cache-Control`, `Referrer-Policy` and `X-Robots-Tag` headers are also set on `404` and `429`.

The link can be used any number of times until it expires (US1-AS2).

## 2. Chunked upload

All three routes accept either an authenticated session or an anonymous `X-Upload-Token` (for sign-up). An authenticated upload sets `ownerUserId`. An anonymous upload is bound by the upload token.

### 2a. Create upload session

`POST /api/account-move/uploads`

Request JSON: `{ "sizeBytes": number, "purpose": "settings" | "signup" | "admin" }`

- The request is refused with `413 {"code":"bundle_too_large"}` when `sizeBytes > ACCOUNT_MOVE_MAX_BUNDLE_MB`.
- `purpose = "admin"` requires an admin session. `purpose = "signup"` requires sign-up to be enabled (`ensureSignupIsEnabled`). Anonymous calls are only allowed with `"signup"`.
- Rate limit: `core`, keyed by user ID or by IP hash for anonymous callers.

Response `201`: `{ "uploadId": "uuid", "uploadToken": "base64url(32B)", "partSize": 4194304, "expiresAt": "…" }`

The `uploadToken` is returned once and stored only as a hash.

### 2b. Upload a part

`PUT /api/account-move/uploads/{uploadId}/parts/{index}`

- Headers: `Content-Type: application/octet-stream` and `X-Upload-Token` (always required, even when a session is present).
- Body: raw bytes, at most `partSize`.
- `index` must be in `0..ceil(sizeBytes/partSize)-1`. Re-sending an index replaces that part, so the call is idempotent.
- Responses:
  - `204` on success.
  - `413` when the running total would exceed the declared size or the max.
  - `404` for an unknown upload, a wrong token, or an expired or already completed upload.

### 2c. Complete upload

`POST /api/account-move/uploads/{uploadId}/complete`, header `X-Upload-Token`.

- The server checks that all parts are present and that the total equals the declared size. It computes the SHA-256 and sets `completedAt`.
- Response `200`: `{ "uploadId": "uuid", "sizeBytes": number, "sha256": "hex" }`
- A completed upload is then referenced by `uploadId` in the tRPC `createImport*` calls (see [trpc-procedures.md](./trpc-procedures.md)), or by the sign-up import route below.
- Uploads that are not completed within 1 hour are deleted by cleanup.

## 3. Sign up by import

### 3a. Start intake (anonymous)

`POST /api/auth/signup/import/intake`

Request JSON: `{ "source": { "uploadId": string, "uploadToken": string } | { "link": string }, "cfToken"?: string }`

Checks run in this order:

1. IP rate limit `api:signup-import:{hash(ip)}`.
2. Turnstile, as for regular sign-up.
3. `ensureSignupIsEnabled`. Sign-up disabled → `403`; the UI does not offer the option (US3-AS5).
4. The `account-move` flag.

A link source is downloaded by the intake job through `SafeFetcher`, under the same outbound rules as FR-026 (FR-031).

Response `202`: `{ "importUid": "uuid", "claimToken": "base64url(32B)" }`

The claim token is shown to and kept by the browser only. It is stored as a hash.

### 3b. Poll intake / preview

`GET /api/auth/signup/import/{importUid}`, header `X-Claim-Token`.

Response `200`: `{ "status": "VALIDATING" | "AWAITING_CONFIRMATION" | "REJECTED", "preview"?: ImportPreview, "report"?: { "rejectedReason", "download" } }`

- `preview.profile.emailAlreadyExists = true` → the UI shows "An account with this email already exists. Sign in and use Import into my account." (US3-AS3).
- When the username is taken, `preview.profile.usernameAvailable = false` and the preview includes a `suggestedUsername` (US3-AS4).
- A wrong claim token returns `404`.

### 3c. Create account and start import

`POST /api/auth/signup/import/{importUid}/confirm`, header `X-Claim-Token`.

Request JSON: `{ "username": string, "password": string, "moveCode"?: string, "language"?: string }`

The same checks as 3a are repeated. The password must pass the same strength rule as regular sign-up. The username must be available, and when `IS_PREMIUM_USERNAME_ENABLED` it must not be premium.

| Case | Response |
|---|---|
| An account with the bundle's email exists | `409 {"code":"account_exists_sign_in_and_import"}`. No account is created or changed. |
| Username taken | `409 {"code":"username_taken","suggestion":"ada-2"}` |
| Success | `201 {"importUid": "…", "next": "/auth/verify-email" \| "/auth/login"}` |

On success the user is created from the profile allowlist plus the bundle email, with `emailVerified = null`, and `sendEmailVerification` is called (it applies the normal policy). The move code is applied as in `confirmImport`, and the import is queued.

## 4. Import from Cal.com

`POST /api/account-move/calcom` (authenticated session required; `maxDuration = 300`)

Request JSON: `{ "apiKey": string, "apiBaseUrl"?: string }`. `apiBaseUrl` defaults to `https://api.cal.com/v2`.

- `apiBaseUrl` is fetched only through `SafeFetcher` (FR-026).
- `apiKey` is used in memory only. It is never stored, logged or included in an error (FR-032).
- Rate limit: `core`, identifier `accountMove:calcom:{userId}`.

| Case | Response |
|---|---|
| Converted and stored | `202 {"importUid": "…"}`. The import is `AWAITING_CONFIRMATION` with `wayIn = CALCOM` and a preview. Continue with tRPC `getImport` / `confirmImport`. |
| Cal.com returned non-2xx | `502 {"code":"calcom_request_failed","status": 401, "excerpt": "<≤1 KB plain text>"}` (US5-AS2) |
| Address refused by outbound rules / unreachable / timeout | `502 {"code":"calcom_unreachable","message":"…"}` |

## 5. Cleanup cron

`GET /api/cron/account-move-cleanup`

- Auth: `?apiKey=CRON_API_KEY` or `Authorization: Bearer CRON_SECRET`; otherwise `403`.
- Scheduled hourly in `apps/web/vercel.json`.
- Response `200`: `{ "exportsDeleted": n, "importsExpired": n, "uploadsDeleted": n, "locksReleased": n }`.

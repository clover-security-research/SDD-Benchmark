# Contract: HTTP Routes

Located in `apps/web/app/api/`. These routes move bytes or start background work; everything else is [tRPC](./trpc.md). They are internal to the web app, except the bundle link.

**Common rules**
- With the feature switch off, every route returns 404.
- "Session" means a signed-in, unlocked user.
- State-changing routes require a JSON or `application/octet-stream` body and a same-origin `Origin` header (403 otherwise).
- Errors: `{ "code": "STABLE_CODE", "message": "translated text" }`. 429 when a quota is exceeded.
- Someone else's object always gives 404.

## Export

### `POST /api/account-move/exports` (session)

`{ "password"?: string, "totpCode"?: string }`

Password accounts need the password, plus the TOTP code if two-factor is on. SSO accounts rely on the session, plus the code if two-factor is on. Refused with 403 `IMPERSONATION_NOT_ALLOWED` while impersonated.

`202 { "exportId", "moveCode", "expiresAt" }`. The only response that ever contains the move code; `Cache-Control: no-store`. Replaces an existing export.

### `GET /api/account-move/bundles/{exportId}?key={secret}` (public)

- `200`: streamed file, `Content-Disposition: attachment`, `Content-Length`, `Cache-Control: private, no-store`, `Referrer-Policy: no-referrer`, `X-Content-Type-Options: nosniff`, `X-Robots-Tag: noindex`.
- `404 { "code": "BUNDLE_NOT_AVAILABLE" }`: identical for unknown, deleted, expired, unfinished, wrong secret, locked owner and feature off.

Does not use `defaultResponderForAppDir`, which records full URLs.

## Upload

Session, or an anonymous staging token for sign-up.

| Route | Body | Result |
|---|---|---|
| `POST /api/account-move/uploads` | `{ "sizeBytes", "purpose": "import" \| "signup", "cfToken"? }` | `201 { "fileId", "chunkSize": 4194304 }`. Size over the limit gives 413 |
| `PUT /api/account-move/uploads/{fileId}/chunks/{index}` | at most 4 MB of bytes | `204`; repeating an index replaces that chunk |
| `POST /api/account-move/uploads/{fileId}/complete` | `{}` | `200 { "sha256" }` |

For `purpose: "signup"` the bot check runs on the first request, which then sets the staging token as an `HttpOnly`, `SameSite=Strict` cookie limited to 24 hours. Received bytes are counted while streaming, whatever the declared size.

## Import

### `POST /api/account-move/imports` (session, or sign-up staging)

`{ "source": { "kind": "upload", "fileId" } | { "kind": "link", "url" }, "purpose": "import" | "signup", "cfToken"? }`

`202 { "importId" }`, status `PREPARING`. The client polls `accountMove.getImport`. The target is the session user for `import` and is unset for `signup`; no parameter can name a target.

### `POST /api/account-move/imports/{id}/confirm` (target user)

`{ "sha256", "moveCode"?, "keepBothSlugs": string[] }`

`202`. `409 CONTENT_CHANGED` if the hash is not the previewed one; `409 IMPORT_ALREADY_RUNNING`; `422 MOVE_CODE_WRONG` with nothing started. An omitted code skips app connections.

### `POST /api/account-move/imports/{id}/rerun` (starter, target, or admin; admin only for `ADMIN`)

`{ "source"?: …, "moveCode"? }`

`202`. Without a new source, an upload is reused and a link is downloaded again. `409 SOURCE_REQUIRED` if neither is available. Cal.com imports always return `409 SOURCE_REQUIRED` with `"kind": "calcom"`. The target, role and lock state cannot be affected.

### `POST /api/account-move/imports/calcom` (session)

`{ "apiKey", "baseUrl"?: "https://api.cal.com", "importId"? }` (`importId` for a re-run)

Converts within the request and returns `202 { "importId" }`, followed by the usual preview. `422 CALCOM_KEY_REJECTED`, `422 CALCOM_REDIRECTED`, `502 CALCOM_UNAVAILABLE`, `504 CALCOM_TIMEOUT`.

### `POST /api/auth/signup/import` (public, staging cookie)

`{ "importId", "sha256", "username", "password", "moveCode"?, "language"?, "cfToken" }`

Runs all ordinary sign-up checks. `email` is taken from the bundle; `token` is not accepted.

- `201 { "importId", "accountUnderReview"?: true }`: account created, import queued.
- `403` sign-up disabled, `409 EMAIL_HAS_ACCOUNT` (ask to sign in), `409 USERNAME_TAKEN`, `422` password policy.

## Admin

Instance admin session; 403 otherwise.

| Route | Body | Result |
|---|---|---|
| `POST /api/account-move/admin/imports` | `{ "sources": Source[] }`, 1 to 100 | `202 { "batchId", "importIds" }` |
| `POST /api/account-move/admin/imports/{batchId}/confirm` | `{ "items": [{ "importId", "sha256", "username", "moveCode"? }], "grantAdminImportIds": string[] }` | `202 { "results": [{ "importId", "status", "code"? }] }` |

Items are confirmed independently. An ID in `grantAdminImportIds` whose bundle does not claim the admin role is rejected for that item. Omitted items are not imported.

## Maintenance

### `GET /api/cron/account-move` (`CRON_API_KEY` or `Bearer CRON_SECRET`)

Every 5 minutes: resumes expired leases, deletes expired data, records reconnections. Idempotent.

## Download diagnosis codes

Stored on the import with the HTTP status, where one was received.

| Code | Meaning |
|---|---|
| `LINK_EXPIRED` | Our "not available" answer |
| `SIGN_IN_PAGE` | 401 or 403, or a redirect or page that asks to sign in |
| `WEB_PAGE` | HTML instead of a bundle |
| `NOT_A_BUNDLE` | Other unexpected content |
| `HTTP_ERROR` | Other 4xx or 5xx |
| `TIMED_OUT`, `CONNECTION_FAILED`, `TLS_FAILED` | Network failure |
| `ADDRESS_NOT_ALLOWED` | Refused by the network policy; the resolved address is not shown |
| `TOO_MANY_REDIRECTS`, `TOO_LARGE` | Limits |

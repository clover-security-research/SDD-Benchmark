# Contract: HTTP routes (apps/web, App Router)

## `GET /api/account-move/bundle/[token]` — public
- No session. Looks up by SHA-256(token), constant-time compare.
- 200: `Content-Type: application/zip`, `Content-Disposition: attachment; filename="account.calmove"`, `Cache-Control: no-store`, streamed. Repeatable until `expiresAt` (7 days).
- Missing / wrong / expired / deleted / not READY → identical `404` body and timing class. Rate-limited per IP.
- Flag off → 404.

## `POST /api/account-move/upload` — signed-in
Multipart, one file. Enforces `ACCOUNT_MOVE_MAX_BUNDLE_MB` via `Content-Length` and streaming counter. Returns `{ uploadId }`. Rejects non-zip, bad magic, over-limit with 413/400.

## `POST /api/account-move/signup` — public when sign-up open
Multipart (`bundle` file **or** `link`) + `password`. Reuses signup validations (`NEXT_PUBLIC_DISABLE_SIGNUP`, `disable-signup` flag, watchlist, password rules, rate limit). Responses: `201 { importId, needsEmailVerification, usernameChanged }`, `409 { code: "EMAIL_EXISTS" }` (UI points to sign in + "Import into my account"), `403` when sign-up closed.

## `GET /api/cron/account-move-cleanup` — cron (API-key protected)
Deletes exports past `expiresAt` and import sources past `retainUntil`.

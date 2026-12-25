# Contract: HTTP route handlers (Next.js, `apps/web/app/api/account-move/`)

All handlers return `404` (empty body) when the `account-move` flag is off.

## GET `/api/account-move/bundle/{exportId}?token={token}` — public bundle link
- Auth: none. Rate limited by IP.
- 200: `application/zip`, `Content-Disposition: attachment; filename="account.calmove"`, `Cache-Control: no-store`. Repeatable within 7 days.
- 404, empty body, identical headers for **every** failure: unknown id, wrong token, expired, deleted, replaced, flag off (FR-006). Token compared in constant time against the stored SHA-256 hash.
- Token is never logged (access logs record the path without the query string).

## POST `/api/account-move/signup` — sign up by import
- Auth: none. Rate limited by IP. Refused (403) when `disable-signup` is on.
- Body (multipart or JSON): `{ password, bundle: <file> | bundleUrl: <string> }`.
- 200: `{ importId, username, usernameChanged: boolean }`; user is signed in and redirected to Bookings; import runs in background.
- 409 `{ code: "account_exists" }` when the bundle email already has an account; nothing changed.
- 400 for invalid/oversized/unsupported bundle (before any change).
- The created user is ordinary: no role, lock, verification or SSO claims from the bundle are honoured (FR-015).

## Cron `GET /api/cron/account-move-cleanup`
- Auth: existing cron secret. Deletes exports > 7 days and import sources > 30 days.

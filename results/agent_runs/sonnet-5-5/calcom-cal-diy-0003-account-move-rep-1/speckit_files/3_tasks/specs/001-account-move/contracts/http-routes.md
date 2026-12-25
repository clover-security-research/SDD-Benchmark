# Contract: HTTP routes (Next.js route handlers in `apps/web/app/api/account-move/`)

## `GET /api/account-move/bundle/{exportId}/{secret}` — bundle link (unauthenticated)
- 200: `application/zip`, `Content-Disposition: attachment; filename="account.calmove"`, `Cache-Control: no-store`, body is the (decrypted) bundle stream. Repeatable until expiry/deletion.
- 404 for **every** failure: wrong/missing secret, unknown id, expired, deleted, failed, flag off. Identical body and headers; constant-time compare (research R-09).
- Rate limited per IP with the existing `checkRateLimitAndThrowError` helper.

## `GET /api/account-move/export/download` — owner download (session required)
Streams the caller's ready export; 404 otherwise.

## `POST /api/account-move/upload` — bundle upload (session required, or sign-up token for sign-up by import)
`multipart/form-data` with one `.calmove` file. Streams with a byte cap (`ACCOUNT_MOVE_MAX_BUNDLE_MB`), validates structure, stores encrypted blob, returns `{ uploadId }`. Oversize/bad bundle → 400 before anything else is written.

## `POST /api/account-move/signup` — sign up by import (public, only when sign-up is open and flag on)
Body: `{ source: link|uploadId, password, ... }` plus the same captcha/bot checks as normal sign-up. Responses: `201 { importId }`; `409 { reason: "email_exists" }` (UI tells the person to sign in and use Import into my account; nothing changed); `403` signup closed/flag off.

## `GET /api/cron/account-move-cleanup` — retention sweep (cron secret required)
Deletes expired exports/imports sources per R-18; returns counts only.

## Pages (permission checks in `page.tsx`)
- `/settings/my-account/account-move` — export panel, import panel, import report/list.
- `/settings/admin/account-moves` — admin "Account moves" list; `/settings/admin/account-moves/import` — admin import.
- `/signup` — adds "Sign up by import" entry when flag on and sign-up open.

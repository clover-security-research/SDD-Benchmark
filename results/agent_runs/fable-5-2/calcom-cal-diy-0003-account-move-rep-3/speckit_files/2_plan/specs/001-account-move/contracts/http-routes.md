# Contract: HTTP routes and pages

Route handlers live under `apps/web/app/api/`. Everything that is not a file transfer or an unauthenticated flow goes through tRPC ([trpc-api.md](./trpc-api.md)).

All routes return the fixed "not available" response (below) when the `account-move` flag is off.

## Bundle link (public)

`GET /api/account-move/bundle/{exportId}.{secret}`

| Aspect | Contract |
|--------|----------|
| Authentication | None. The secret in the path is the credential (FR-008). |
| Success | `200`, body = bundle bytes (streamed). Headers: `Content-Type: application/vnd.cal.move+zip`, `Content-Disposition: attachment; filename="account.calmove"`, `Content-Length`, `Cache-Control: no-store`, `X-Robots-Tag: noindex, nofollow, noarchive`, `Referrer-Policy: no-referrer`, `X-Content-Type-Options: nosniff`. |
| Not available | `404`, `Content-Type: application/json`, body `{"message":"Not found"}`, same headers except the content ones. **Byte-identical** for: flag off, malformed token, unknown export, wrong secret, expired, deleted, not ready, owner locked or deleted (FR-009, FR-011). The secret comparison runs in every case that reaches the lookup. |
| Throttled | `429` with `Retry-After`, decided per client IP before the token is examined. Per-export failure throttling answers with the 404 above. |
| Side effects | On success: `downloadCount + 1`, `lastDownloadedAt`, `EXPORT_DOWNLOADED` event. |
| Methods | `GET` and `HEAD` only; no CORS headers. |
| Logging | The path is never logged. |

## Download for the signed-in owner

`GET /api/account-move/export/download`

Session required, not impersonated; serves the caller's own `READY` export with the same headers as above; counts as a download. No id is taken from the request. `401` without a session, `403` when impersonated, the 404 above otherwise.

## Upload parts (signed-in)

`PUT /api/account-move/imports/{importId}/parts/{index}`

| Aspect | Contract |
|--------|----------|
| Authentication | Session, not impersonated. The caller must be `startedByUserId` of an import in `RECEIVING` with source `UPLOAD`. |
| Request | Raw body, `Content-Type: application/octet-stream`, at most 4 MB, `index` from 0 in order. |
| Responses | `204` stored; `400` wrong index or empty body; `404` unknown import or not the caller's; `409` import not receiving; `413` part too large or total would exceed the instance limit (the import is failed and its parts deleted). |
| CSRF | Same-origin check on `Origin`, like other state-changing routes of the app. |

## Sign-up by import (anonymous)

All four routes apply, in this order: IP rate limit (existing sign-up limiter plus the anonymous limits of research R8), Turnstile check when configured, `disable-signup` flag and `NEXT_PUBLIC_DISABLE_SIGNUP` (→ `403 "Signup is disabled"`), `account-move` flag.

| Route | Request | Response |
|-------|---------|----------|
| `POST /api/auth/signup/import/drafts` | `{ kind: "link", url }` or `{ kind: "upload", sizeBytes }` | `201 { draftToken, partSizeBytes?, partCount? }`. `429` when the IP already has an unfinished draft or exceeded the rate. |
| `PUT /api/auth/signup/import/drafts/parts/{index}` | Header `X-Draft-Token`; raw body ≤ 4 MB | As for upload parts above. |
| `POST /api/auth/signup/import/drafts/complete` | Header `X-Draft-Token` | `202` |
| `GET /api/auth/signup/import/drafts` | Header `X-Draft-Token` | `200 { status, account?: { email, username, name }, sections?: Array<{ section, count }>, failureCode? }`. No response excerpt, no item lists, no indication whether the email already has an account (FR-041, FR-050). |
| `POST /api/auth/signup/import` | Header `X-Draft-Token`; `{ password, language? }` | `201 { emailVerificationRequired: boolean }` — account created; import queued or parked. `409 { message: "Username or email is already taken" }` — identical to ordinary sign-up; draft discarded. `422` password does not meet the rules. `410` draft expired. |

The draft token is 32 random bytes, base64url, returned once, stored hashed, valid 30 minutes, and carried in a header so it does not end up in URLs or access logs.

After `201` the client signs in with the email and the password just chosen through the normal credentials flow; no session is issued by this route.

## Email confirmation hook

`GET /api/auth/verify-email` (existing): after it marks the address as confirmed, it asks `AccountImportService` to release any import of that user parked in `AWAITING_EMAIL_VERIFICATION`. No change to its request or response.

## Scheduled routes

| Route | Schedule | Purpose |
|-------|----------|---------|
| `GET /api/tasks/cron` (existing) | every minute | Runs the three new task types. |
| `GET /api/cron/account-move-cleanup` (new, protected with `Authorization: Bearer $CRON_SECRET` like `/api/tasks/cron`) | hourly | Deletes blobs of exports past 7 days, imports past `bundleRetainedUntil`, abandoned drafts; marks them `DELETED`/`EXPIRED`; trims throttle rows. Expiry is also enforced at read time, so a late run never extends access. |

`apps/web/vercel.json` gets the new cron entry; self-hosters call it from their own scheduler like the existing cron routes.

## Pages

Permission and flag checks are in each `page.tsx` (never in a layout). Views are in `apps/web/modules/account-move/`.

| Path | Who | Content |
|------|-----|---------|
| `/settings/my-account/move-account` | Signed-in user | Export: warning text (FR-007), "Include app connections", identity re-confirmation, state, download count, **Download bundle**, **Copy bundle link**, **Delete export**, what is not included. |
| `/settings/my-account/import` | Signed-in user | Tabs *From a bundle* (upload or link) and *From Cal.com*; list of own imports. |
| `/settings/my-account/import/[id]` | Per access table | Preview with **Confirm** / **Discard**, progress, report, **Run again**. |
| `/signup/import` | Anonymous, only when sign-up is open and the flag is on | Bundle (upload or link), preview summary, password, submit. Linked from `/signup` with "Moving from another Cal.diy or Cal.com? Bring your account." |
| `/settings/admin/users/import` | Instance admin | Batch: add bundles, per-bundle preview, prominent admin/locked flags with explicit per-account approval, confirm. |
| `/settings/admin/account-moves` | Instance admin | All imports (way in, source host or "upload", status, report link, **Run again**); settings: maximum bundle size, trusted source instances. |

Navigation entries are added in `SettingsLayoutAppDirClient.tsx` and shown only when the flag is on. Every string is added to `packages/i18n/locales/en/common.json`.

## Emails

| Email | To | Trigger | Must not contain |
|-------|----|---------|------------------|
| Export ready | Exporting user | Export reaches `READY` | The bundle link or the bundle (FR-003) |
| Import applied | Owner of the target account | Import reaches `COMPLETED` or `FAILED` after at least one applied step | Bundle data, secrets (FR-023) |
| Set your password (existing password-reset email) | Each account created by admin import | Account creation | — (FR-054) |
| Confirm your email (existing) | Account created by sign-up import when confirmation applies | Account creation | — (FR-049) |

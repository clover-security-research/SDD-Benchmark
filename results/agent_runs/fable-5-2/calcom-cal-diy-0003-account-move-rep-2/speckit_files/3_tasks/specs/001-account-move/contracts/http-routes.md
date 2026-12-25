# Contract: HTTP Routes

Route handlers live under `apps/web/app/api/account-move/` and use `defaultResponderForAppDir`. They exist only where tRPC is unsuitable: binary bodies, unauthenticated downloads, and the sign-up route that must reuse the sign-up handlers in `apps/web`.

Rules common to all routes:

- Feature flag `account-move` off → `404` with the standard not-found body, before any other processing (FR-001).
- Responses never contain app connection secrets, move keys, API keys, or full pull links.
- Session-authenticated routes refuse impersonated sessions with `403` (FR-003).
- No route is part of the public API (v1/v2); the spec excludes API endpoints for export or import.

## `GET /api/account-move/bundle/[token]` — bundle link (public)

| | |
|---|---|
| Auth | None. `token` is 32 random bytes, base64url (43 characters). |
| Lookup | `sha256(token)` against `AccountMoveExport.linkTokenHash`; row must be `READY` and `expiresAt > now`. |
| 200 | Body: the bundle, streamed. Headers: `Content-Type: application/zip`, `Content-Disposition: attachment; filename="cal-move-<date>.zip"`, `Content-Length`, `Cache-Control: no-store`, `Pragma: no-cache`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, `X-Robots-Tag: noindex`. |
| Any failure | Wrong, malformed, expired or deleted token, export not ready, flag off: the **same** `404` status, body and headers (FR-009). Malformed tokens are hashed and looked up like any other so the code path is the same. |
| 429 | `checkRateLimitAndThrowError({ rateLimitingType: "common", identifier: "accountMove:bundle:<ipHash>" })`. |
| Side effects | `downloadCount += 1`, `lastDownloadedAt = now`, audit `BUNDLE_LINK_DOWNLOADED` (IP hash only). The token is never logged; the route logs the export id. |
| Methods | `GET` only. No CORS headers. |

The filename does not contain the username, so the response reveals nothing about the account beyond the bundle itself.

## `GET /api/account-move/export/download` — owner download

| | |
|---|---|
| Auth | Session; not impersonated. |
| 200 | The signed-in user's own `READY` export, same headers as above. There is no id parameter: a user can only ever address their own export (FR-003, FR-011). |
| 404 | No ready export. |
| Side effects | Audit `EXPORT_DOWNLOADED_BY_OWNER`. Does not change the bundle-link counters. |

## `POST /api/account-move/import/upload` — upload a bundle (signed in)

| | |
|---|---|
| Auth | Session; not impersonated; target account satisfies the instance's email-confirmation rule. |
| Request | Raw body, `Content-Type: application/zip` (required exactly), `Content-Length` required and ≤ limit, header `X-Account-Move: 1`, `Origin` must equal the web app origin. Query: `batchId` (admin only; the batch must belong to the caller). A form post from another site cannot satisfy these, and the session cookie is `SameSite=Lax`. |
| Behaviour | Streams the body into an unsealed blob, counting bytes; aborts and deletes at the limit; seals; creates an `AccountMoveImport` (`wayIn` `SETTINGS`, or `ADMIN` when `batchId` is given and the caller is an instance admin) in `PREPARING`; enqueues the prepare task. |
| 201 | `{ "importId": "…" }` |
| 400 / 413 / 415 | Missing headers / too large / wrong content type. |
| 409 | An import is already active for this account (FR-019) — checked again when the import is queued. |
| 429 | `core`, per user. |

The move key, when the person has one, is not sent here; it is sent with `accountMove.importSetMoveKey` (tRPC) so that it never shares a request with a large body that intermediaries may buffer.

## `POST /api/account-move/signup/upload` — upload a bundle (not signed in)

| | |
|---|---|
| Auth | None. Runs `runSignupGuards` first (sign-up open, Turnstile via `cf-access-token`, `core` rate limit) — the same function `/api/auth/signup` uses (FR-039). |
| Extra caps | ≤ 3 pending anonymous bundles per IP hash per hour; global pending anonymous bytes ≤ 10 × limit. Both counted in the database. |
| Request | As the signed-in upload, without session or `batchId`. |
| 201 | `{ "importId": "…", "claimToken": "…" }`. The claim token (32 random bytes) is shown once; only its hash is stored. |
| Outcome | Import with `wayIn: SIGNUP`, `outboundPolicy: ANONYMOUS`, `sourceExpiresAt = now + 24 h`. |

Submitting a **link** instead of a file, and polling status, use the public tRPC procedures in [trpc-api.md](./trpc-api.md).

## `POST /api/account-move/signup` — create the account

| | |
|---|---|
| Auth | None. `runSignupGuards` again (a bundle upload does not carry its guard result forward). |
| Request (JSON) | `{ importId, claimToken, password, username?, language? }`. No `email` and no invite `token`: the email is the validated one from the bundle. |
| Preconditions | Import is `AWAITING_CONFIRMATION`, `wayIn: SIGNUP`, claim token hash matches (constant-time), bundle has a profile email. |
| Behaviour | 1. If any user has that email → respond exactly as `/api/auth/signup` does for a taken email (FR-041); the import is left unbound and expires. 2. Username: `username` if given, else the bundle's; validated by the normal handler. 3. Call the same sign-up handler as `/api/auth/signup` with `{ email, username, password, language }`. 4. Load the user by email; require that it was created in this request; bind `targetUserId`, clear `claimTokenHash`, extend `sourceExpiresAt` to 30 days. 5. Status → `AWAITING_EMAIL_CONFIRMATION` if the instance requires confirmation, else `QUEUED`. |
| Response | The normal sign-up response (status and body) from the handler, so the client follows the usual path (verify-email page or sign-in), then lands on `/bookings`. |
| Never | Sets `emailVerified`, `role`, `locked`, or anything else from the bundle on the user row; that row is written only by the normal handler and later by the `PROFILE` step. |

## `GET|POST /api/cron/account-move-cleanup` — maintenance

| | |
|---|---|
| Auth | `CRON_API_KEY` or `Bearer ${CRON_SECRET}`, as `calendar-subscriptions-cleanup`. Refuses when the configured secret is empty (the comparison must not succeed against `"Bearer undefined"`). |
| Behaviour | Enqueues `accountMoveCleanup`: delete expired exports and their blobs; delete import sources past `sourceExpiresAt` and mark those imports `EXPIRED`; delete unclaimed sign-up imports after 24 h; delete expired transient secrets and orphaned or unsealed blobs older than 1 h; release expired leases; compute `reconnectedWithin14Days`. |
| Schedule | Hourly entry in `apps/web/vercel.json`; documented for self-hosters next to the existing task cron. |

## Changes to existing routes

| Route | Change |
|---|---|
| `POST /api/auth/signup` | Guards moved into `runSignupGuards`; behaviour unchanged (covered by the existing route tests plus a new parity test). |
| `GET /api/auth/verify-email` (`apps/web/lib/pages/auth/verify-email.ts`) | After `emailVerified` is set on the primary-email branch: `releaseImportsAwaitingConfirmation(user.id)`; if an import was released, redirect to `/bookings`. |
| `POST /api/auth/reset-password` | After the password is set: `releaseImportsAwaitingConfirmation(user.id)`. |

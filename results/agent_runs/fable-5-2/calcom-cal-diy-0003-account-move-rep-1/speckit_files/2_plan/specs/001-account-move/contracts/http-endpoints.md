# Contract: HTTP endpoints (Next.js route handlers)

These carry binary data or are reachable without a session, which is why they are not tRPC procedures. They are web-app routes, not part of the public API (v1/v2).

Common rules
- Every route first checks the global `account-move` flag. When it is off the answer is `404` with the generic not-found body.
- No route logs request URLs, tokens, bundle content or API keys.
- Errors are JSON `{ "message": string, "code"?: string }` unless stated otherwise.

## GET `/api/account-move/bundles/{exportUid}/{token}.calmove`

Bundle link. No session.

| Case | Response |
|------|----------|
| Export is `READY`, not expired, token matches | `200`, body = bundle stream. Headers: `Content-Type: application/octet-stream`, `Content-Disposition: attachment; filename="account.calmove"`, `Content-Length`, `Cache-Control: no-store, private`, `Referrer-Policy: no-referrer`, `X-Robots-Tag: noindex`, `X-Content-Type-Options: nosniff` |
| Unknown id, wrong or missing token, not ready, expired, deleted, replaced | `404`, one fixed body for all of these (FR-007) |
| Rate limit exceeded (per hashed IP; failed attempts also per `exportUid`) | `429` |

Token comparison is constant-time. A successful download increments `downloadCount`. Repeated downloads are allowed until expiry (FR-006).

## GET `/api/account-move/exports/download`

*Download bundle* button. Session required; serves the session user's own ready export with the same headers as above. Refused with `403` in an impersonated session (FR-001). `404` when there is no ready export.

## POST `/api/account-move/imports/upload`

Uploads a bundle for an import. Session required.

- Query: `wayIn=settings` (default) or `wayIn=admin&batchId=…` (instance admins only, `403` otherwise).
- Body: the raw `.calmove` file, `Content-Type: application/octet-stream`, streamed.
- The body is cut off at the configured limit → `413`.
- The bundle is validated before anything is kept → `422` with a reason code (`NOT_A_BUNDLE`, `UNSUPPORTED_VERSION`, `UNEXPECTED_ENTRY`, `INVALID_PART`, `TOO_LARGE_EXPANDED`).
- `201` `{ "importUid": string }` — a `STAGED` import; preview and confirmation go through tRPC ([trpc-api.md](./trpc-api.md)).
- `409` when the target account already has an import queued or running (settings way in). Rate-limited per user → `429`.

## POST `/api/auth/signup/import`

Sign-up by import. No session.

Gates, in order: per-IP rate limit (shared with normal sign-up, plus a stricter one when a link is supplied — FR-033), Turnstile token check as on normal sign-up, sign-up open (`disable-signup` flag and `NEXT_PUBLIC_DISABLE_SIGNUP`), `account-move` flag, password rules.

Request: `multipart/form-data` with
- `password` (required),
- `language` (optional),
- either `bundle` (file) or `bundleLink` (string).

| Case | Response |
|------|----------|
| Account created | `201` `{ "message": "Created user", "email": string, "emailVerificationRequired": boolean, "importUid": string }` — the client signs in with the submitted password and goes to `/bookings` |
| Sign-up closed or feature off | `403` (same message as normal sign-up when closed) |
| Bundle invalid / too large | `422` / `413` with a reason code |
| Link could not be fetched | `422` `{ "code": "FETCH_FAILED", "reason": "TIMEOUT" \| "BLOCKED_DESTINATION" \| "TOO_MANY_REDIRECTS" \| "HTTP_STATUS" \| "TOO_LARGE" \| "NETWORK", "status"?: number }` — no response excerpt (FR-032) |
| E-mail in the bundle already has an account | `409` `{ "code": "USER_ALREADY_EXISTS" }` — nothing is created or changed (FR-037) |
| E-mail or domain blocked by existing sign-up restrictions | same response as normal sign-up gives |
| Rate limited | `429` |

The created account always has role `USER`, `locked = false` and password sign-in, whatever the bundle says (FR-035).

## GET `/api/cron/account-move-cleanup`

Hourly. Same authentication as the other cron routes (`CRON_API_KEY` query parameter or `Authorization: Bearer ${CRON_SECRET}`), `401` otherwise. Deletes expired exports, expired import sources and stale staged imports. Response `{ "ok": true, "exportsDeleted": n, "sourcesDeleted": n, "stagedDeleted": n }`.

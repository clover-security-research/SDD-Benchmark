# Contract: HTTP Routes

Route handlers in `apps/web/app/api/`. They receive files, links and keys, which therefore never pass through tRPC. None of these are public API endpoints.

**All routes**

- Check the `account-move` flag first. When it is off, answer `404`.
- `Cache-Control: private, no-store`.
- State-changing routes require `Origin` = `WEBAPP_URL` and the content type shown (`403` otherwise).
- Errors are `{ "code": "…", "httpStatus"?: number }`. Codes are listed in research R12, plus those below.
- "Not yours" and "does not exist" both give `404`.

## Bundle delivery

### `GET /api/account-move/bundles/{token}`

No sign-in. Streams the bundle as `application/zip` with the headers in research R6.

| Status | When |
|---|---|
| 200 | Ready and not expired |
| 404 | Everything else, always the same answer |
| 429 | More than 30 requests per minute from one address, checked before the lookup |

`HEAD` gives the same headers and is not counted.

### `GET /api/account-move/export/download`

Signed-in owner only. Same response. `403` while impersonating.

## Sending a bundle

Base path **M** is `/api/account-move/imports` (session needed) and **S** is `/api/auth/signup/import` (visitors). They behave the same, apart from the notes.

| Request | Body | Answer |
|---|---|---|
| `POST {base}` | JSON `{ "source": "upload", "byteSize": n }` or `{ "source": "link", "url": "…" }` | `201 { "importId", "partSize": 4194304 }` |
| `PUT {base}/{id}/parts/{n}` | `application/octet-stream`, at most 4 MiB | `204`. Sending a part again replaces it |
| `POST {base}/{id}/complete` | none | `202`, status `VALIDATING` |
| `GET {base}/{id}` (**S** only) | | Status, preview and result. Signed-in users use tRPC |

- `POST {base}` for a link answers at once. The download runs in the background and the page polls.
- `byteSize` is only an early check. Received bytes are counted and `413 TOO_LARGE` ends the upload.
- **M** accepts `"admin": true` and `"batchId"` from instance admins only. The role is read from the session, not from the body. A batch has at most 100 bundles.
- **S** needs sign-up to be open, a valid `cf-access-token` and the sign-up rate limit, all on `POST {base}`. The answer sets the claim cookie, which the other calls need. Quotas give `429`.

### `POST /api/account-move/imports/calcom`

Session needed. Body: `{ "apiKey": "…", "baseUrl"?: "https://api.cal.com" }`. Answers `202 { "importId" }`, status `READING`. The key is not stored, returned or logged (research R16). Codes: `KEY_INVALID`, `KEY_NEEDED_AGAIN`, and those of R12.

## Completing sign-up

### `POST /api/auth/signup/import/{id}/confirm`

Needs the claim cookie, `cf-access-token` and an open sign-up.

```json
{ "username": "ana", "password": "…", "language": "pt", "previewDigest": "…" }
```

| Status | When |
|---|---|
| 201 | `{ "emailConfirmed": boolean }`. The account exists and the import is queued |
| 403 | Sign-up is disabled |
| 409 `ACCOUNT_EXISTS` | The email is in use. Nothing was changed |
| 409 `USERNAME_UNAVAILABLE` | With a suggestion |
| 409 `PREVIEW_OUTDATED` | Fetch the preview again |
| 422 | Password or username does not meet the rules |

An `email` in the body is ignored. After `201` the browser signs in with the password and goes to `/bookings`, through `/auth/verify-email` where the instance needs it.

`proxy.ts` matches only the exact path `/api/auth/signup`. Extend its matcher to `/api/auth/signup/:path*` so the edge switch also covers these routes.

## Cron

### `GET /api/cron/account-move`

Same credentials as the other cron routes, but refuses everything if none are configured (research R14). Runs waiting and abandoned work, then clean-up. Clean-up runs even when the flag is off. Added to `apps/web/vercel.json` with `* * * * *`.

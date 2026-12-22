# Contract: HTTP Route Handlers (`apps/web/app/api/account-move/…`)

Only operations that need raw binary streaming, or access without a session, are Route Handlers. Everything else is tRPC (see [trpc-account-move.md](./trpc-account-move.md)). All handlers use `export const runtime = "nodejs"` and `export const dynamic = "force-dynamic"`, and begin with the `account-move` global flag check. These routes are **not** part of the public API (API v1/v2 are unchanged; public endpoints are out of scope per spec).

---

## `GET /api/account-move/bundle/{exportUid}/{token}` — bundle link (old instance)

| | |
|---|---|
| Auth | None. The token is the credential (FR-014) |
| Success | `200`, `Content-Type: application/zip`, `Content-Disposition: attachment; filename="<username>-<yyyy-mm-dd>.calmove"`, `Cache-Control: no-store`, `Referrer-Policy: no-referrer`, `X-Robots-Tag: noindex`. Body streamed chunk by chunk from `AccountMoveBlob` |
| Any failure | `404`, body `{"message":"not_available"}`, identical for every cause: unknown uid, wrong or malformed token, not READY, expired, deleted, replaced, or flag off. A uniform minimum response time (≈ 200 ms floor) masks database and hash timing (FR-015) |
| Rate limit | `checkRateLimitAndThrowError({ identifier: "account-move-bundle:" + ip })` applied to **failed** lookups. When the limit is exceeded the route returns `429` (the same body for every cause) |
| Side effects | Inserts an `AccountExportDownload{ exportId, ipAddress }` row and emits the analytics event `account_move_export_downloaded` |
| Logging | The path is logged with the token replaced by `••••`. Next.js request logging must not include the raw path, so the handler uses its own sub-logger and the route is excluded from `logger` middleware URL capture |

## `GET /api/account-move/exports/current/download` — signed-in download (old instance)

| | |
|---|---|
| Auth | Session required. Serves only `AccountExport where userId = session.user.id` |
| Success / failure | Same streaming headers as above. `404` if there is no READY export |

## `POST /api/account-move/uploads?purpose=settings|signup|admin` — upload a bundle (new instance)

| | |
|---|---|
| Auth | `settings`: session. `admin`: session and `role = ADMIN`. `signup`: anonymous, allowed only when public sign-up is open (`disable-signup` flag off and `NEXT_PUBLIC_DISABLE_SIGNUP` not set), plus the signup rate limit keyed on IP (FR-035) |
| Request | `Content-Type: application/zip` or `application/octet-stream` (raw body), or `multipart/form-data` with one `file` part. `Content-Length` greater than the cap is rejected before the body is read |
| Processing | Streams into an encrypted `AccountMoveBlob(purpose = IMPORT_SOURCE)` and aborts at the cap (`413 {"message":"bundle_too_large"}`). Then runs full validation (bundle-format contract). Any validation error returns `422 {"message": "<code>", "details": [...]}`. In that case the blob is deleted and nothing else is written (FR-021) |
| Success | `201 { "uploadId": "<blobId>" }`. For `purpose=signup`, the response is instead `201 { "importId", "preview" }` and the server sets cookie `cal_account_move_staging=<token>; HttpOnly; Secure; SameSite=Lax; Max-Age=3600; Path=/` |
| Errors | `401`/`403` for auth, `404` when the flag is off (and for `signup` when sign-up is closed), `413`, `422`, `429` |

Error codes for `422`: `not_a_zip`, `unsupported_format_version`, `missing_manifest`, `unexpected_entry`, `entry_name_invalid`, `too_many_entries`, `nested_archive`, `encrypted_entry`, `decompressed_too_large`, `invalid_json:<section>`.

The upload id is then passed to tRPC `stage` procedures. An upload not referenced by an import within 24 h (1 h for signup) is deleted by cleanup.

## `POST /api/auth/signup` — existing route, **additive** change

The body gains an optional field `accountMoveStagingToken?: string`. Alternatively, the cookie `cal_account_move_staging` is read. When the field or cookie is present and the flag is on:

- The staged import is loaded by its token hash. If it is missing or expired, the response is `400 {"message":"account_move_staging_expired"}`.
- `email` and `username` in the body are **ignored**; they come from the staged bundle profile. `password` (and the CAPTCHA/watchlist inputs the handler already uses) come from the body.
- If the bundle email already exists, the response is the same as the existing "user already exists" response, with the extra hint code `use_import_into_my_account` (FR-038). No other account details are revealed.
- On success the response is the existing success shape plus `{ "accountMoveImportId": "<id>", "username": "<assigned>" }`. The client then signs in and navigates to `/bookings/upcoming?accountMoveImport=<id>` (FR-039).
- Without the field or cookie, signup behaviour is unchanged (backwards compatible).

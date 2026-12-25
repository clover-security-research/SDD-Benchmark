# Contract: HTTP Routes

Route handlers in `apps/web/app/api`, Node runtime, wrapped with `defaultResponderForAppDir`. They parse the request, call a service obtained from a DI container, and translate the result. No rules live in the handlers.

## POST `/api/booking-attachments/uploads`

Receives one file and returns a single-use token. The file is not readable by anyone until the token is bound.

**Scope** (exactly one, as query parameters):

| Parameters | Who | Result scope |
|------------|-----|--------------|
| `eventTypeId=<int>` | Anyone (anonymous allowed) | Attachable to one booking submission of that event type |
| `uid=<bookingUid>` or `seat=<seatReferenceUid>` | Holder of that booking link (see access-policy.md) | Attachable only to that booking / seat by add or replace |
| `purpose=resource&eventTypeId=<int>` | Signed-in user allowed to edit the event type | Attachable only as a resource of that event type |

**Request**

| Part | Value |
|------|-------|
| Body | Raw file bytes (`Content-Type: application/octet-stream`). The declared content type is ignored |
| `X-File-Name` | Percent-encoded UTF-8 file name. Required |
| `Content-Length` | Optional; if present and above the limit the request is refused before reading |

**Processing order**: feature flag → scope validity (event type has an Attachments question / booking window open / edit permission) → extension accepted → quotas → stream to storage counting bytes → create upload.

**Response `201`**

```json
{ "token": "<43-char base64url>", "name": "resume.pdf", "sizeBytes": 183422, "kind": "PDF" }
```

`name` is the cleaned name. The token is shown once and is not recoverable.

**Errors** (JSON `{ "message": "<i18n key>" }`)

| Status | Key | When |
|--------|-----|------|
| 400 | `attachments_file_name_required` | Missing or undecodable name |
| 403 | `attachments_not_available` | Flag off, event type has no Attachments question, booking window closed, no edit permission, invalid scope. One message for all |
| 413 | `attachments_file_too_large` | Declared or received bytes exceed the limit. Response includes `limitMb` |
| 415 | `attachments_file_type_not_accepted` | Extension not in the accepted list. Response includes `accepted` |
| 429 | `attachments_too_many_uploads` | Visitor, event type or instance pending cap reached, or rate limit |

A request aborted or refused mid-stream leaves no upload row; the partial blob is removed immediately or by the retention job.

## GET `/api/booking-attachments/{number}`

`{number}` is `F-<n>` (case-insensitive) or `<n>`.

| Query | Meaning |
|-------|---------|
| `uid=<bookingUid>` | Booking link credential (non-seated bookings) |
| `seat=<seatReferenceUid>` | Seat link credential |
| `download=1` | Force download |

With neither `uid` nor `seat`, a session is required; without one the response is a redirect to sign-in (issued before any lookup).

**Response `200`** — body is the stored bytes, unmodified.

| Header | Value |
|--------|-------|
| `Content-Type` | From the recognised kind (table below). Never from the upload or a remote server |
| `Content-Disposition` | `inline` only if the kind is inline-capable, the leading bytes match the kind, and `download` is not set; otherwise `attachment`. Always with `filename*=UTF-8''<cleaned name>` |
| `Content-Length` | Blob size |
| `X-Content-Type-Options` | `nosniff` |
| `Content-Security-Policy` | `default-src 'none'; frame-ancestors 'none'; sandbox` — `sandbox` omitted for PDF |
| `Cross-Origin-Resource-Policy` | `same-origin` |
| `Cache-Control` | `private, no-store` |
| `Referrer-Policy` | `no-referrer` |

| Kind | Content-Type | Inline-capable |
|------|--------------|----------------|
| PDF | `application/pdf` | yes |
| PNG / JPEG / GIF / WEBP / HEIC | `image/png` / `image/jpeg` / `image/gif` / `image/webp` / `image/heic` | yes |
| SVG | `application/octet-stream` | no |
| TXT / CSV | `text/plain; charset=utf-8` / `text/csv; charset=utf-8` | no |
| DOC, DOCX, XLS, XLSX, PPT, PPTX, ZIP | their registered types | no |

**Response `404`** — fixed body `{ "message": "not_found" }` for every refusal: unknown number, file on another booking, wrong seat, shared link on a seated booking, unreleased resource, entry without content (`FETCHING`/`FAILED`), impersonated session, signed-in non-host, flag off for link holders, deleted file.

No `Range` support in this release. `HEAD` behaves as `GET` without a body.

Side effect: a successful open of a resource by a link holder increments its open counter.

## GET `/api/cron/booking-attachments-cleanup`

Authorised like the other cron routes: `Authorization: Bearer <CRON_SECRET>` or `?apiKey=<CRON_API_KEY>`; otherwise `403`. Runs regardless of the feature flag (FR-046).

**Response `200`**

```json
{ "ok": true, "expiredUploads": 3, "deletedAttachments": 12, "clampedAttachments": 0, "deletedBlobs": 9 }
```

Scheduled hourly (`apps/web/vercel.json` and `.github/workflows/cron-booking-attachments-cleanup.yml`). Idempotent; safe to run concurrently (deletes are by id in batches).

## Changes to existing routes

| Route | Change |
|-------|--------|
| `POST /api/book/event`, `POST /api/book/recurring-event` | Accept the optional `attachments` object (booking-and-webhook-payloads.md) |
| `GET /api/tasks/cron` | Processes the two new task types; no interface change |

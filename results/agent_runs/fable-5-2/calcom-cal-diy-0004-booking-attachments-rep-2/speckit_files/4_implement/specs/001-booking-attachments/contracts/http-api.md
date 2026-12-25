# Contract: HTTP routes for file bytes

Route handlers under `apps/web/app/api/attachments/`, wrapped in `defaultResponderForAppDir`. These are the only routes that carry file bytes. Everything else is tRPC ([trpc-api.md](./trpc-api.md)).

## Conventions

- **Upload body**: raw bytes, `Content-Type: application/octet-stream`. The file name is the `filename` query parameter (percent-encoded UTF-8). `X-Cal-Reported-Type` may carry the browser-reported media type; it is stored as a description only.
- **Viewer**: a signed-in host session, or the booking link given as `b=<bookingUid>` and, on seated bookings, `s=<seatReferenceUid>`. See research.md D6.
- **The one refusal**: every access failure on an existing-or-not file or booking returns

  ```http
  HTTP/1.1 404 Not Found
  Content-Type: application/json

  {"message":"Not found"}
  ```

  This is used when the number does not exist, is on another booking, belongs to another seat, is a pending upload, is an unreleased resource, when the booking or seat link is wrong, when the signed-in user is not a host, and when the session is an impersonation. No other status or body is used for these cases.
- **Validation errors** (the request itself is malformed, independent of any file's existence): `400` with `{"message", "code"}` where `code` is one of `TYPE_NOT_ACCEPTED`, `TOO_LARGE`, `EMPTY_FILE`, `INVALID_NAME`, `LIMIT_REACHED`, `NOT_ALLOWED`, `FEATURE_DISABLED`. `429` with `{"message","code":"RATE_LIMITED"}` when a limit is hit.
- **Cookie-authenticated mutations** additionally require the `Origin` header to equal the instance origin.

## POST `/api/attachments/uploads`

Upload a file before the booking exists. Unauthenticated.

| Query | Required | Meaning |
|-------|----------|---------|
| `eventTypeId` | yes | Event type whose booking form is being filled in. |
| `filename` | yes | Original file name. |

Preconditions: feature switch on; the event type exists and currently has an `attachments` field; visitor and event type quotas not exceeded.

`201`:

```json
{ "ref": "<43-character base64url string>", "name": "resume.pdf", "sizeBytes": 183422, "kind": "PDF", "expiresAt": "2027-02-10T09:00:00.000Z" }
```

`ref` is shown once and cannot be used to read the file back. Errors: `400` codes above; `429`. An unknown event type and an event type without the question both return `400 NOT_ALLOWED`.

## DELETE `/api/attachments/uploads`

Discard a pending upload the visitor removed from the form. Body `{ "ref": "…" }`. Always `204`, whether or not the reference existed.

## GET `/api/attachments/files/{number}`

Open or download a file. `{number}` is the integer part of `F-<n>`.

| Query | Meaning |
|-------|---------|
| `b` | Booking uid. Required for link viewers. For hosts it is optional and, when present, must be the file's booking. |
| `s` | Seat reference uid (seated bookings). |
| `download` | `1` forces saving. |
| `host` | `1` (used in host emails): when there is no session, respond `302` to the sign-in page with a callback to this URL, before any lookup. |

`200` response headers:

| Header | Value |
|--------|-------|
| `Content-Type` | Canonical type of the file kind when shown inline; otherwise `application/octet-stream`. Never the uploader- or remote-reported type. |
| `Content-Disposition` | `inline` only for PDF, PNG, JPEG, GIF, WebP whose leading bytes match and `download` is not set; otherwise `attachment`. Always with `filename="<ascii fallback>"; filename*=UTF-8''<encoded name>`. |
| `Content-Length` | Stored size. |
| `X-Content-Type-Options` | `nosniff` |
| `Content-Security-Policy` | `default-src 'none'; frame-ancestors 'none'` for inline PDF; the same plus `sandbox` for everything else. |
| `Cross-Origin-Resource-Policy` | `same-origin` |
| `Cache-Control` | `private, no-store` |
| `Referrer-Policy` | `no-referrer` |

The body is exactly the stored bytes. Files in `IMPORTING` or `FAILED` state return the one refusal. Range requests are not supported. Works for hosts when the feature switch is off; link viewers get the one refusal while it is off.

## POST `/api/attachments/bookings/{bookingUid}/files`

Add a file from the Files card. Link viewer (`s` query on seated bookings). Query: `filename`.

Preconditions: switch on; booking not started, not cancelled or rejected; seat not cancelled; event type still has the question; attendee-added count for the booking (or seat) below `maxFiles`.

`201` → `BookingAttachmentDto` (data-model.md). Wrong link → the one refusal. Otherwise `400`/`429` as above. Uploader name and email are taken from the booking or seat.

## PUT `/api/attachments/bookings/{bookingUid}/files/{number}`

Replace an attendee-added file, keeping its number. Same viewer, query and preconditions as Add, except the count check. Resources, other seats' files and files on other bookings → the one refusal. `200` → `BookingAttachmentDto`.

## POST `/api/attachments/event-types/{eventTypeId}/resources`

Upload a resource. Signed-in user permitted to edit the event type. Query: `filename`. Works only while the switch is on.

`201` → `EventTypeResourceDto`. `403`-equivalent cases (not permitted, event type unknown) → the one refusal. Sixth resource → `400 LIMIT_REACHED`.

## GET `/api/attachments/event-types/{eventTypeId}/resources/{resourceId}`

Preview a resource from the Resources tab. Same viewer rule as upload; same response headers as file open. Anyone else → the one refusal. There is no public route to a resource master copy.

## GET `/api/cron/attachments-retention`

Daily retention run. Authenticated with `CRON_API_KEY` (header or `apiKey` query) or `Authorization: Bearer $CRON_SECRET`, as existing cleanup crons. `200` → `{ "expiredUploads": n, "expiredFiles": n, "orphanedContent": n }`. Runs regardless of the feature switch.

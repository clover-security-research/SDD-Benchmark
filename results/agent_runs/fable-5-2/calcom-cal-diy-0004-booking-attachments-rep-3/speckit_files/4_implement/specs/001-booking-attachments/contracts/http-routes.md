# Contract: HTTP routes

Route handlers under `apps/web/app/api/booking-attachments/`. They exist as HTTP routes (not tRPC) because they carry binary bodies. All of them:

- return the **uniform refusal** when the `booking-attachments` feature is off or access is not established: status `404`, body `{ "message": "not_available" }` (or the "This file isn't available" page for browser navigations). The same response is used for an unknown number, a number on another booking or seat, an unreleased resource, a removed file and an expired file;
- delegate every access decision to `BookingAttachmentAccessService` (research R6);
- never return internal ids, blob keys, `sourceUrl`, or another booking's identifiers.

## Credentials

Exactly one is evaluated per request, in this order of precedence:

| Name | Carried as | Notes |
|---|---|---|
| Webhook token | `?token=` | HMAC-signed, expiring; content route only |
| Seat link | `?seat=<seatReferenceUid>` | |
| Booking link | `?booking=<uid>` | grants nothing on a seated booking |
| Session | cookie | ignored for content when the session is an impersonation |

## POST `/api/booking-attachments/uploads`

Upload a file before booking. No account required.

- **Query**: `eventTypeId` (int), `field` (question name), `name` (file name)
- **Headers**: `Content-Type` (recorded as declared type only)
- **Body**: raw file bytes
- **201**: `{ "reference": string, "name": string, "size": number }` — `name` is the sanitised name
- **Errors** (safe to distinguish; they describe the caller's own request):
  - `400 invalid_request` — missing/invalid parameters, or the event type has no such Attachments question
  - `413 too_large` — body exceeded the instance limit (enforced while reading)
  - `415 type_not_accepted` — extension not in the accepted list
  - `422 empty_file`
  - `429 upload_limit` — per-source or instance-wide quota for unclaimed uploads reached
  - `404 not_available` — feature off

## GET `/api/booking-attachments/files/{number}`

Open or download a file. `{number}` is the digits of `F-<n>`.

- **Query**: one credential; `download=1` forces a download
- **200**: the exact stored bytes, with headers set from the stored extension only (research R8): `Content-Type`, `Content-Disposition`, `Content-Length`, `X-Content-Type-Options: nosniff`, `Content-Security-Policy`, `Cross-Origin-Resource-Policy: same-origin`, `Cache-Control: private, no-store`, `Referrer-Policy: no-referrer`
- **302 → login**: only when there is no credential of any kind and no session (carries a callback URL; reveals nothing about the number)
- **404 not_available**: everything else, including a file that is still `FETCHING` or `FETCH_FAILED`

Side effect: increments `openCount` for resource copies.

## PUT `/api/booking-attachments/files/{number}`

Replace an attendee-added file; the number is kept.

- **Query**: `seat` or `booking` credential; `name`
- **Body**: raw file bytes
- **Preconditions** (any failure → `404 not_available`, except the body errors listed for upload): the credential covers the file; the file is attendee-added (not `RESOURCE`); the booking is not cancelled or rejected and has not started; the seat is not cancelled
- **200**: `BookingAttachmentDto`
- Side effects: previous blob released; audit "File replaced"; `BOOKING_ATTACHMENTS_CHANGED`

## POST `/api/booking-attachments/bookings/files`

Add a file to an existing booking through a booking or seat link.

- **Query**: `seat` or `booking` credential; `field`; `name`
- **Body**: raw file bytes
- **201**: `BookingAttachmentDto`
- **409 file_limit**: the question's maximum would be exceeded (counted per seat on seated bookings; failed and in-progress link entries count)
- Other errors as for upload; access failures → `404 not_available`
- Side effects: audit "File added" (actor: the booking's primary attendee, or the seat's attendee); `BOOKING_ATTACHMENTS_CHANGED`

## POST `/api/booking-attachments/resources`

Upload a resource to an event type.

- **Auth**: session; the user must be the event type's owner; being an instance administrator or a team administrator is not sufficient
- **Query**: `eventTypeId`, `name`
- **Body**: raw file bytes
- **201**: `EventTypeResourceDto`
- **409 resource_limit**: the event type already has 5
- **404 not_available**: not the owner, unknown event type, or feature off
- Same body errors as upload

## GET `/api/cron/booking-attachments-cleanup`

Daily retention job (research R12). Guarded like the existing cron routes (`CRON_API_KEY` query/header or `Bearer CRON_SECRET`); `403` otherwise. Returns counts only: `{ ok, attachmentsDeleted, pendingDeleted, blobsDeleted }`. Registered in `apps/web/vercel.json`; self-hosters schedule it like the other cron routes.

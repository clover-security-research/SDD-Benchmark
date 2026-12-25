# Contract: HTTP routes (`apps/web/app/api/booking-attachments`)

All routes are Next.js route handlers using `defaultResponderForAppDir`. All return JSON errors with a fixed shape
`{ "error": "<code>" }`. Not-found and not-allowed are **identical** (`404 {"error":"not_found"}`) on every
file-addressed route (FR-011, FR-018). When the `booking-attachments` flag is off, mutation routes return 404.

## POST `/upload`  (anonymous allowed)

- Body: `multipart/form-data`, one part `file`, plus `eventTypeId` and `fieldName` (to find the question limits).
- Checks: flag on; question exists and is `attachments`; extension accepted; size ≤ limit; size > 0; per-visitor
  rate limit; pending cap.
- 201: `{ "stagedId": "<opaque>", "fileNumber": 123, "name": "cv.pdf", "size": 48211 }`
- 400 `unsupported_type` | `empty_file` | `too_large` | `question_not_found`
- 429 `rate_limited` | `pending_limit_reached`
- 503 `storage_unavailable` (retryable; nothing persisted)

## DELETE `/staged/{stagedId}`  (anonymous, handle is the credential)

Removes an unclaimed upload (attendee removes a file before booking). 204 always for unknown/claimed ids.

## GET `/{id}/content?disposition=inline|attachment&bookingUid=…&seatUid=…`

- `{id}` is the internal id, never the file number.
- Auth: host session, or `bookingUid` (non-seated) / `seatUid` (seated). Number-only access is not possible.
- 200 streams bytes with: extension-derived `Content-Type`; `X-Content-Type-Options: nosniff`; restrictive
  `Content-Security-Policy` (see research R5); `Content-Disposition` with RFC 5987 encoded sanitised name;
  `Cache-Control: private, no-store`.
- 404 `not_found` otherwise (includes administrators who are not hosts/attendees, other seats, non-booking hosts).

## PUT `/{id}`  (replace; keeps `fileNumber`)

- Auth as above, plus attendee-mutation rules (before start, own file, not RESOURCE, booking not cancelled).
- Body: `multipart/form-data` `file`, or JSON `{ "url": "…" }` (only if question allows links) → state `IMPORTING`.
- 200 attachment summary; errors as `/upload`, plus 403-equivalent collapsed into 404.

## DELETE `/{id}`

Removes a file. Hosts: any file on their booking. Attendees: own files, before start. 204 or 404.

## POST `/link`

- Body: `{ "bookingUid": "…", "seatUid"?: "…", "fieldName": "…", "url": "…" }`
- Adds a link-sourced file to an existing booking before start (`IMPORTING`, enqueues import).
- 202 summary | 400 `links_not_allowed` | `limit_reached` | 404.

## POST `/reuse`

- Body: `{ "bookingUid": "…", "seatUid"?: "…", "fieldName": "…", "fileNumber": 123, "earlierBookingUid": "…" }`
- Every failure (unknown number, wrong owner, email mismatch, missing proof, limit) returns the same
  `400 {"error":"cannot_reuse"}` (limit may use its own `limit_reached` since it concerns only the caller's own
  booking and reveals nothing about the other file).
- 201 summary with a new `fileNumber`.

## GET `/booking/{bookingUid}?seatUid=…`

Files card data. Returns attachments (attendee view) and the event type's resources copied to the booking.
Seat callers receive only their own and resource files; no other seat names/emails (FR-014). 404 if no credential.

## Cron (secret-protected, `CRON_SECRET`/`CRON_API_KEY` like sibling cron routes)

- GET `/api/cron/booking-attachments-staged-cleanup` (hourly): deletes expired `STAGED` rows and bytes.
- GET `/api/cron/booking-attachments-cleanup` (daily): retention per FR-027.

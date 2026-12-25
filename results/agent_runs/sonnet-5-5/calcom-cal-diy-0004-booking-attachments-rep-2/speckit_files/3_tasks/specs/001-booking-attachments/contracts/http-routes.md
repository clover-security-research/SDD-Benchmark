# HTTP Routes

All routes return the same generic `404 {"message":"Not found"}` for any access refusal, nonexistent, deleted, wrong-booking or foreign-seat file.

## POST `/api/booking-attachments/upload`
Anonymous. `multipart/form-data`: `file`, `eventTypeId`, `fieldName`.
- 200 `{ stagedId, fileName, size, contentType }`
- 400 `{ code: "unsupported_type" | "too_large" | "empty" | "type_mismatch" }`
- 403 when the flag is off; 429 when rate-limited or the unclaimed cap is reached.
Nothing is stored on any non-200 result.

## GET `/api/booking-attachments/F-<n>`
Query: `booking=<uid>` (optional if signed in as a host), `seatReferenceUid` (seats), `download=1`.
- Authorisation per `BookingAttachmentAccessService`; the admin role grants nothing.
- Headers: `Content-Type` (stored, or `text/plain`/`application/octet-stream` when forced), `Content-Disposition` (inline only for the safe set, else attachment with sanitised name), `X-Content-Type-Options: nosniff`, `Content-Security-Policy: sandbox; default-src 'none'`, `Cross-Origin-Resource-Policy: same-origin`, `Cache-Control: private, no-store`.
- Body: bytes unchanged.

## GET `/api/cron/bookingAttachmentsRetention`
`Authorization: <CRON_API_KEY>`. Deletes per FR-037 and expired staged rows. Returns `{ deletedFiles, deletedStaged }`.

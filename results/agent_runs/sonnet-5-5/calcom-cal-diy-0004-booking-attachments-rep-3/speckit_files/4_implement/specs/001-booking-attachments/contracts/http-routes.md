# Contract: HTTP routes (`apps/web/app/api/booking-attachments`)

All routes: feature flag `booking-attachments` required; rate limited per client IP; errors never reveal whether a
number exists.

## POST `/api/booking-attachments/stage`
- Auth: none (anonymous booker). Body: `multipart/form-data`, single `file` part; query `eventTypeId`, `fieldName`.
- 200: `{ stagedId: string, fileName: string, sizeBytes: number, contentType: string }`
- 400 `{ code: "unsupported_type" | "too_large" | "limit_reached" }` (reason named, FR acceptance 5)
- 404 when flag off / field not configured; 429 when rate limited.

## GET `/api/booking-attachments/[number]/file`
- Query: `booking=<uid>` (required), `seat=<seatReferenceUid>` (seated attendees), `download=1` (optional).
- Auth: host session (organizer or assigned host) **or** attendee via `booking` uid (non-seated: all files; seated:
  own files + resources via seat reference). Admin role alone grants nothing.
- 200: bytes, headers per research D2 (`nosniff`, sandbox CSP, `Content-Disposition`, `no-store`).
- 404 (identical body) for: unknown number, number not on that booking, forbidden, deleted, flag off.
- 429 when rate limited.

## POST `/api/booking-attachments/reuse`
- Body: `{ number: number, fromBookingUid: string, toBookingUid?: string, attendeeEmail: string }`. Used at booking
  time (validated again server-side when the booking is created) and from the booking page.
- 200: `{ attachment: BookingAttachmentDto }` (new number). 404 generic for every failure cause. 429 rate limited.

## Cron GET/POST `/api/cron/booking-attachments-retention`
- Auth: `CRON_API_KEY` (same as other cron routes). Returns `{ stagedDeleted, expiredDeleted, cancelledDeleted }`.

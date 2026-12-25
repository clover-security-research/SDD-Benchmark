# Contract: HTTP endpoints

**Feature**: [../spec.md](../spec.md) | **Plan**: [../plan.md](../plan.md)

Routes live in `apps/web/app/api/`. Each handler is thin: it parses input, calls `BookingAttachmentService`, and maps errors. The service throws `ErrorWithCode`, and the route turns it into a response.

## POST `/api/booking-attachments/stage`

Stage one file on the booking page before the booking is confirmed.

- **Auth**: none. The booking form is public. Access is limited by the rate limit and by the random staged id that only the uploading browser holds.
- **Feature flag**: `booking-attachments` must be on. Otherwise `403`.
- **Request**: `multipart/form-data`
  - `file`: one file (required)
  - `eventTypeSlug` or `eventTypeId` (required): used to read the question's limits and accepted types
  - `uploaderEmail` (required), `uploaderName` (optional): recorded on the staged row
- **Limits**: `Content-Length` above the configured max plus overhead is refused with `413` before the body is read. The stream is also capped.
- **Rate limit**: `checkRateLimitAndThrowError` keyed by client IP. Exceeding it returns `429` (`HttpError`).
- **Response `201`**:

  ```json
  { "stagedId": "<opaque>", "name": "cv.pdf", "sizeBytes": 183201, "contentType": "application/pdf" }
  ```

- **Errors**:
  - `400`: type not accepted (message names the accepted types, FR-002 and US1.5), or no file
  - `413`: size over limit
  - `409`: the question's `maxFiles` is already reached for this staging session
  - `503`: storage unavailable (edge case: "upload is refused with a clear message")

## DELETE `/api/booking-attachments/stage/[stagedId]`

Remove a staged file before confirming (the attendee chose the wrong file).

- **Auth**: the staged id is the capability. Requires `uploaderEmail` in the body to match.
- **Response**: `204`. Unknown or claimed ids return `404` without revealing which.

## GET `/api/booking-attachments/[number]`

Open or download a file.

- **Path**: `number` is the integer part of `F-<n>`. The `F-` prefix is accepted and stripped.
- **Query**: `booking` (booking uid). Required unless the request carries a signed-in host session.
- **Auth**: either the booking uid matches the file's booking, or the session user is the booking organizer or an assigned host of the event type. A file number alone is refused.
- **Response `200`**: file bytes.
  - Inline (`Content-Disposition: inline`) only for `application/pdf`, `image/png`, `image/jpeg`, `image/gif`, `image/webp`.
  - All other types: `Content-Disposition: attachment`.
  - Always: `Content-Type` from the stored content type, `X-Content-Type-Options: nosniff`, `Content-Security-Policy: sandbox`, `Cache-Control: private, no-store`, `Content-Length`.
  - File name in `filename*=UTF-8''...` form (RFC 5987), sanitized.
- **Errors**:
  - `404` for unknown numbers, numbers that belong to another booking, and wrong or missing uid. The body is identical in each case (SC-007).
  - `403` is not used, to avoid revealing that the file exists.
  - `410` for files removed by retention, if the row still exists in a transient state.

## GET `/api/cron/bookingAttachmentsCleanup`

Daily retention run.

- **Auth**: `authorization` header equal to `CRON_API_KEY` or `Bearer ${CRON_SECRET}`, as in `calendar-subscriptions-cleanup` (`403` otherwise).
- **Response `200`**: `{ "deletedStaged": n, "deletedAttachments": n, "deletedBlobs": n }`.
- **Behavior**: idempotent. Runs the rules in data-model.md, Retention.

## Route conventions

- Use `defaultResponderForAppDir` in the same way as existing `app/api` cron routes.
- Never put a permission check in a `layout.tsx`.
- Responses never include `sourceUrl` for other attendees' files, and never include `credential` data.

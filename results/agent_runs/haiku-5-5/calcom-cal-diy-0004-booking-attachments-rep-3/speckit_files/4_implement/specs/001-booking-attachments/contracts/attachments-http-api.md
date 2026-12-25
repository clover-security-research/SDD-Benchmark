# Contract: Booking Attachments HTTP API

**Feature**: [../spec.md](../spec.md) | **Data model**: [../data-model.md](../data-model.md)

This is the external contract for the web app's attachment routes under `apps/web/app/api/booking-attachments/`. Host-side tRPC procedures are internal to the web app and are described only where the UI depends on them. All routes return `404` with the same body when the feature flag is off, so the flag's state is not revealed.

Common rules:

- Every response that carries file content sets `X-Content-Type-Options: nosniff` and `Content-Security-Policy: sandbox` (FR-011).
- Error bodies are `{ "error": { "code": string, "message": string } }`. Messages are safe to show to the visitor.
- Bodies with file metadata use the DTO `BookingAttachmentDto` (see [webhook-attachments.md](./webhook-attachments.md) for the field list).
- Rate limits follow existing public-booking limits (Assumption 7). Exceeding them returns `429`.

---

## 1. Stage an upload

`POST /api/booking-attachments/staged`

- **Auth**: none (attendees are not signed in). Requires a valid `eventTypeSlug` + `username` pair to resolve the question, so random uploads are refused.
- **Request**: `multipart/form-data` with fields `file` (one file), `eventTypeId`, and `questionName`.
- **Checks**: extension in allow-list (FR-003), size ≤ operator max (FR-004), `questionName` resolves to an Attachments question with `allowLinks` or not (only uploads here), rate limit.
- **Response `201`**:

```json
{ "id": "7b0f2c1e-...", "fileName": "resume.pdf", "contentType": "application/pdf", "sizeBytes": 10485760, "status": "READY", "expiresAt": "2027-01-02T10:00:00Z" }
```

- **Errors**: `400 UNSUPPORTED_TYPE` (message names accepted types, US1 scenario 5), `413 TOO_LARGE` (message states the limit, FR-004), `429 RATE_LIMITED`.

## 2. Remove a staged upload

`DELETE /api/booking-attachments/staged/{stagedId}`

- **Auth**: none; the staged `id` is the capability.
- **Response**: `204` whether or not the id existed (no existence leak).

## 3. Paste a share link

`POST /api/booking-attachments/links`

- **Request**: `application/json` `{ "eventTypeId": number, "questionName": string, "url": string }`
- **Checks**: question allows links (FR-002); URL parses; async SSRF check passes (research R-4); rate limit.
- **Response `202`**: `{ "id": "<stagedId>", "status": "PENDING_IMPORT" }`. The import runs in the tasker (research R-6). Clients poll step 4.
- **Errors**: `400 INVALID_URL`, `400 BLOCKED_HOST` (message: "URL is not allowed for security reasons", matching the webhook SSRF message), `429`.

## 4. Read staged status

`GET /api/booking-attachments/staged/{stagedId}`

- **Response `200`**: `{ "id", "fileName", "contentType", "sizeBytes", "status": "READY" | "PENDING_IMPORT" | "FAILED", "failureReason", "failureMessage" }`
- **Response `404`**: for unknown or expired ids.
- Used by the booking form to show "Couldn't fetch" with the remote status and message before confirmation.

## 5. Open or download a file

`GET /api/booking-attachments/files/{fileNumber}?booking={bookingUid}&download={0|1}`

- **Auth**: either a host session that owns or hosts the booking, or the `booking` query parameter matching the booking that holds the file (FR-022). `fileNumber` alone is never enough.
- **Response `200`**: body is the exact stored bytes (FR-005). Headers:
  - `Content-Type`: stored content type (FR-006)
  - `Content-Disposition`: `inline` when `download=0` (Open), `attachment` when `download=1` (Download); filename RFC 5987-encoded
  - `Content-Length`: `sizeBytes`
  - `Cache-Control: private, no-store`
- **Response `404`** with body `{ "error": { "code": "NOT_FOUND", "message": "File not found" } }` for **all** of: unknown file number, file on a different booking, wrong or missing booking uid, or no session (FR-023). The status and body are identical in every case.
- **Response `400`** for a malformed `fileNumber` is **not** used. A malformed number returns the same `404`, so format does not leak either.

## 6. Replace one of your own files

`PUT /api/booking-attachments/files/{fileNumber}/replace?booking={bookingUid}`

- **Auth**: the uploader of that file, identified by the attendee email on the booking and the uploader email on the file (FR-025, Assumption 4). Hosts use the host path (see §9).
- **Request**: `multipart/form-data`, one `file`.
- **Checks**: booking start time not passed; booking not cancelled or rejected (FR-025); same type and size rules.
- **Response `200`**: the updated `BookingAttachmentDto`, same `fileNumber` (FR-026).
- **Errors**: `403 CHANGES_CLOSED` (message: changes are closed for this booking, US3 scenario 2), `404 NOT_FOUND` (same body as §5 for any non-owner, FR-028).

## 7. Remove one of your own files

`DELETE /api/booking-attachments/files/{fileNumber}?booking={bookingUid}`

- **Auth**: uploader (as §6). Hosts use the host path.
- **Response**: `204`. Records an audit row with the actor email and time (FR-029).
- **Errors**: `403 CHANGES_CLOSED`, `404 NOT_FOUND`.

## 8. Reuse a file by number

`POST /api/booking-attachments/reuse`

- **Request**: `{ "bookingUid": string, "fileNumber": string }`, where `bookingUid` is the new booking. The caller must present the new booking's uid and the attendee email on that booking (the attendee's own confirmation link).
- **Checks**: the source file's uploader email, normalised (FR-032), equals the email on the new booking (FR-030); the source is not removed; the question's limit is not exceeded (FR-013).
- **Response `201`**: the new `BookingAttachmentDto` with `source: "REUSE"` and a new `fileNumber` (US5 scenario 1).
- **Errors**: any failure returns the **same** `404 NOT_FOUND` body (FR-033), whether the number does not exist, belongs to another email, is removed, or the question's limit is reached. The limit is shown to the attendee by the booking form's own counter before they reach this step, so this response never explains which check failed.

## 9. Host file list, remove and details

Internal tRPC procedures, called by the web app only:

- `bookingAttachments.listByBooking({ bookingUid })`: host or organizer only. Returns `BookingAttachmentDto[]`, capped at 200, with `truncated` and `total` (FR-027, FR-039).
- `bookingAttachments.removeAsHost({ bookingUid, fileNumber })`: host or organizer. Any file on the booking (FR-027). Writes an audit row (FR-029).

Hosts open and download through §5 with their session; no booking uid is needed then.

## 10. Event type resources (tRPC, owner only)

- `eventTypeResources.list({ eventTypeId })`: owner only. Returns metadata only.
- `eventTypeResources.upload({ eventTypeId, file })`: owner only. Refused with `TOO_MANY` when five already exist (US4 scenario 3, FR-034).
- `eventTypeResources.remove({ eventTypeId, resourceId })`: owner only (FR-037).

Public booking pages never list resources. Resources appear only through a booking (FR-036).

## 11. Admin storage (tRPC, instance admin only)

- `adminBookingAttachments.userStorage({ userId, page })`: returns `{ totalBytes, items: [{ fileNumber, fileName, sizeBytes, bookingDate }] }` for bookings where the user is organizer. Contains no content-access field (FR-050).
- `adminBookingAttachments.instanceTotal()`: returns `{ totalBytes }` (FR-051).
- `adminBookingAttachments.deleteFile({ fileNumber })`: admin only. Removes the file from its booking (FR-050).
- No admin route opens or downloads content (US7 scenario 3).

Non-admin callers get `FORBIDDEN` (FR-052). The Storage page checks admin role in `page.tsx`, not `layout.tsx` (CLAUDE.md).

---

## Compatibility

- All routes are new. No existing route or response shape changes.
- Webhook changes are additive (see [webhook-attachments.md](./webhook-attachments.md)).
- Feature flag off: §1–§11 return `404` with the generic body; webhook fields are omitted (FR-054).

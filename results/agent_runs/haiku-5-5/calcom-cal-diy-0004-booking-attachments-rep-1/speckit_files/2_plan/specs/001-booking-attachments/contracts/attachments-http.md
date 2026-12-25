# Contract: Booking Attachments HTTP and Application Interfaces

**Feature**: [../spec.md](../spec.md) | **Data model**: [../data-model.md](../data-model.md)

These are the interfaces the feature exposes. Routes live in `apps/web`. Tokens and IDs are opaque. Every error body is JSON `{ "error": { "code": string, "message": string } }`. Messages are translated keys from `packages/i18n/locales/en/common.json`.

Public API v2 and platform atoms are out of scope (FR-044), so no v2 endpoints are defined here.

---

## 1. Stage an upload

`POST /api/booking-attachments/staged`

Multipart form body:

| Part | Required | Description |
|------|----------|-------------|
| `file` | yes | The file. Max `BOOKING_ATTACHMENTS_MAX_FILE_BYTES`. |
| `eventTypeId` | yes | Event type the booking form belongs to |
| `questionKey` | yes | Attachments question field name |
| `bookingSeatScopeKey` | no | Seat scope for seated events |

**Responses**

| Status | When | Body |
|--------|------|------|
| `201` | Staged | `{ "token": string, "fileName": string, "sizeBytes": number, "contentType": string, "expiresAt": ISO-8601 }` |
| `400` | Not an accepted type, zero bytes, or over size | `{ "error": { "code": "ATTACHMENT_TYPE_NOT_ACCEPTED" \| "ATTACHMENT_EMPTY" \| "ATTACHMENT_TOO_LARGE", "message": string } }`. The message names the accepted types or the limit (FR-003). |
| `404` | Flag off, or event type has no Attachments question | Generic not-found body |
| `409` | Question limit reached for this attendee or seat | `ATTACHMENT_LIMIT_REACHED` |
| `413` | Body larger than the size limit plus overhead | `ATTACHMENT_TOO_LARGE` |
| `429` | Rate limit (`BOOKING_ATTACHMENTS_STAGE_RATE_LIMIT`) | Standard rate-limit body |
| `507` | Instance total cap reached | `ATTACHMENT_STORAGE_FULL` |

Accepted extensions (FR-003, type taken from the extension): `pdf, doc, docx, xls, xlsx, ppt, pptx, txt, csv, png, jpeg, jpg, gif, webp, heic, svg, zip`. HTML is not accepted.

---

## 2. Remove a staged upload

`DELETE /api/booking-attachments/staged/[token]`

Used when an attendee removes a file before submitting. Deletes the staged row. Returns `204`, or `404` with the generic body when the token is unknown or expired.

---

## 3. Open or download a file

`GET /api/booking-attachments/files/[publicId]?disposition=inline|attachment&bookingUid=<uid>&seatUid=<referenceUid>`

- Session path (hosts and organizer): signed-in session. `bookingUid` is required. `seatUid` is optional.
- Attendee path: `bookingUid` for non-seated bookings, or `seatUid` for seat attendees. Only the seat's files and the event type's resources are readable through a seat link.
- Admin sessions get `403` for every file. The admin role has no content path (FR-039).

**Responses**

| Status | When | Headers and body |
|--------|------|------------------|
| `200` | Authorized, file READY | Bytes, exact as stored. See headers below. |
| `404` | Unknown file, file of another booking, scope mismatch, or wrong credential | Generic not-found body, identical for all causes (FR-019, FR-025) |
| `409` | File is PENDING_FETCH or FAILED_FETCH | `ATTACHMENT_NOT_READY`, with `failureStatus` and `failureMessage` when present (SC-005) |
| `403` | Admin session | `ATTACHMENT_CONTENT_FORBIDDEN` |

**Response headers on 200**

```http
Content-Type: <stored type, or application/octet-stream for text/html and unknown types>
Content-Disposition: inline; filename*=UTF-8''<safe name>   (or attachment when disposition=attachment, or for HTML)
Content-Security-Policy: sandbox; default-src 'none'
X-Content-Type-Options: nosniff
Referrer-Policy: no-referrer
Cache-Control: private, no-store
Content-Length: <sizeBytes>
```

The safe name keeps the extension, strips path separators and control characters, and is truncated to 200 bytes in UTF-8 (spec edge case on long names).

---

## 4. Booking page: Files card data

Application interface (tRPC viewer procedure, `packages/trpc/server/routers/viewer/bookingAttachments/`).

**Query** `getForBooking({ bookingUid, seatUid? })`

Returns `{ files: FileDto[], resources: FileDto[], canChange: boolean, changeLockReason?: "STARTED" | "CANCELLED" | "REJECTED" }`.

`FileDto`:

```ts
{
  fileNumber: string;         // "F-1042"
  publicId: string;
  fileName: string;
  sizeBytes: number;
  contentType: string;
  status: "READY" | "PENDING_FETCH" | "FAILED_FETCH";
  failureStatus?: number;
  failureMessage?: string;
  uploaderName: string;
  uploaderEmail: string;      // shown only to the booking's attendees and hosts
  source: "ATTENDEE_UPLOAD" | "LINK" | "REUSED" | "RESOURCE";
}
```

No `bytes`, no `bookingId`, no `id`, no `retainUntil` in the DTO.

**Mutations** (all check `canChange`, FR-022):
- `addFromStage({ bookingUid, seatUid?, token })`
- `addFromLink({ bookingUid, seatUid?, url })` → `201` with `PENDING_FETCH` entry
- `replace({ bookingUid, seatUid?, publicId, token | url })` keeps `fileNumber`
- `remove({ bookingUid, seatUid?, publicId })`
- `reuse({ bookingUid, seatUid?, fileNumber, email })` → on match, creates a copy with a new number. On any refusal, returns the single `ATTACHMENT_NOT_AVAILABLE` error (FR-025).

Every successful mutation writes a booking audit entry with the actor email (FR-037) and triggers `BOOKING_ATTACHMENTS_CHANGED` (FR-035).

---

## 5. Host booking details

Application interface (tRPC viewer procedure). Returns the booking's `files` (all, including seat files for seated sessions, FR-032) with `fileNumber`, `fileName`, `sizeBytes`, `contentType`, `uploaderName`, `uploaderEmail`, `status`, and `failureMessage`. Actions: `remove` (organizer and assigned hosts, FR-026), and `open` / `download` through the serve route with the session path.

**Bookings list**: `getBookingFileCounts({ bookingUids })` returns `{ [bookingUid]: count }` in one grouped query (FR-027). The count shows only READY and PENDING_FETCH rows; FAILED_FETCH rows are counted separately and not shown as attached (note for implementation).

---

## 6. Event type resources

Owner-only tRPC procedures in `packages/trpc/server/routers/viewer/eventTypeResources/`:

- `upload({ eventTypeId, file })`: refuses the 6th file with `RESOURCE_LIMIT_REACHED` (FR-028). Multipart upload goes through the owner route `POST /api/event-types/[id]/resources`, using the same validation as section 1.
- `list({ eventTypeId })`
- `remove({ eventTypeId, publicId })`

Owner download uses the serve route with a session path, scoped to the event type.

---

## 7. Admin storage

Admin-only tRPC procedures in `packages/trpc/server/routers/viewer/admin/attachments/`:

- `storageForUser({ userId })` returns total bytes and the list of organizer files: `fileNumber`, `fileName`, `sizeBytes`, `bookingDate`. No content fields (FR-038, FR-039).
- `storageTotal()` returns the instance total (FR-040).
- `deleteFile({ publicId })` deletes the row and records the admin's email in booking history (FR-037, FR-038).

The admin role has no route that returns bytes (FR-039). The admin pages call only these procedures.

---

## 8. Outputs: emails and calendar

**Booking emails** (attendee and host; created and rescheduled): each file appears as a list item with `F-<n>`, name, size, and an Open link. The Open link is the serve route URL with the attendee's `bookingUid` (or `seatUid`). It is generated per recipient. Sent when the email gate in `data-model.md` is satisfied. Resources are included only once the booking is confirmed (FR-030).

**Calendar event description**: plain-text list of `F-<n> <fileName>` lines. No URLs (FR-034).

---

## Error code summary

| Code | HTTP | Used by |
|------|------|---------|
| `ATTACHMENT_TYPE_NOT_ACCEPTED` | 400 | Stage |
| `ATTACHMENT_EMPTY` | 400 | Stage |
| `ATTACHMENT_TOO_LARGE` | 400 / 413 | Stage |
| `ATTACHMENT_LIMIT_REACHED` | 409 | Stage, add, resource upload (use `RESOURCE_LIMIT_REACHED` for resources) |
| `ATTACHMENT_STORAGE_FULL` | 507 | Stage |
| `ATTACHMENT_NOT_READY` | 409 | Serve |
| `ATTACHMENT_NOT_AVAILABLE` | 404 | Serve, reuse (uniform) |
| `ATTACHMENT_CONTENT_FORBIDDEN` | 403 | Serve, admin session |
| `ATTACHMENT_CHANGE_LOCKED` | 403 | Mutations after start or on cancelled or rejected bookings |

Services throw `ErrorWithCode` (`packages/lib/errors`). The tRPC routers map those to `TRPCError` through the existing error conversion middleware.

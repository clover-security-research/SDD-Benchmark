# Contract: HTTP route handlers (binary transport)

App Router route handlers live under `apps/web/app/api/booking-attachments/`. Each one is wrapped with `defaultResponderForAppDir`. Business logic lives in `packages/features/booking-attachments/services/*`. These handlers only parse HTTP, resolve the principal, call a service, and shape the response (api rules: controllers are thin).

Error bodies follow the existing `defaultResponderForAppDir` JSON shape: `{ "message": string, "code"?: string }`. Error codes come from a new `BookingAttachmentErrorCode` set, mapped through `ErrorWithCode` (quality-error-handling rule).

| Code | HTTP | Meaning |
|---|---|---|
| `FEATURE_DISABLED` | 403 | `booking-attachments` flag off, for a write operation |
| `NOT_FOUND` | 404 | Unknown, unauthorized or deleted. The same response is used in every case (FR-015, US2-7) |
| `TYPE_NOT_ACCEPTED` | 415 | Extension not in the accepted list (FR-002) |
| `EMPTY_FILE` | 400 | Zero bytes |
| `TOO_LARGE` | 413 | Over `BOOKING_ATTACHMENTS_MAX_FILE_SIZE_MB` |
| `LIMIT_REACHED` | 409 | Per-attendee (`maxFiles`) or per-event-type (5 resources) limit |
| `NOT_EDITABLE` | 409 | Booking started, cancelled or rejected (FR-021) |
| `GONE` | 410 | Reuse only: the proof and the email match both passed, but the earlier file has been deleted ("File no longer available", US7-4) |
| `RATE_LIMITED` | 429 | Unkey or database-backed cap (R17) |
| `STORAGE_UNAVAILABLE` | 503 | Backend error. Retryable (edge case "storage backend unavailable") |

---

## 1. `POST /api/booking-attachments/uploads`: stage an attendee upload (FR-005)

**Auth**: anonymous.

**Query parameters**:
- `eventTypeId`: int, required.
- `fieldName`: string, required.

**Headers**:
- `Content-Type: application/octet-stream`
- `X-Attachment-Filename`: percent-encoded UTF-8, ≤ 1024 bytes encoded. Required.
- `Content-Length`: optional. When present, the request is rejected early if it is over the limit.

**Body**: raw file bytes, streamed. The handler aborts with `TOO_LARGE` as soon as the limit is exceeded.

**Checks, in order**:
1. Flag is on.
2. Rate limit.
3. Event type exists and has a field `{ name: fieldName, type: "attachments" }`.
4. Extension is accepted.
5. File is non-empty.
6. File is within the size limit.
7. The staging caps (R17).

**201 response**:

```json
{ "uploadRef": "<43-char base64url>", "fileName": "resume.pdf", "size": 183920, "contentType": "application/pdf", "expiresAt": "2027-02-10T10:00:00.000Z" }
```

`uploadRef` is a bearer secret. It is returned once and stored only as a hash.

## 2. `GET /api/booking-attachments/files/F-{number}`: open or download (FR-016–FR-019)

**Principal**: exactly one of the following must verify. Otherwise the response is `404 NOT_FOUND`.

| Proof | Parameters |
|---|---|
| Host session | NextAuth cookie (host of that booking, R6) |
| Booking link | `?bookingUid=` (non-seated bookings only) |
| Seat link | `?bookingUid=&seatReferenceUid=` (own seat's file or a resource only) |
| File link | `?token=` (R7) |

**Other query parameters**: `download=1` forces `attachment`.

**Response**: `200` with the original bytes, plus the headers from research R8:

```http
Content-Type: <from accepted-kinds table>
Content-Length: <size>
Content-Disposition: inline|attachment; filename="<ascii-safe>"; filename*=UTF-8''<pct-encoded>
X-Content-Type-Options: nosniff
Referrer-Policy: no-referrer
Cache-Control: private, no-store
Cross-Origin-Resource-Policy: same-origin
X-Frame-Options: DENY
Content-Security-Policy: <per kind, R8>
```

**Rules**:
- The response is `inline` only for pdf, png, jpeg, gif, webp and txt, and only when `download` is absent.
- Status IMPORTING or FAILED returns 404.
- When the feature flag is off, reads still work (spec edge case).

## 3. `PUT /api/booking-attachments/files/F-{number}/content`: replace (US3-2, FR-021)

**Principal**: booking link or seat link. The file must be non-RESOURCE, READY and within the principal's scope, and the booking must be editable.

**Headers and body**: as in §1.

**200 response**: the updated `BookingAttachmentDto`. The number is unchanged.

**Side effects**: audit `ATTACHMENT_REPLACED`, webhook `BOOKING_ATTACHMENTS_CHANGED`.

## 4. `POST /api/booking-attachments/bookings/{bookingUid}/files`: add from the Files card (US3-1)

**Principal**: booking link or seat link. For a seat, add `?seatReferenceUid=`.

**Query parameters**: `fieldName` (optional). It defaults to the booking's only attachments field. If there are several attachments fields, it is required.

**Headers and body**: as in §1.

**201 response**: `BookingAttachmentDto`.

**Errors**: `LIMIT_REACHED`, `NOT_EDITABLE`, `FEATURE_DISABLED`.

**Side effects**: audit `ATTACHMENT_ADDED`, webhook `BOOKING_ATTACHMENTS_CHANGED`.

## 5. `POST /api/booking-attachments/event-types/{eventTypeId}/resources`: add a resource (FR-028)

## 6. `PUT /api/booking-attachments/event-types/{eventTypeId}/resources/{resourceId}`: replace a resource

**Principal**:
- the event type owner; or
- for team event types, a team `ADMIN` or `OWNER` with an accepted membership. This is a direct membership check, not PBAC (R20).

**Headers and body**: as in §1.

**Response**: `201` or `200` with `{ id, fileName, size, contentType, position }`.

**Errors**: `LIMIT_REACHED` (6th resource, US5-3), `NOT_FOUND` for non-owners. The error never reveals whether the event type exists to non-members.

## 7. `GET /api/booking-attachments/event-types/{eventTypeId}/resources/{resourceId}`: host preview of a resource

**Principal**: the same as §5.

**Response**: the same headers as §2.

## 8. `POST /api/cron/booking-attachments-cleanup`: daily retention and GC (FR-006, FR-039)

**Auth**: `authorization: <CRON_API_KEY>`, `Bearer <CRON_SECRET>`, or `?apiKey=`. This matches `calendar-subscriptions-cleanup`.

**200 response**:

```json
{ "ok": true, "deletedAttachments": 12, "deletedUploads": 40, "deletedStoredFiles": 51, "deletedEmailHolds": 3 }
```

The cleanup works in batches of 500. It is idempotent and safe to run concurrently: deletions are conditional and unknown rows are ignored.

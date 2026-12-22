# Contract: Attachment HTTP routes (App Router)

**Location**: `apps/web/app/api/booking-attachments/**/route.ts`, wrapped with `defaultResponderForAppDir`. Handlers stay thin: they parse input, resolve the viewer and call `packages/features/booking-attachments` services. Non-tRPC code raises errors as `ErrorWithCode`, which map to the HTTP statuses below.

**Common rules**

- **Credential**: query parameter `credential` = booking `uid` or seat `referenceUid` (R8). Host requests omit it and are authorized by NextAuth session (`getServerSession({ req: buildLegacyRequest(...) })`).
- **Feature flag**: when `booking-attachments` is off, every *write* route returns `403 { code: "feature_disabled" }`. Read and delete routes keep working (FR-050).
- **Error body**: `{ "code": string, "message": string, "details"?: object }`. Messages are i18n keys resolved client-side.
- **Upload headers**: `Content-Type` (browser-reported, defaults to `application/octet-stream`) and `X-File-Name` (`encodeURIComponent` of the original name, ≤ 1024 chars before decoding). The body is the raw bytes.
- **Size limit**: enforced while streaming. Exceeding it aborts with `413 { code: "file_too_large", details: { maxBytes } }`.
- **Type rejection**: `400 { code: "unsupported_file_type", details: { accepted: ["pdf", ...] } }`.
- **Rate-limited**: `429` with the seconds until reset (existing `checkRateLimitAndThrowError` behavior).
- **Error precedence**: 404 is returned instead of 403 when the credential doesn't match the file's booking, so the existence of other bookings' files is not revealed.

---

## 1. Pre-booking upload

`POST /api/booking-attachments/uploads?eventTypeId=<int>&field=<fieldName>`

Headers: `X-Booking-Upload-Session: <base64url 32 bytes>` (required), plus the upload headers.

Checks, in order:

1. Rate limit (R4).
2. The flag is on.
3. The event type exists and is bookable publicly, and `field` is an `attachments` field on it.
4. Session header format.
5. Pending caps per client and per instance.
6. The extension is accepted.
7. Streamed size ≤ max.

| Status | Body |
|---|---|
| `201` | `{ "uploadRef": "<uuid>", "fileName": "<cleaned>", "size": 4194304, "contentType": "application/pdf" }` |
| `400` | `unsupported_file_type` \| `invalid_field` \| `invalid_upload_session` |
| `403` | `feature_disabled` |
| `413` | `file_too_large` |
| `429` | rate limited or `pending_upload_limit` |

`DELETE /api/booking-attachments/uploads/<uploadRef>` with the same `X-Booking-Upload-Session` header removes an unclaimed upload when the attendee removes it before confirming. It returns `204`, or `404` when the session doesn't match or the upload is already claimed.

> Count limit per question: enforced client-side before upload (US1 scenario 4), and authoritatively at claim time.

## 2. Create booking (existing route, extended)

`POST /api/book/event` and `POST /api/book/recurring-event` (Pages Router, unchanged path).

- New optional top-level body property: `attachmentUploadSession: string`.
- `responses[<attachments field>]` uses the shape in [booking-form-field.md](./booking-form-field.md).
- New error codes (HTTP 400): `attachment_claim_failed` (an upload reference is invalid, expired, already claimed or belongs to another session), `attachment_limit_exceeded` and `attachment_required` (the latter from response validation, shown on the question).
- The booking response is unchanged. The booking-success page loads attachments through route 3.

## 3. Files card listing

`GET /api/booking-attachments/bookings/<credential>/files`

| Status | Body |
|---|---|
| `200` | `{ "canEdit": boolean, "editableUntil": ISO8601, "fields": [{ "name", "label", "maxFiles", "allowLinks", "used": number }], "files": BookingAttachmentDto[] }` |
| `404` | unknown credential |

The list is filtered by viewer (R8): a seat credential sees its seat's files plus released resources, and a booking credential sees everything. For non-seated bookings, `uploaderEmail` is shown for every file. `sourceUrl` is never returned.

## 4. Open / download a file

`GET /api/booking-attachments/files/<attachmentId>[?credential=<cred>][&download=1]`

- Authorized when the session user is a host viewer of the file's booking, **or** `credential` authorizes this file (R8). Admin role alone gets `404`.
- `200`: the stored bytes, with the headers from R9. `Content-Disposition: inline` only when R9's inline conditions hold and `download` isn't set. Otherwise `attachment`.
- `404`: not found or not authorized. `409 { code: "not_ready" }` when the file is `IMPORTING` or `FAILED`.
- **Unclaimed uploads are never served** (FR-008).

## 5. Attendee add (upload)

`POST /api/booking-attachments/bookings/<credential>/files?field=<fieldName>` with the upload headers.

- Conditions:
  - the flag is on;
  - the edit window is open (FR-029);
  - the field exists and is an `attachments` field;
  - the locked count for this party or seat is below `maxFiles`;
  - the type and size are valid.
- Rate limited per client (R4) like route 1.
- `201 BookingAttachmentDto`. Side effects: audit `ATTACHMENT_ADDED` and the `BOOKING_ATTACHMENTS_CHANGED` webhook.
- Errors: `403 booking_locked` (started, cancelled or rejected), `409 attachment_limit_exceeded`, plus the common 400/413/429.

## 6. Attendee add from link

`POST /api/booking-attachments/bookings/<credential>/links`, body `{ "field": string, "url": string }`.

- Same conditions as route 5, plus `allowLinks` must be true.
- Creates an `IMPORTING` entry, enqueues `bookingAttachmentsImport` and returns `202 BookingAttachmentDto`.

## 7. Replace

`PUT /api/booking-attachments/bookings/<credential>/files/<attachmentId>` with the upload headers.

- Only for files of the viewer's party or seat with `source ≠ RESOURCE`, while the edit window is open.
- The new content goes to a new `StoredFile`. The row keeps its `number`, the old `StoredFile` is deleted and the status becomes `READY`.
- `200 BookingAttachmentDto`. Audit `ATTACHMENT_REPLACED` and webhook.

## 8. Remove (attendee)

`DELETE /api/booking-attachments/bookings/<credential>/files/<attachmentId>`

Same ownership and window rules as route 7. Returns `204`. Audit `ATTACHMENT_REMOVED` and webhook.

## 9. Retry a failed link

`POST /api/booking-attachments/bookings/<credential>/files/<attachmentId>/retry`

- Only for `status = FAILED` and `source = LINK`, own party or seat, window open, flag on.
- Sets `IMPORTING` and clears the failure fields. The import task reuses the same row and number.
- `202 BookingAttachmentDto`.

## 10. Reuse a file sent before

`POST /api/booking-attachments/bookings/<credential>/reuse`

Body, one of:

```json
{ "field": "resume", "fileLink": "https://app.example.com/api/booking-attachments/files/<id>?credential=<earlierCred>" }
{ "field": "resume", "fileNumber": "F-1042", "earlierBookingLink": "https://app.example.com/booking/<earlierCred>" }
```

- The server parses only its own `WEBAPP_URL` origin from these links and extracts `attachmentId`/`credential`, or `credential` plus the number. Foreign origins give `400 invalid_reuse_link`.
- A file number without an earlier credential fails schema validation (`400`, FR-033 b).
- Authorization (FR-033), all required:
  1. the earlier credential is valid for the source file's booking;
  2. the source file is not a resource and was added by that credential's party or seat;
  3. the source `uploaderEmail` equals the current party's attendee email (or the current seat's attendee email), case-insensitive.
- Plus the current booking's edit window and the field limit (FR-034).
- Any authorization failure returns the same `404 reuse_not_allowed`, which avoids an oracle.
- `201 BookingAttachmentDto` with a new number. Audit `ATTACHMENT_REUSED` and webhook.

## 11. Event type resource upload (host)

`POST /api/booking-attachments/event-types/<eventTypeId>/resources` with the upload headers and a session.

- Authorized for the owner of a personal event type, or a team ADMIN/OWNER membership for a team event type. Otherwise `403`.
- Flag on. Fewer than 5 existing resources, else `409 resource_limit_exceeded`. Same type and size rules.
- `201 EventTypeResourceDto`.

Listing and removing resources go through tRPC ([trpc.md](./trpc.md)).

## 12. Retention cron

`GET|POST /api/cron/booking-attachments-retention`

- Authorization: `authorization: <CRON_API_KEY>` or `Bearer <CRON_SECRET>`.
- Returns `200 { "unclaimedDeleted": n, "attachmentsDeleted": n, "storedFilesDeleted": n }` and `401` otherwise.
- Runs even when the flag is off.

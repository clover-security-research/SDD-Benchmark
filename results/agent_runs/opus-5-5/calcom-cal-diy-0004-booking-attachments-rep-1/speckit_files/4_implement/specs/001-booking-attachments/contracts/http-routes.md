# Contract: HTTP Routes (App Router, `apps/web/app/api/`)

These routes carry binary bodies or are reached from email and webhook links, so they are plain route handlers
rather than tRPC. Each handler is a thin controller: it parses input, resolves the viewer, calls a
`packages/features/booking-attachments` service, and maps `ErrorWithCode` to HTTP. All JSON errors use
`{ "message": "<i18n key>", "code": "<CODE>" }`.

Common error mapping:

| Condition | Status | `code` |
|-----------|--------|--------|
| Feature flag off (write routes only) | 404 | `FEATURE_DISABLED` |
| Rate limited | 429 | `RATE_LIMITED` |
| Not found **or** not authorised for this booking | 404 | `NOT_FOUND` (deliberately the same, so numbers can't be enumerated) |
| Authorised but not allowed now (deadline passed, cancelled, resource, other's file) | 403 | `FORBIDDEN` |
| Validation (type, size, empty, limit, links off) | 400 / 413 | `UNSUPPORTED_TYPE`, `EMPTY_FILE`, `FILE_TOO_LARGE`, `LIMIT_REACHED`, `LINKS_NOT_ALLOWED`, `INVALID_URL` |
| Storage backend unavailable | 503 | `STORAGE_UNAVAILABLE` (retryable) |

---

## 1. `POST /api/booking-attachments/stage`: stage an upload from the booking form (anonymous)

**Query**: `eventTypeId` (int, required), `fieldName` (string, required).
**Headers**: `Content-Type` (declared type, optional), `X-File-Name` (percent-encoded UTF-8, required), and `Content-Length` (optional; when present and over the limit, the request is rejected early).
**Body**: raw file bytes.

Checks, in order:

1. Flag on.
2. Rate limit (`bookingAttachmentStage:<ipHash>`).
3. The event type exists and its `bookingFields` contain a non-hidden field `fieldName` with `type = "attachments"`.
4. The extension is allowed.
5. The streamed size is > 0 and ≤ the limit.

**201**
```json
{ "token": "q3V…43 chars…", "name": "resume.pdf", "size": 4194304, "expiresAt": "2026-12-13T17:22:27.000Z" }
```

The token is single-use, tied to `eventTypeId` (and `fieldName`), and expires after 24 hours (FR-005, A9).

## 2. `GET /api/booking-attachments/{number}`: serve content

**Path**: `number`, matching `F-<digits>` (a bare `<digits>` is also accepted).
**Query** (exactly one of these, or neither when the caller has a host session):

- `booking=<bookingUid>`: attendee credential for a non-seated booking. On a seated booking it grants resources only.
- `seat=<seatReferenceUid>`: seat attendee credential.
- `download=1`: forces `Content-Disposition: attachment`, even for inline-safe types.

**Authorisation**: research R6. The file must belong to the booking identified by the credential, or to a booking on which the session user is a host participant. The instance-admin role grants nothing.

The **200** response streams the exact stored bytes (FR-003) with these headers:

```text
Content-Type: <canonical type if inline, else application/octet-stream>
Content-Length: <size>
Content-Disposition: inline|attachment; filename="<ascii fallback>"; filename*=UTF-8''<pct-encoded>
X-Content-Type-Options: nosniff
Content-Security-Policy: sandbox; default-src 'none'; img-src 'self'; style-src 'unsafe-inline'; frame-ancestors 'self'
Cross-Origin-Resource-Policy: same-origin
Cache-Control: private, no-store
Referrer-Policy: no-referrer
```

The response is inline only when `resolveServeDisposition(ext, declaredType) === "inline"`: the extension is `pdf`, `png`, `jpg`, `jpeg`, `gif` or `webp`, **and** the declared type equals its canonical MIME type. `HEAD` is supported with the same authorisation.

Non-READY files return **409** `{ code: "NOT_READY", status: "importing" | "failed" }`.

## 3. `GET /api/booking-attachments?booking=<uid>|seat=<ref>`: list for an attendee (booking page Files card)

**200** `{ "attachments": BookingAttachmentDto[], "canAdd": boolean, "remainingSlots": number, "editDeadline": ISO | null, "allowLinks": boolean, "maxFiles": number }`

The list follows the viewer rules in R6. For recurring series it includes the series' files (R15).

## 4. `POST /api/booking-attachments/manage`: attendee Add, Replace, Remove, Retry or Reuse (on the booking page)

**Query**: `booking=<uid>` or `seat=<ref>` (required), and `action` (`add` | `replace` | `remove` | `retryLink` | `reuse`).

| action | Additional input | Body |
|--------|------------------|------|
| `add` | `X-File-Name`, `Content-Type` | raw bytes **or** JSON `{ "url": "https://…" }` (with `Content-Type: application/json` and `X-Attachment-Kind: link`) |
| `replace` | `number=F-…`, `X-File-Name`, `Content-Type` | raw bytes |
| `remove` | `number=F-…` | empty |
| `retryLink` | `number=F-…` | JSON `{ "url": "https://…" }` |
| `reuse` | — | JSON `{ "openLink": "https://<host>/api/booking-attachments/F-1042?booking=<uid>" }` or `{ "number": "F-1042", "credential": "<uid or seatRef>" }` |

Server-enforced rules:

- Flag on (except `remove`).
- Status is ACCEPTED, PENDING or AWAITING_HOST, and the current time is before the edit deadline (R7).
- The target file is the viewer's own (and not a RESOURCE) for replace, remove and retryLink.
- The count after the change is ≤ `maxFiles` (per seat on seated bookings).
- The event type still has an attachments field for `add`, `reuse` and `retryLink`.
- Rate limit `bookingAttachmentManage:<ipHash>`.

**200** returns the updated list (the same shape as route 3). Each successful mutation records an audit entry (FR-025) and emits `BOOKING_ATTACHMENTS_CHANGED` (FR-023).

Reuse checks are described in R17. On failure the route returns **404** `NOT_FOUND`, which covers "not available, not yours, or no longer stored" without revealing which. A source that has been deleted returns **410** `{ code: "NO_LONGER_AVAILABLE" }` only when the presented credential is valid for the source booking.

## 5. `POST /api/event-type-resources?eventTypeId=<id>[&replaceId=<id>]`: owner uploads or replaces a resource

This route requires a session, and the user must be the event type owner (or a team ADMIN or OWNER). The flag must be on. The body and headers are the same as route 1. The route enforces a maximum of 5 resources.
**201** returns `EventTypeResourceDto`. Listing and removing resources are tRPC procedures (see [trpc.md](./trpc.md)).

## 6. `GET|POST /api/cron/booking-attachments-retention`: retention job

**Auth**: `Authorization: <CRON_API_KEY>` or `?apiKey=` (same as the existing cron routes).
**200** `{ "deleted": { "staged": n, "ended": n, "cancelled": n, "seatCancelled": n }, "hasMore": boolean }`

The job is idempotent and works in batches. It runs daily (`vercel.json`: `0 2 * * *`), and self-hosted operators schedule it with their own cron.

## Existing route changes

- `POST /api/book/event` and `POST /api/book/recurring-event`: the request body is unchanged in shape. `responses[<attachmentsField>]` carries `AttachmentsResponseInput` (see [booking-field.md](./booking-field.md)). Invalid tokens produce **400** with `message: "attachment_reference_invalid"`, and no booking is created.
- API v1 and v2: **not changed** (A19). An `attachments` field answer sent through those APIs is rejected by the same response schema, because a token can only come from the stage route.

# Contract: Booking Field, Booking Request, Emails, Calendar, Webhooks

All additions are optional members or additive enum values; existing consumers are unaffected.

## Booking field: `attachments`

Added to `fieldTypeEnum` (`packages/prisma/zod-utils.ts`) and stored in `EventType.bookingFields` like any other field.

```json
{
  "name": "attachments",
  "type": "attachments",
  "label": "Upload your resume",
  "required": true,
  "maxFiles": 3,
  "allowLinks": true
}
```

| Property | Rule |
|----------|------|
| `maxFiles` | Integer 1–5, default 3 |
| `allowLinks` | Boolean, default `true` |
| Count per event type | At most one field of this type |
| Availability | Offered in the form builder only while `booking-attachments` is on |
| Stored response | None. The field never appears in `Booking.responses`, `BookingSeat.data`, `customInputs`, or `userFieldsResponses` |

API v2 event type output reports this field with its existing `unknown` mapping; API v2 input cannot create it.

## Booking request: `attachments`

Optional top-level member of the body of `POST /api/book/event` and `POST /api/book/recurring-event` (`bookingCreateBodySchema`).

```json
{
  "responses": { "name": "Ada", "email": "ada@example.com" },
  "attachments": {
    "uploadTokens": ["<token>", "<token>"],
    "links": ["https://drive.google.com/file/d/…/view"],
    "reuse": [{ "number": "F-1042", "code": "493028" }]
  }
}
```

Server rules, all evaluated from the stored event type and the stored uploads:

| Rule | Outcome when broken |
|------|---------------------|
| Flag on, event type has the question, creation source is the web app | Body with `attachments` refused (`attachments_not_available`). Without `attachments`, other sources book normally and "required" is not applied to them |
| `uploadTokens.length + links.length + reuse.length ≤ maxFiles` | Booking refused (`attachments_limit_reached`) |
| `required` → at least one entry | Booking refused (`attachments_required`) |
| `links` non-empty → `allowLinks` | Booking refused (`attachments_not_available`) |
| Each link is `http`/`https`, ≤ 2048 chars | Booking refused (`attachments_invalid_link`). Reachability is not checked here |
| Every token is unexpired, unreserved, `purpose = BOOKING`, scoped to this event type | Booking refused (`attachments_invalid_upload`); nothing is reserved |
| Each reuse entry has a valid code for the booker email in this request | That entry is dropped and reported in the response as not reused; the booking proceeds unless "required" is then unmet |
| Seated event | The object applies to the seat being booked; limit counted per seat |
| Recurring submission | Sent once with the first occurrence; later occurrences in the same submission must not repeat it |

Booking response gains, when the request carried attachments:

```json
{ "attachments": { "attached": ["F-2051", "F-2052"], "fetching": ["F-2053"], "notReused": ["F-1042"] } }
```

## `CalendarEvent.attachments` (internal)

Optional member on `CalendarEvent` (`packages/types/Calendar.d.ts`), filled by `BookingAttachmentNotificationService`:

| Member | Content | Consumer |
|--------|---------|----------|
| `hostFiles` | `BookingAttachmentSummaryDto[]` with sign-in URLs, plus `addedBy` | Organizer / team member emails |
| `attendeeFilesByEmail` | Map attendee email → `BookingAttachmentSummaryDto[]` with `uid`/`seat` URLs | Attendee emails |
| `calendarSummary` | `{ number, name }[]` | `getRichDescription` |

This member must not be serialised into any outbound payload. The webhook builder drops it and writes the shape below; a test asserts that.

## Emails

Templates: attendee and organizer *scheduled*, *rescheduled*, and organizer *request* / attendee *request* (pending) emails get a **Files** block after the existing booking details.

| Recipient | Lists | Link |
|-----------|-------|------|
| Organizer and hosts on the booking | Every `READY` file; resources once (collapsed) | `/api/booking-attachments/F-n` (sign-in as host) |
| Attendee, non-seated | Every `READY` attendee file and every released resource | `…/F-n?uid=<bookingUid>` |
| Attendee, seated | Their own `READY` files and their released resources | `…/F-n?seat=<seatReferenceUid>` |

Each line: number, name (plain text), human-readable size, Open link. Never the pasted link, never an entry that failed or is still being fetched. Pending or unpaid bookings list no resources for the attendee.

Timing: with no links, as today. With links, sent when the last fetch finishes or at 90 seconds (queue granularity applies).

## Calendar event description

A plain-text section appended by `getRichDescription`:

```text
Files:
F-2051 resume.pdf
F-2052 portfolio.zip
```

No links. Seated events: resources only. Not rewritten when files change after booking.

## Webhooks

### `attachments` on booking payloads

Added to the payload of `BOOKING_CREATED`, `BOOKING_RESCHEDULED`, and the new trigger. Omitted when the booking has no listable file.

```json
{
  "triggerEvent": "BOOKING_CREATED",
  "payload": {
    "uid": "bk_…",
    "attachments": [
      {
        "number": "F-2051",
        "name": "resume.pdf",
        "size": 183422,
        "type": "application/pdf",
        "source": "upload",
        "url": "https://cal.example.com/api/booking-attachments/F-2051?uid=bk_…"
      }
    ]
  }
}
```

| Field | Rule |
|-------|------|
| `number` | `F-<n>` |
| `name` | Cleaned file name |
| `size` | Bytes |
| `type` | Content type derived from the recognised kind |
| `source` | `upload`, `link`, `reuse`, `resource` |
| `url` | Opens the file without sign-in using the booking link (`uid`), or the seat link (`seat`) on seated events |

Listed: `READY` attendee files; resources only when released and the booking is `ACCEPTED`. On seated events the payload is for one seat's booking action and lists that seat's files and resources only. The pasted link, failure details and other seats' files are never included. Signing and delivery are unchanged.

### New trigger `BOOKING_ATTACHMENTS_CHANGED`

Fired after a file is added, becomes ready (link fetched), is replaced, is removed by an attendee, host or administrator, or is reused, and when resources are released. Deletion by the retention job does not fire it.

```json
{
  "triggerEvent": "BOOKING_ATTACHMENTS_CHANGED",
  "createdAt": "2027-02-10T09:30:00.000Z",
  "payload": {
    "bookingId": 812,
    "uid": "bk_…",
    "eventTypeId": 44,
    "title": "Interview",
    "startTime": "2027-02-12T14:00:00.000Z",
    "endTime": "2027-02-12T14:30:00.000Z",
    "change": { "action": "replaced", "number": "F-2051" },
    "attachments": [ … same shape as above … ]
  }
}
```

`change.action` ∈ `added`, `replaced`, `removed`, `reused`, `released`. Subscribers are resolved like other booking triggers (user, team, event type). Selectable in the webhook form; payload version `2021-10-20`.

## Audit entries

`BookingAudit.action` ∈ `ATTACHMENT_ADDED`, `ATTACHMENT_REPLACED`, `ATTACHMENT_REMOVED`, `ATTACHMENT_REUSED`; `data`:

```json
{ "number": "F-2051", "fileName": "resume.pdf", "sizeBytes": 183422, "source": "upload", "via": "booking_link" }
```

Actor: the attendee for `via: "booking_link"`; the user for `via: "host"` or `"admin"`; the system actor for retention-independent system actions (link fetched). Displayed as "File added", "File replaced", "File removed", "File reused".

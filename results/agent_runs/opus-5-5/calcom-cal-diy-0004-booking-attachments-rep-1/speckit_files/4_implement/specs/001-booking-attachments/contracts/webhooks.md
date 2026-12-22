# Contract: Webhooks, Emails and Calendar Descriptions

## New trigger: `BOOKING_ATTACHMENTS_CHANGED`

- Added to the `WebhookTriggerEvents` enum and to the trigger list in `packages/features/webhooks/lib/constants.ts`, so it appears in the webhook form (with the label `booking_attachments_changed` translated).
- **Fires on**: add, replace or remove (actor = attendee | host | admin | retention), reuse, link import READY, and link import FAILED.
- **Delivery**: the existing `WebhookTaskerProducerService` path. HMAC signing and the `X-Cal-Signature-256` header are unchanged.

```json
{
  "triggerEvent": "BOOKING_ATTACHMENTS_CHANGED",
  "createdAt": "2027-02-10T10:00:00.000Z",
  "payload": {
    "bookingUid": "abc123",
    "bookingId": 991,
    "eventTypeId": 42,
    "change": {
      "kind": "added | replaced | removed | reused | import_succeeded | import_failed",
      "number": "F-1042",
      "actor": { "type": "attendee | host | admin | system", "email": "a@x.com | null", "name": "…" }
    },
    "attachments": [ /* BookingWebhookAttachment[]: the booking's full current list */ ]
  }
}
```

## Additive field on existing payloads

`BOOKING_CREATED` and `BOOKING_RESCHEDULED` (and `BOOKING_REQUESTED`, because it uses the same builder) gain
`payload.attachments: BookingWebhookAttachment[]`. The field is **additive and optional**, so no existing key changes
(`api-no-breaking-changes`). When the flag is off or there are no files, it is an empty array.

```ts
interface BookingWebhookAttachment {
  number: string;              // "F-1042"
  name: string;
  size: number;                // bytes; 0 while importing or failed
  contentType: string;         // declared type as stored
  status: "ready" | "importing" | "failed";
  source: "upload" | "link" | "reuse" | "resource";
  url: string | null;          // null unless ready
  // e.g. https://app.example.com/api/booking-attachments/F-1042?booking=<uid>
  //  or  …?seat=<seatReferenceUid> for a seat attendee's file
}
```

`url` uses the same per-booking credential an attendee holds (FR-012, FR-023). It never contains `storageKey`.
Webhook subscribers already receive `uid` today, so this doesn't widen who can access the booking.

## Emails (FR-021)

The following emails render a "Files" block from `evt.attachments`, filtered for the recipient:

- attendee and organizer scheduled emails;
- attendee and organizer request (pending) emails;
- attendee and organizer rescheduled emails, including round-robin reschedule.

The block is a new `packages/emails/src/components/AttachmentsInfo.tsx`.

| Recipient | Files listed | Open link credential |
|-----------|--------------|----------------------|
| Organizer and host team members | All (seated: all seats, grouped by uploader) | `?booking=<uid>`. On seated bookings, a host must be signed in, and the link shows the sign-in page. |
| Attendee (non-seated) | All attendee files and resources | `?booking=<uid>` |
| Seat attendee | Their own seat's files and resources | `?seat=<seatReferenceUid>` |

Each row shows the number, name, human-readable size and an "Open" link. IMPORTING rows show "still importing" and no
link. FAILED rows show "Couldn't fetch". All strings are translatable.

Timing: see research R10. Emails go out after the imports finish or 90 seconds after booking, whichever is first.

## Calendar event description (FR-021, A14)

`getRichDescription` / `getRichDescriptionHTML` append:

```text
Files:
F-1042 resume.pdf
F-1043 floor-plan.svg
```

The section has **no URLs, sizes or contents**. Seated bookings list resources only, because the calendar event is shared across seats.

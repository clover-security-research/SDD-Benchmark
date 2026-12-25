# Contract: Booking Attachments Webhooks

**Feature**: [../spec.md](../spec.md) | **Research**: [../research.md](../research.md) (R12)

## Changes to existing triggers

`BOOKING_CREATED` and `BOOKING_RESCHEDULED` payloads gain an `attachments` array under the booking object. The change is additive: existing fields keep their names and types, so existing subscribers are not affected (`api-no-breaking-changes`).

```json
{
  "triggerEvent": "BOOKING_CREATED",
  "createdAt": "2027-02-09T10:00:00.000Z",
  "payload": {
    "uid": "abc123",
    "title": "Interview",
    "startTime": "2027-02-10T15:00:00.000Z",
    "endTime": "2027-02-10T15:30:00.000Z",
    "attachments": [
      {
        "fileNumber": "F-1042",
        "name": "resume.pdf",
        "sizeBytes": 183201,
        "contentType": "application/pdf",
        "url": "https://<instance>/api/booking-attachments/files/<publicId>?bookingUid=abc123",
        "status": "READY",
        "source": "ATTENDEE_UPLOAD"
      }
    ]
  }
}
```

Rules:
- `attachments` is always present on these payloads. It is `[]` when the booking has no files.
- Entries with `status` other than `READY` are included so subscribers can see pending and failed links. `url` is `null` for those entries.
- `url` is the serve route with the booking uid. The URL requires the booking uid, so it stays a booking credential (FR-035).
- `uploaderEmail` is not included in webhook payloads. It is available to hosts through the booking page only.

## New trigger: `BOOKING_ATTACHMENTS_CHANGED`

Fires when a file is added, replaced, or removed (FR-035, spec US7 AS5). Also fires on reuse.

```json
{
  "triggerEvent": "BOOKING_ATTACHMENTS_CHANGED",
  "createdAt": "2027-02-11T09:30:00.000Z",
  "payload": {
    "uid": "abc123",
    "change": "ADDED",
    "fileNumber": "F-1043",
    "attachments": [ /* full current list, same shape as above */ ]
  }
}
```

- `change`: `ADDED` | `REPLACED` | `REMOVED` | `REUSED`.
- `attachments` is the full list after the change, so a subscriber can resync without history.
- Delivery, retries, and signing use the existing webhook path (`WebhookProducerService`, `sendPayload.ts`), and the signature header is unchanged (FR-035).
- The trigger is opt-in per webhook subscription, like the other booking triggers.

## Versioning

Both changes ship in the current payload version (`v2021-10-20` builder). No new payload version is created, because the change is additive.

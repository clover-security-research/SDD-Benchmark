# Contract: Booking Attachments Webhooks

**Feature**: [../spec.md](../spec.md) | **Data model**: [../data-model.md](../data-model.md)

Changes are additive. Existing payload fields and existing trigger events keep their shape (`api-no-breaking-changes`). Payloads stay signed with the subscriber's existing secret (FR-045). Everything in this contract is omitted when the `booking-attachments` flag is off (FR-054).

## 1. `attachments` on existing booking payloads

Added to the payloads of `BOOKING_CREATED` and `BOOKING_RESCHEDULED` (FR-043), built in `packages/features/webhooks/lib/factory/versioned/v2021-10-20/BookingPayloadBuilder.ts`.

```json
{
  "triggerEvent": "BOOKING_CREATED",
  "payload": {
    "...existing fields unchanged...": "",
    "attachments": [
      {
        "number": "F-1042",
        "name": "resume.pdf",
        "size": 1048576,
        "contentType": "application/pdf",
        "link": "https://app.example.com/booking/<uid>?file=F-1042"
      }
    ]
  }
}
```

Field rules:

| Field | Type | Source | Notes |
|-------|------|--------|-------|
| `number` | string | `F-<fileNumber>` | Matches emails and booking page (FR-019) |
| `name` | string | `fileName` | As received. Not sanitised in the payload; subscribers must treat it as data |
| `size` | integer | `sizeBytes` | Bytes |
| `contentType` | string | `contentType` | As received |
| `link` | string | Attendee-style booking link carrying the booking uid | Same link form as FR-024 |

- `attachments` is always present when the flag is on. It is `[]` when the booking has no files.
- Only `READY` attachments are listed. `FAILED` and `PENDING_IMPORT` entries are not sent in this version (they appear on the booking page only).
- Removed attachments are not listed.
- The DTO is `BookingAttachmentDto` in `packages/lib/dto/`. The payload builder maps DTO → payload; it never receives a Prisma row.

## 2. New trigger event `BOOKING_ATTACHMENTS_CHANGED`

Sent when a file is added, replaced, removed or reused (FR-044). Added to `WebhookTriggerEvents` in `packages/prisma/schema.prisma` and to `packages/features/webhooks/lib/constants.ts`. Subscribers opt in explicitly, so existing subscriptions are unaffected.

```json
{
  "triggerEvent": "BOOKING_ATTACHMENTS_CHANGED",
  "payload": {
    "uid": "<booking uid>",
    "eventTypeId": 12,
    "startTime": "2027-02-10T09:00:00Z",
    "endTime": "2027-02-10T09:30:00Z",
    "change": { "action": "ADDED", "number": "F-1043" },
    "attachments": [ /* same shape as §1 */ ]
  }
}
```

- `change.action` is one of `ADDED`, `REPLACED`, `REMOVED`, `REUSED`. `REPLACED` keeps the same `number` (FR-026).
- `attachments` is the complete list after the change, not a diff.
- Delivery uses the existing webhook delivery task (`webhookDelivery` in `packages/features/tasker/tasks/index.ts`) and its retry configuration.

## 3. Signing

Unchanged: the existing `X-Cal-Signature-256` header over the body, using the subscriber's secret (FR-045). No new header and no new secret.

## 4. Compatibility

- Consumers that ignore unknown fields are unaffected by §1.
- Consumers that do not subscribe to `BOOKING_ATTACHMENTS_CHANGED` receive nothing new.
- Versioning: the change lands in the existing `v2021-10-20` payload builder. It adds fields only, so no new version is created.

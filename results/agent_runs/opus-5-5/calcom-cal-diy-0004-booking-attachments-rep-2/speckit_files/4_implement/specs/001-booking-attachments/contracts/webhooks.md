# Contract: Webhook payloads

Signing, delivery, retries and versioning are unchanged. Webhooks are signed with `X-Cal-Signature-256` HMAC and use version `2021-10-20`. All additions are optional fields or a new trigger, so existing consumers are unaffected (api-no-breaking-changes rule).

## Attachment item (shared shape)

```json
{
  "number": 1042,
  "displayNumber": "F-1042",
  "name": "Jane Doe – Resume.pdf",
  "size": 183920,
  "contentType": "application/pdf",
  "status": "READY",
  "source": "UPLOAD",
  "url": "https://cal.example.com/api/booking-attachments/files/F-1042?token=Q2x…"
}
```

The FR-035 fields are `number`, `name`, `size`, `contentType` and `url`. `displayNumber`, `status` and `source` are additive conveniences.

- `contentType` is the delivered type from the accepted-kinds table, not the uploader's claim.
- `url` is the file-specific link (FR-019, research R7). It grants Open and Download of this file only. It is `null` while `status` is `"IMPORTING"` or `"FAILED"`.
- `name` is raw UTF-8 text. Consumers must treat it as untrusted. Payloads are JSON-encoded, so no other escaping is applied (FR-037).
- Payloads sent to subscribers list **all** seats' files, because subscribers are host-controlled.

## `BOOKING_CREATED` and `BOOKING_RESCHEDULED` (changed, additive)

`payload.attachments: AttachmentItem[]` is added. It is always present when the `booking-attachments` flag is on, `[]` when the booking has no files, and absent when the flag is off. All existing fields are unchanged.

- **Rescheduled bookings**: the list contains the moved files with their original numbers and URLs (FR-038).
- **`BOOKING_REQUESTED`** (requires confirmation): carries the same field for consistency.
- **`BOOKING_CREATED` after host confirmation** (`handleConfirmation.ts`): also carries the field.

## `BOOKING_ATTACHMENTS_CHANGED` (new trigger)

Fires after these events (FR-036):

| Event | Actor |
|---|---|
| add | attendee or host |
| replace | attendee |
| remove | attendee, host or admin |
| reuse | attendee |
| link-import completion | `READY` or `FAILED` |
| retention does **not** fire it | — |

Retention runs after the booking is over, which avoids noisy bulk deliveries. The resulting deletions are visible in the activity log only through system actor entries.

```json
{
  "triggerEvent": "BOOKING_ATTACHMENTS_CHANGED",
  "createdAt": "2027-02-10T10:02:11.000Z",
  "payload": {
    "bookingId": 98123,
    "bookingUid": "k3n8…",
    "eventTypeId": 412,
    "change": { "type": "ADDED", "number": 1043 },
    "attachments": [ { "…": "AttachmentItem, full current list" } ]
  }
}
```

`change.type` is one of `ADDED`, `REPLACED`, `REMOVED`, `REUSED`, `IMPORT_SUCCEEDED` or `IMPORT_FAILED`.

Subscribers are resolved like booking webhooks: user, event type, team, and the organization of the booking. The trigger appears in the webhook form under core triggers, with i18n key `booking_attachments_changed` = "Booking attachments changed".

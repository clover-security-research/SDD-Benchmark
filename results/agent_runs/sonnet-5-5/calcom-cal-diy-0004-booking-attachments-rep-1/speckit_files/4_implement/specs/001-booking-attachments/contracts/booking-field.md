# Contract: `attachments` booking field

Stored in `EventType.bookingFields`:

```json
{
  "name": "attachments",
  "type": "attachments",
  "label": "Your CV",
  "required": false,
  "maxFiles": 3,
  "allowLinks": true,
  "sources": [{ "id": "default", "label": "Default" }]
}
```

Booking request value for the field (`responses.attachments`), validated server-side by `getBookingResponsesSchema`:

```json
[
  { "kind": "upload", "stagedId": "<opaque>" },
  { "kind": "link", "url": "https://…" },
  { "kind": "reuse", "fileNumber": 123, "earlierBookingUid": "…" }
]
```

Server rules: `length ≤ maxFiles` (per attendee, per seat); `required` ⇒ at least one item with an error message naming
the question label; `link` items rejected when `allowLinks` is false; each `stagedId` claimed atomically; unknown or
claimed ids refused with the same error. The editor hides the type when the `booking-attachments` flag is off.

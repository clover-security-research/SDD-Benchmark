# Contract: webhook payloads

Additive field on `BOOKING_CREATED`, `BOOKING_RESCHEDULED` and new trigger `BOOKING_ATTACHMENTS_CHANGED`
(also fired when an async link import finishes). Existing consumers are unaffected (FR-027); signing unchanged.

```json
{
  "attachments": [
    {
      "number": "F-1042",
      "name": "resume.pdf",
      "sizeBytes": 183422,
      "contentType": "application/pdf",
      "openUrl": "https://<instance>/api/booking-attachments/1042/file?booking=<uid>"
    }
  ]
}
```
- `attachments` is `[]` when none. `openUrl` is attendee-style (works with the booking uid; seated bookings include
  the seat reference per recipient). Same list powers emails, calendar description (number + name only) and booking
  page (SC-003).
- `BOOKING_ATTACHMENTS_CHANGED` payload adds `change: "added" | "replaced" | "removed" | "reused" | "imported"`.

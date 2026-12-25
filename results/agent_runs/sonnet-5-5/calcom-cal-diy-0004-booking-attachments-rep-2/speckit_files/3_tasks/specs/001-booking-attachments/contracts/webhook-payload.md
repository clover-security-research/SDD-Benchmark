# Webhook Payload Additions

Additive, optional field (no breaking change). Signature is computed over the full body as today.

```json
{
  "triggerEvent": "BOOKING_CREATED",
  "payload": {
    "attachments": [
      {
        "number": "F-1042",
        "name": "resume.pdf",
        "size": 183204,
        "contentType": "application/pdf",
        "url": "https://<app>/api/booking-attachments/F-1042?booking=<uid>"
      }
    ]
  }
}
```

- Included on `BOOKING_CREATED`, `BOOKING_RESCHEDULED` and the new `BOOKING_ATTACHMENTS_CHANGED` (fired on add, replace, remove, reuse, with the current list).
- `url` works only for the booking it names; for seated bookings the list is the complete set for subscribers (hosts), and seat-scoped links are not emitted in webhooks.
- Failed or pending entries are listed with `status` and are omitted from `url` serving until ready.

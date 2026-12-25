# Contract: webhooks

Additive only (`api-no-breaking-changes`). Signing, retries and delivery are unchanged.

## New trigger

`BOOKING_ATTACHMENTS_CHANGED` fires when files are added, replaced, removed or reused. It is added to the
`WebhookTriggerEvents` enum, webhook constants, trigger pickers, and the versioned payload factory.

## `attachments` element (optional array on `BOOKING_CREATED`, `BOOKING_RESCHEDULED`, `BOOKING_ATTACHMENTS_CHANGED`)

```json
{
  "fileNumber": 482,
  "name": "resume.pdf",
  "size": 48211,
  "contentType": "application/pdf",
  "origin": "UPLOAD",
  "state": "READY",
  "addedBy": "attendee",
  "url": "https://<webapp>/booking/<uid>?file=F-482"
}
```

## `BOOKING_ATTACHMENTS_CHANGED` payload

```json
{
  "triggerEvent": "BOOKING_ATTACHMENTS_CHANGED",
  "createdAt": "…",
  "payload": {
    "uid": "<booking uid>",
    "change": "added | replaced | removed | reused",
    "fileNumber": 482,
    "attachments": [ /* current full list, shape above */ ]
  }
}
```

- Seated bookings: the host-side webhook lists all seats' files (host-equivalent audience).
- Names are plain text; consumers must treat them as untrusted.
- File bytes are never included.

# Contract: Webhook payloads

Signing, delivery and templating are unchanged. Payloads go through `sendPayload` with `X-Cal-Signature-256`.

## `attachments` on BOOKING_CREATED and BOOKING_RESCHEDULED (additive, non-breaking)

`payload.attachments` is added. It is absent when the event type has no attachments and there are no resources, so existing consumers aren't affected (`agents/rules/api-no-breaking-changes.md`).

```json
{
  "triggerEvent": "BOOKING_CREATED",
  "createdAt": "2026-12-12T10:00:00.000Z",
  "payload": {
    "uid": "bk_9a…",
    "...": "existing fields unchanged",
    "attachments": [
      {
        "number": "F-1042",
        "name": "resume.pdf",
        "size": 4194304,
        "contentType": "application/pdf",
        "status": "READY",
        "url": "https://app.example.com/api/booking-attachments/files/3f6c…?credential=bk_9a…"
      },
      {
        "number": "F-1043",
        "name": "portfolio",
        "size": 0,
        "contentType": "application/octet-stream",
        "status": "IMPORTING",
        "url": "https://app.example.com/api/booking-attachments/files/7d21…?credential=bk_9a…"
      }
    ]
  }
}
```

- `status` is one of `READY`, `IMPORTING` or `FAILED`. When it is `FAILED`, `failureReason` (lower-snake reason) and `failureStatusCode` are added.
- `url` carries the **booking uid** credential, which is the host-level link (R8). It works for seated bookings too, where it lists every seat's files, because subscribers are the organizer's systems. A `GET` on `url` returns the bytes once `status` is `READY`, and `409` before that.
- Internal identifiers (`bookingSeatId`, `source`, `sourceUrl`, `uploaderEmail`) are **not** included. Uploader identity can be derived from the booking's attendees.
- The internal `CalendarEvent.attachments` is mapped by `toWebhookAttachments()` before sending. This is needed because `EventPayloadType` spreads `CalendarEvent`, and the raw internal list must not leak.

## New trigger `BOOKING_ATTACHMENTS_CHANGED`

- It can be selected in the webhook form under core triggers, with the label `booking_attachments_changed`.
- It fires on: attendee add, replace, remove and reuse; link import finished (`READY`) or failed (`FAILED`); host remove; admin delete. It never fires for initial claims at booking creation, because BOOKING_CREATED covers those.

```json
{
  "triggerEvent": "BOOKING_ATTACHMENTS_CHANGED",
  "createdAt": "2026-12-12T10:05:00.000Z",
  "payload": {
    "...": "standard booking payload (same builder as BOOKING_CREATED)",
    "attachments": ["…current full list, as above, after the change…"],
    "attachmentChange": {
      "action": "ADDED | REPLACED | REMOVED | REUSED | IMPORT_SUCCEEDED | IMPORT_FAILED",
      "fileNumber": "F-1044"
    }
  }
}
```

Registration points:

- Prisma enum and migration;
- `packages/features/webhooks/lib/constants.ts`;
- `apps/web/modules/webhooks/components/WebhookForm.tsx`;
- `PayloadBuilderFactory` ("booking" builder);
- `packages/i18n/locales/en/common.json`.

API v2 webhook inputs are out of scope (spec non-goal).

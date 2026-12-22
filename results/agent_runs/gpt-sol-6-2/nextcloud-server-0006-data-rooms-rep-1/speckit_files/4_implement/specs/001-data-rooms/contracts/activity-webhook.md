<!--
  SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Activity and webhook interfaces

## Activity

`GET /apps/data_rooms/rooms/{room}/activity` lists room events for current deal-team roles. Filter by event type, visitor, group, document and time range. Use stable pagination by timestamp and event ID. `GET /apps/data_rooms/rooms/{room}/activity/export` exports the same filtered records as UTF-8 CSV with time, event type, visitor email, group, document number, page and estimated active seconds, as applicable.

Nextcloud Activity receives recipient-specific generic entries with opaque room-event references. Authorized resolution links to the room's Activity. Activity listings, feeds and notifications carry no room, visitor or document details before a live membership check. Current room roles govern detail access and export. Record the administrative actions in FR-022 using the existing critical-action audit mechanism, with stable action names, actor and relevant identifiers. Track room creation counts, room participant counts, median and p95 first-page timings and share of rooms with webhook enabled in aggregate reporting.

## CRM configuration and delivery

Room admins use `PUT /apps/data_rooms/rooms/{room}/webhook` with an approved destination ID and optional secret. Omit the secret to retain it and pass null to clear it. Read and write responses expose only destination metadata, enabled status and whether a secret exists. `POST /apps/data_rooms/rooms/{room}/webhook/test` sends a synthetic test event and returns delivery result, HTTP status if available and up to 1 KiB of plain-text response, rendered as text in the UI. Approved HTTP and HTTPS gateways must also pass instance outbound policy.

Requests are JSON POSTs. The following illustrates a document-view event.

```json
{
  "schemaVersion": 1,
  "eventId": "evt_example",
  "type": "document.view",
  "occurredAt": "2027-02-04T13:00:00Z",
  "room": {"id": "room_example", "name": "Project Pine"},
  "group": {"id": "group_example", "name": "Advisers"},
  "visitorEmail": "visitor@example.test",
  "documentNumber": "2.4"
}
```

- Live event types are `visitor.sign_in`, `nda.accepted`, `document.view`, `document.download` and `room.closed`. Use null for inapplicable group, visitor or document fields. The synthetic event uses `webhook.test`.
- With a secret, send `X-Data-Room-Signature: sha256=<hex>` containing the HMAC-SHA256 of the exact UTF-8 body. Retries reuse the original event ID and body. Delivery is at least once; consumers can deduplicate by event ID.
- A 2xx status completes delivery. Transport and other HTTP failures get up to three retries, targeted at 1, 5 and 15 minutes after the first attempt and bounded to 30 minutes from that attempt. Use a due-job schedule that can process overdue attempts within the window. Approval loss, deletion or superseded configuration cancels queued sends. Current outbound policy applies on every attempt.

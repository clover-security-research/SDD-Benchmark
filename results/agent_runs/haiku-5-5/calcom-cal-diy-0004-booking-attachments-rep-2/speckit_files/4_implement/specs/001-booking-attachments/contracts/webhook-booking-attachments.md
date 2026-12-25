# Contract: webhook payloads with attachments

**Feature**: [../spec.md](../spec.md) | **Plan**: [../plan.md](../plan.md) | **Research**: [Decision 19](../research.md)

## Changes

| Event | Change | Breaking? |
|-------|--------|-----------|
| `BOOKING_CREATED` | New optional field `attachments` | No |
| `BOOKING_RESCHEDULED` | New optional field `attachments` | No |
| `BOOKING_ATTACHMENTS_CHANGED` | New trigger event | No (new subscription type) |

Existing fields and event names do not change. Subscribers that ignore `attachments` see no difference.

## `attachments` entry

```json
{
  "number": "F-1042",
  "name": "resume-ana.pdf",
  "sizeBytes": 183201,
  "contentType": "application/pdf",
  "url": "https://<instance>/api/booking-attachments/1042?booking=<bookingUid>"
}
```

- `url` is the attendee link (FR-015). It works only with the booking uid in the query, as the spec requires.
- The array is empty when the booking has no files, never absent once the feature flag is on.
- Entries are ordered by number ascending for stable diffs.
- Files still `PENDING_IMPORT` or `FAILED` are included with `status` set, so automation can tell a missing file from a failed one. `url` is omitted for `FAILED`.

## `BOOKING_ATTACHMENTS_CHANGED`

Sent when a file is added, replaced, removed or reused (FR-027, US7.4). Payload follows the same envelope as other booking webhooks:

```json
{
  "triggerEvent": "BOOKING_ATTACHMENTS_CHANGED",
  "createdAt": "2027-01-10T09:00:00.000Z",
  "payload": {
    "bookingId": 123,
    "bookingUid": "abc123",
    "change": "ADDED | REPLACED | REMOVED | REUSED",
    "actorEmail": "ana@example.com",
    "attachments": [ { "number": "F-1042", "name": "resume-ana.pdf", "sizeBytes": 183201, "contentType": "application/pdf", "url": "..." } ]
  }
}
```

- `attachments` is the full current list after the change, not a diff.
- `actorEmail` is recorded the same way as in the audit log (FR-028).

## Signing

Signed with the webhook's secret using the existing `createWebhookSignature` (HMAC-SHA256 over the body), the same as other webhooks. The header name and format do not change.

## Delivery

Delivered by the existing `webhookDelivery` Tasker task (`packages/features/tasker/tasks/webhookDelivery.ts`), so retries follow `tasksConfig`.

## Versioning

Added to the existing versioned payload builders under `packages/features/webhooks/lib/factory/versioned/`. Existing version identifiers do not change. A new version is not needed, because the change is additive.

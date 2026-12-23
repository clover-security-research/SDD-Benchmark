# Activity Webhook Contract

The app sends room events to one administrator-configured HTTP or HTTPS destination per room. Delivery is asynchronous and retried independently of room activity persistence.

## Request

- Method: `POST`
- Content type: `application/json; charset=utf-8`
- Body is UTF-8 JSON encoded once; the exact transmitted bytes are the bytes used for signature calculation.
- Headers:
  - `X-Nextcloud-Data-Rooms-Event`: stable UUID for delivery deduplication.
  - `X-Nextcloud-Data-Rooms-Timestamp`: UTC Unix timestamp in seconds.
  - `X-Nextcloud-Data-Rooms-Signature`: `sha256=` followed by lowercase hex HMAC-SHA256 of the exact request body using the configured secret. Omit the signature only when no shared secret is configured.

Example event shape:

```json
{
  "id": "event-uuid",
  "type": "document.viewed",
  "occurredAt": "2026-12-22T12:34:56Z",
  "room": { "id": "room-token", "name": "Project North" },
  "group": { "id": "group-token", "name": "Bidder A" },
  "visitor": { "email": "visitor@example.test" },
  "document": { "index": "1.2", "path": "Financials/Q4.pdf" },
  "page": { "number": 3, "durationMs": 42000 }
}
```

Fields that do not apply to an event type are omitted. Supported types are `visitor.signed_in`, `nda.accepted`, `document.viewed`, `document.downloaded`, and `room.closed`. Do not include another bidder group's data, session tokens, challenge codes, or webhook secret. The `document.index` and path are omitted for events without a document.

## Delivery and response handling

- A successful 2xx response marks the delivery complete. A timeout or non-2xx response is retryable.
- Retry up to three total attempts across no more than thirty minutes, using durable background-job state and bounded backoff.
- Use Nextcloud's HTTP client, a bounded timeout/body size, and destination validation. Disable redirects or revalidate every redirect target; reject loopback, link-local, multicast, and metadata-service addresses after DNS resolution. Preserve an administrator-approved deployment policy for private-network CRM endpoints.
- Record status and a bounded, sanitized response excerpt for an administrator's test result. Never include credentials, signature secrets, or unbounded response bodies in logs.
- Webhook test sends a non-sensitive test event and reports response status/body to the administrator. Test requests do not appear as visitor activity.
- A receiver should verify the HMAC with a constant-time comparison, check timestamp tolerance, and deduplicate by event ID.

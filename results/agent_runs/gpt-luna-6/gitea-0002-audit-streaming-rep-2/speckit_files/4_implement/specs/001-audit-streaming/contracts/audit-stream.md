# Audit Stream Contract

Every stream receives the same redacted event representation used by query/export. Delivery is asynchronous and at least once. A receiver must deduplicate messages by the stable event `id`.

## Event representation

Each event contains:

```json
{
  "id": 42,
  "action": "repository.visibility",
  "actor": {"type": "user", "id": 7, "name": "alice"},
  "scope": {"type": "organization", "id": 3, "name": "example"},
  "target": {"type": "repository", "id": 19, "name": "example/project"},
  "time": "2026-12-22T12:34:56Z",
  "ip_address": "192.0.2.8",
  "origin": "ui",
  "message": "Repository visibility changed",
  "metadata": {"visibility": "***"}
}
```

The example is illustrative. Actor, target, and metadata fields may be absent when not applicable; an unresolved actor is explicit with `type: "unknown"`. Event metadata and any configured sensitive field are redacted before persistence and before either transport. The stable ID is present in all representations.

## HTTPS destination

- Method: `POST` to a configured `https://` endpoint.
- Content type: `application/x-ndjson; charset=utf-8`.
- Body: a batch of event objects, one compact JSON object per line, ending each line with LF. No credentials or unredacted fields appear in the payload.
- Authentication: destination-specific configured authorization headers; credentials are encrypted at rest and sent only over verified TLS.
- Success: a 2xx response marks the batch delivered. Non-2xx responses, timeouts, and connection failures remain pending and retry with backoff. Retries may duplicate events; use `id` to deduplicate.
- Delivery health exposes the last probe/attempt time, status, and sanitized error. Temporary failure does not remove events from query/export.

## TLS syslog destination

- Message format: one RFC 5424 message per event. `APP-NAME` identifies Gitea, `MSGID` identifies the action, structured data includes the stable event ID and scope, and `MSG` contains the redacted JSON event. RFC 5425 octet counting frames each message over TLS.
- Transport: TLS using RFC 5425 framing and a verified server certificate/hostname. Support client certificate authentication where configured. Use TLS 1.2 or newer and prefer TLS 1.3 when available.
- Each event is considered delivered after the TLS connection accepts its framed message. Connection failures remain pending for retry. A retry may duplicate a message and retains the original event ID.

## Network and secret handling

- Reject non-TLS HTTPS/syslog configurations.
- Apply the configured instance network policy to the hostname and every resolved address at connection time. The transport must connect to a validated address and retain the original hostname for TLS verification to prevent a validation/connect DNS race.
- Do not allow redirects to bypass transport or network policy.
- Encrypt destination credentials and client private keys using Gitea's secret storage helper. Never return secret material from read APIs or include it in errors, health checks, or audit metadata.
- Apply bounded connect, handshake, response, and write timeouts. Limit batch size so one oversized event cannot hold a worker indefinitely; split batches while keeping each event's delivery status recoverable.

# Contract: Stream Delivery

**Feature**: `001-audit-log-streaming` | **Date**: 2026-12-24

Describes what a receiver of Gitea audit streams must accept. Applies to the site destination and to each organization destination (FR-017, FR-018).

## Common rules

- Transport is always TLS. Plaintext endpoints are rejected at configuration and at delivery (FR-023).
- Addresses must pass the instance's outbound network policy at save time and at each delivery (FR-025).
- Delivery is at least once. Each event carries its `id`, so a receiver can drop duplicates (FR-021).
- Order follows `sequence`. Receivers should not rely on it for correctness.
- A failed delivery is retried with increasing waits for up to 24 hours. Gitea never drops an event from a stream because the receiver was down (FR-020).
- Batches hold up to 500 events or 5 seconds of accumulation, whichever comes first (spec assumptions).

## HTTPS destination

```text
POST <address>
Content-Type: application/x-ndjson; charset=utf-8
Authorization: <credential>        (only when a credential is saved)
User-Agent: Gitea/<version>        (no instance name or contact details)
<body: one event record per line, see event-record.md>
```

| Response | Gitea behavior |
|---|---|
| 2xx | Batch delivered; cursor advances |
| 3xx | Not followed. Treated as an error (redirects can leave the egress policy) |
| 429, 5xx, timeout, connection error | Retried with backoff |
| other 4xx | Retried with backoff and shown in status as `last_error` |

Requests time out after 30 seconds. The receiver should respond after it has stored the whole batch.

## Syslog destination (RFC 5424 over TLS)

Each event is one syslog message with octet-counting framing (RFC 6587): `<length> <message>`, written to a TLS connection.

```text
<110>1 <TIMESTAMP> <HOSTNAME> gitea - <MSGID> - <MSG>
```

| Part | Value |
|---|---|
| PRI | `110`: facility 13 (log audit), severity 6 (informational) |
| VERSION | `1` |
| TIMESTAMP | Event time, RFC 3339 with milliseconds |
| HOSTNAME | The instance's configured domain, or `-` if empty |
| APP-NAME | `gitea` |
| PROCID | `-` |
| MSGID | The catalog action |
| STRUCTURED-DATA | `-`. No private enterprise number is used until one is registered for Gitea |
| MSG | The event record as one JSON line, the same as the HTTPS body line (FR-022) |

The 2048-byte limit is not enforced by Gitea. Long messages are sent whole. **Confirm** with the receiver team whether they need a size cap.

## Health probe

Every 5 minutes, Gitea opens a TLS connection to the destination and, for HTTPS, sends `HEAD` with no body. A failure sets `last_error` and `last_probe_unix`. The probe never sends audit events (SC-008).

## Status shown to admins

| Field | Meaning |
|---|---|
| Last successful delivery | Time of the last 2xx or accepted syslog write (FR-026) |
| Undelivered events | Count of events with a sequence above the cursor (FR-026) |
| Last error | Last delivery or probe error, with credentials removed |
| Stalled | Set after 24 hours without success; retries stop until re-enabled |

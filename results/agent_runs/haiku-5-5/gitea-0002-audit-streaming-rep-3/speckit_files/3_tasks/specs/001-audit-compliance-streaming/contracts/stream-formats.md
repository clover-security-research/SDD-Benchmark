# Contract: Stream Formats

Receivers consume events exactly as the export defines them, so one parser serves exports and streams (spec FR-021). Event fields are those in [admin-api.md](admin-api.md) "Event shape".

## HTTPS destination

- Transport: HTTPS only (FR-020). Destination address must pass the egress policy (FR-027).
- Request: `POST <address>` with `Content-Type: application/x-ndjson`. Body is one Event JSON object per line, ordered by event ID within the destination (FR-023). Batches are flushed when full or at least every 30 seconds (spec Assumptions).
- Authentication: when a shared secret is configured, it is sent in the configured request header (FR-022). The header name is part of the destination configuration; the value is never echoed back.
- Acknowledgement: any 2xx response acknowledges the whole batch. The cursor advances only after acknowledgement (FR-024).
- Failure: timeouts, connection errors, 408, 429 and 5xx are retried with exponential backoff. Other 4xx responses are also treated as failures and retried so that a misconfigured receiver is visible in the health view and recovers without loss (FR-025 keeps events for up to 7 days).
- Deduplication: receivers deduplicate on `id` (FR-024). A batch may repeat after a crash before acknowledgement.

## Syslog destination

- Transport: TLS over TCP only. Plain TCP and UDP are not supported (FR-020). An optional client certificate may be configured (spec Assumptions).
- Framing: RFC 6587 octet counting (`<length> <message>`).
- Message format: RFC 5424 (FR-021):

```text
<PRI>1 <TIMESTAMP> <HOSTNAME> gitea - <ACTION> [audit@0 id="<EVENT_ID>" origin="<ORIGIN>" scope="<SCOPE_TYPE>/<SCOPE_ID>"] <NDJSON_EVENT>
```

- `PRI` is facility `authpriv` (10) and severity `info` (6), i.e. `<86>`.
- `TIMESTAMP` is the event time in RFC 3339 with timezone.
- `HOSTNAME` is the instance host taken from `[server] ROOT_URL` (`setting.AppDomain`).
- `APP-NAME` is `gitea`; `PROCID` is `-`; `MSGID` is the action name.
- `STRUCTURED-DATA` carries the event ID and scope so receivers can filter without parsing the body. Values are escaped per RFC 5424 section 6.3.3.
- `MSG` is the event as a single-line JSON object (the NDJSON line without the trailing newline). Newlines are not allowed inside `MSG`; the JSON encoder guarantees this.

Acknowledgement for syslog is a successful TLS write; syslog has no application-level ack, so delivery is at-least-once within the TLS session as far as the TCP stack reports. Reconnect and retry follow the same backoff as HTTPS.

## Redaction

Both formats carry only redacted content: values of sensitive fields are `***` (FR-008), and destination credentials never appear in any stream body or header log line (FR-022).

## Health

Each destination reports `status`, `last_success` and `failing_since` through the admin API (FR-026). The health probe runs every 5 minutes and sends no event data; it checks reachability, TLS handshake, and egress policy.

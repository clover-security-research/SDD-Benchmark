# Collector contract

An active site subscription receives each committed event. An active organization subscription receives only events with its recorded organization ID. Fan-out uses the safe scope-specific event projection selected at commit, including on repository transfers. An outbox row binds each copy to its destination and receiver revision in the event transaction. Retries use the original event ID. Keep pending redacted payloads independent of the retention table.

## Receiver configuration and validation

Accept an absolute HTTPS URL or a TLS syslog host and TCP port (default 6514). Reject URL credentials, fragments and query strings. HTTPS supports a write-only bearer credential stored encrypted and bound to the configured receiver. Both transports verify the certificate chain and the configured hostname against the operator's trust roots. Reject redirects, including same-host redirects. Ignore receiver response bodies in diagnostics.

Use `modules/egress.NewSecurityPolicy("audit")` for both scopes. Normalize the actual port before checking the host and resolved addresses at save and probe. Require successful resolution. For every attempt, refresh the policy and repeat resolution checks, then use its `NewDialContext` for the actual TCP connection. For HTTPS, install this dialer on a direct transport. For syslog, complete TLS on the checked socket. Refuse connections requiring a configured proxy because remote resolution prevents enforcing the final address check. Use fresh connections per batch or probe so policy changes take effect on the next attempt. Surface a safe failure category such as policy denied, TLS trust failure or timeout.

## Wire formats

| Transport | Request and framing | Success |
| --- | --- | --- |
| HTTPS | POST with `Content-Type: application/x-ndjson`. UTF-8 compact JSON, one event per line, including a final LF. Encode quotes and controls with the JSON encoder. | Receiver returns 2xx after accepting the entire batch. Other statuses or connection errors leave the batch pending. A receiver that partially persists a batch must deduplicate by event ID. |
| Syslog over TLS | Send one RFC 5424 message per event with fixed safe header fields, event UTC timestamp and compact event JSON in MSG. Prefix each complete message with its decimal byte length and one space. Multiple frames may share one TLS connection. | Record transport success after writing all complete frames. Retry an interrupted batch. RFC 5425 supplies no durable receiver acknowledgment, so collector reconciliation uses event IDs. |

Probe every five minutes and on an authorized test request. An HTTPS probe uses an authenticated empty NDJSON POST, accepted with 2xx and zero events. A syslog probe completes a verified TLS handshake and closes. Track probe state separately from last successful event delivery. Bound connect, TLS, write and response time. [RFC 5424](https://www.rfc-editor.org/rfc/rfc5424) and [RFC 5425](https://www.rfc-editor.org/rfc/rfc5425).

## Backlog and health

Wake workers promptly on commit and scan for due work at least every ten seconds. Lease bounded batches per destination in the database. Advance on success only if the worker still holds the lease. On failure release for retry with capped exponential backoff and jitter. An expired lease is reclaimable after a restart. Separate destination leases allow healthy streams to progress during an outage. Expose pending count, last success, last probe, consecutive failures and classified reason only to the authorized scope. Count delivery attempts separately from successful events.

Pause and drain before replacing or deleting a receiver. A pause stops new subscriptions while existing rows remain bound to their original receiver and drain under its credential and policy. Permit explicit credential rotation for that same receiver. Reject replacement or deletion while deliveries remain outstanding. An administrator can restore connectivity and resume delivery without redirecting prior evidence to a different receiver.

GitHub's enterprise streaming documents periodic health checks and possible duplicates. GitLab documents organization-like group scope and deduplication by event ID. These precedents inform the health and retry behavior above. [GitHub audit streaming](https://docs.github.com/en/enterprise-cloud@latest/admin/monitoring-activity-in-your-enterprise/reviewing-audit-logs-for-your-enterprise/streaming-the-audit-log-for-your-enterprise) and [GitLab group audit streaming](https://docs.gitlab.com/user/compliance/audit_event_streaming/).

## Event projection

Use the same versioned JSON projection for exports and both transports. The following illustrates a successful organization event. IDs identify objects at event time. Unavailable IP and initiator are omitted. Use registered action names from the catalog.

```json
{"schema_version":1,"id":431,"time":"2026-12-25T12:00:00Z","org_id":17,"actor":{"type":"user","id":52},"credential":{"type":"access-token","id":38},"origin":"api","action":"repository:visibility:update","target":{"type":"repository","id":93},"outcome":"success","changes":{"visibility":{"before":"public","after":"private"}},"summary":"Changed repository visibility"}
```

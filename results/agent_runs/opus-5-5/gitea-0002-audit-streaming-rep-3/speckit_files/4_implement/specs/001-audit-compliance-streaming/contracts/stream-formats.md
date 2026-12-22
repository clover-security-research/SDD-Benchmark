# Contract: Stream and export formats

## NDJSON (HTTPS destinations and exports)

- One `AuditEvent` object ([rest-api.md](rest-api.md#shared-types)) per line, encoded with `modules/json`, terminated by `\n`. JSON string escaping guarantees that no value contains a raw newline (FR-050).
- `Content-Type: application/x-ndjson; charset=utf-8`.
- **HTTPS delivery**: `POST <url>` with a batch of up to `STREAM_BATCH_SIZE` lines in ascending `seq`. Headers: `User-Agent: Gitea-Audit/<version>`, plus the configured auth header (`Authorization: Bearer <token>` or `<custom name>: <value>`), plus `X-Gitea-Audit-Batch: <first_seq>-<last_seq>`.
- **Success**: any 2xx. Anything else, a timeout or a TLS failure means retry with backoff. The response body is not read.
- **Health probe**: `POST` with an empty body. 2xx/4xx-auth classify the destination as healthy or `rejected`.
- **Dedup**: receivers dedupe on `id`. Retries resend identical lines.
- Checkpoint events (`action = system:audit:checkpoint`) appear in every stream and every export (R3).

## RFC 5424 over TLS (syslog destinations)

URL form `syslog+tls://host:port` (6514 is the default). Each event becomes one message, framed with octet counting (`<len> <message>`, RFC 5425/6587). Example:

```text
<133>1 2026-11-26T10:00:00Z gitea.example.com gitea - repository:visibility:update [gitea@32473 id="1234" seq="1200" action="repository:visibility:update" actor="ravi" actor_type="access_token" scope="repository:9" origin="api" ip="203.0.113.7" sa="false"] {"id":1234,...}
```

- PRI = facility local0 (16) × 8 + severity notice (5) = 133.
- HOSTNAME = the host of `setting.Domain`, ASCII-printable, at most 255 characters, otherwise `-`. APP-NAME = `gitea`. PROCID = `-`. MSGID = action (ASCII-printable, at most 32 characters, otherwise truncated).
- SD-PARAM values escape `"`, `\` and `]` with a backslash (RFC 5424 §6.3.3). Control characters (< 0x20, 0x7F) are written as `\uXXXX`. SD-NAMEs are fixed by Gitea, never user-controlled (FR-051).
- MSG is the NDJSON object (UTF-8, no BOM). Octet counting makes embedded newlines harmless.
- The TLS dial goes through the egress-policy dialer. Minimum TLS 1.2. Certificates are verified against system roots, plus the CA bundle for instance destinations only.

## Export trailer

None. The checkpoint events themselves are the anchor lines. The export response carries `X-Total-Count`, and `Content-Disposition: attachment; filename="gitea-audit-log-<UTC>.jsonl"` as today.

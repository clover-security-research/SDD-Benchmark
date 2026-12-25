# Contract: Stream and Export Formats

## NDJSON (export, query-by-line, HTTPS streaming)
One JSON object per line (`\n`), UTF-8, shape as the Event object in [audit-api.md](audit-api.md). Newlines and control characters in values are JSON-escaped; invalid UTF-8 replaced; strings truncated (1024 runes per value).

HTTPS delivery: `POST <url>`, `Content-Type: application/x-ndjson`, body is a batch (≤ `BATCH_SIZE` events, ordered by `seq`), headers `X-Gitea-Audit-First-Seq`, `X-Gitea-Audit-Last-Seq`, auth per destination (`Authorization: Bearer …`, a custom header, or mTLS). Success is any 2xx. No redirects followed. Receivers deduplicate on `seq` (at-least-once).

## RFC 5424 syslog (TLS only)
```
<PRI>1 TIMESTAMP HOSTNAME gitea - ACTION [audit@32473 seq="1042" actor="user2" outcome="success" org="3" ip="203.0.113.9" hash="…"] MSG
```
- PRI = facility 13 (log audit) × 8 + severity (6 info, 4 warning for denied/failed).
- Framing: RFC 6587 octet counting (`LEN SP MSG`), so newlines in values cannot split frames.
- SD-PARAM values escape `"`, `\`, `]`; MSG is the JSON context, newline-free.
- Transport: `tls://host:port`, TLS ≥ 1.2, verified server certificate.

# Contract: Stream Formats

## ndjson_https
`POST <url>`, `Content-Type: application/x-ndjson`, TLS verified, optional `Authorization`/custom headers from the credential, no redirect following. Body: one redacted event JSON per line (control chars escaped). Headers: `X-Gitea-Audit-Batch-Id`, `X-Gitea-Audit-Chain-Head` (when chain on). 2xx = delivered; other/timeouts = retry with exponential backoff, order preserved per destination. Receivers dedupe by event `id` (at-least-once).

## syslog_tls (RFC 5424 over TLS, octet-counted framing)
`<PRI>1 TIMESTAMP HOSTNAME gitea - MSGID [audit@gitea id="…" actor="…" scope="…" action="…"] {json}`
- SD-PARAM values escape `\`, `"`, `]`; all header fields restricted to printable ASCII; MSG is single-line JSON.
- Frame = `<length> <message>` so values cannot forge records.

## Health probe
Periodic empty-batch/connect probe through the same egress policy; result stored on the destination (`healthy|failing`, redacted error).

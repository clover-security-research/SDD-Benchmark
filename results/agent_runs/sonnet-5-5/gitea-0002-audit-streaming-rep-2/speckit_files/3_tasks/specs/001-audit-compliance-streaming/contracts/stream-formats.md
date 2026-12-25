# Stream Formats

## HTTPS (NDJSON)
`POST <url>`, `Content-Type: application/x-ndjson`, body = N events, one JSON object per line (same shape as API event JSON, values redacted before storage). Optional configured header (`Authorization: Bearer …` or custom) added at send time only. 2xx = ack; others retried with exponential backoff (cap 5 min). Redirects re-validated against the egress policy; non-TLS targets refused.

## TLS syslog (RFC 5424, octet-counted per RFC 6587)
`<PRI>1 TIMESTAMP HOSTNAME gitea - AUDIT [audit@gitea seq="…" hash="…" actor="…" action="…" scope="…"] MSG`
- PARAM-VALUEs escape `\`, `"`, `]`; header tokens restricted to printable ASCII without spaces.
- MSG = single-line event JSON (newlines/control chars already escaped).
- Framing by byte length, so content cannot split or forge a message.

## Delivery semantics
At-least-once, in `seq` order per destination, cursor persisted after ack; duplicates identifiable by `seq`+`hash`. Site destinations get every event; org destinations only events whose `scope_org_id` equals their org.

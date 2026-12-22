# Contract: Stream Wire Formats

Both formats carry the same `AuditEvent` object defined in [api.md](api.md#auditevent-shared-by-api-export-and-https-stream). Delivery is at-least-once and ordered by `seq` per destination. Receivers de-duplicate on `id` (or `seq`).

## HTTPS (NDJSON batches)

```http
POST <endpoint> HTTP/1.1
Content-Type: application/x-ndjson
User-Agent: Gitea-Audit/<version>
<auth_header>: <auth_secret>          (only if configured)

{"id":1234,"seq":987,...}\n
{"id":1235,"seq":988,...}\n
```

- A batch holds at most 500 events or 1 MiB. Every line is a complete JSON object followed by `\n`. JSON encoding escapes control characters, quotes and U+2028/U+2029, so a value can never end a line (FR-040).
- `2xx` means the whole batch is accepted and the cursor advances.
- Any other status, timeout, TLS error, redirect (`3xx`) or policy block means the batch is retried with exponential back-off (1 s up to 5 min). Redirects are never followed.
- The response body is read up to 64 KiB and discarded.

## Syslog over TLS (RFC 5424 + RFC 5425)

Endpoint: `syslog+tls://host[:6514]`. The certificate is always verified against system roots.

Framing is octet-counting: `MSG-LEN SP SYSLOG-MSG`. A message per event:

```text
<133>1 2026-11-29T16:15:17Z gitea.example.com gitea - organization:team:member:add [gitea-audit@32473 id="1234" seq="987" hash="…" actor="ravi" actor_id="2" scope_type="organization" scope_id="3" origin="api" ip="203.0.113.7"] {"id":1234,...}
```

- PRI is `local0.notice` (133). HOSTNAME is the host of `AppURL`. APP-NAME is `gitea`. PROCID is `-`. MSGID is the action (ASCII, at most 32 characters, already constrained by action IDs).
- In SD-PARAM values, `"`, `\` and `]` are escaped with a backslash (RFC 5424 §6.3.3). CR, LF, NUL and other control characters are replaced with `\uXXXX` text.
- MSG is the compact JSON event, so it is single-line by construction.
- A write error means the connection is closed and the batch retried from the cursor.

## Checkpoints (FR-025)

Every event carries `seq`, `prev_hash` and `hash`. These system events act as explicit checkpoints and are delivered to every **site** destination:

| Action | When | Metadata |
|---|---|---|
| `audit:chain:checkpoint` | Hourly, if the head moved | `head_seq`, `head_hash` |
| `audit:retention:purge` | Each purge | `count`, `from_time`, `to_time`, `anchors` (`[{from_seq,to_seq,hash}]`) |
| `audit:compliance:enable` / `disable` | Mode change at startup | `genesis_hash` (enable) |

Truncation check for auditors: the largest `seq` received by the SIEM must be less than or equal to the store's `chain_head.seq`, and the hashes must match for any common seq.

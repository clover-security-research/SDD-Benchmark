# Contract: Stream delivery formats

Delivery is at-least-once and in `seq` order for each destination. Receivers de-duplicate on `id`. Every record is an `AuditEvent` exactly as defined in [api.md](api.md), after redaction (FR-032).

## HTTPS (NDJSON batches)

```http
POST <destination url>
Content-Type: application/x-ndjson; charset=utf-8
User-Agent: Gitea-Audit-Stream/<version>
Idempotency-Key: <first id>-<last id>
<auth_header_name>: <auth_value>          (optional)

{"id":101,"seq":98,...}\n
{"id":102,"seq":99,...}\n
```

- A batch holds at most 500 events or `1024 * 1024` bytes. One oversized event is still sent alone, because event size is bounded by truncation (research R5).
- **Success**: any `2xx`. The cursor advances to the last `seq` scanned.
- **Failure**: any other status, a `3xx` (redirects aren't followed), a timeout (30 s), a TLS failure or a policy denial. The same batch is retried with exponential backoff (1 s up to 5 min). Later events are never skipped.
- The response body is read up to `1024` bytes for the site-admin error text, then discarded. It's never shown at org level.

## TLS syslog (RFC 5424 over RFC 5425)

- **Transport**: TCP + TLS 1.2+. The server certificate is verified against system roots, or the per-destination CA. An optional client certificate is used for mTLS. The default port is `6514`.
- **Framing** (RFC 5425 octet counting): `MSG-LEN SP SYSLOG-MSG`.
- **Message**:

```text
<PRI>1 TIMESTAMP HOSTNAME APP-NAME PROCID MSGID [gitea@32473 id="<id>" seq="<seq>" action="<action>" actor="<actor name>" scope="<scope type>/<scope id>"] BOM<event NDJSON line without trailing LF>
```

| Field | Value |
|---|---|
| PRI | facility `auth` (4) × 8 + severity `notice` (5) = `37`; checkpoint events use `info` = `38` |
| TIMESTAMP | event time, RFC 3339 UTC, second precision |
| HOSTNAME | `setting.Domain`, sanitized to PRINTUSASCII, ≤255 |
| APP-NAME | `gitea` |
| PROCID | `-` |
| MSGID | `audit`, or `checkpoint` for `system:audit:checkpoint` |
| SD-ID | `gitea@32473` (32473 is the IANA example PEN reserved for documentation). It can be overridden with `[audit] SYSLOG_SD_ID`. |

Escaping:

- SD-PARAM values escape `"`, `\` and `]` with a backslash.
- Values are UTF-8 and are truncated to 255 bytes on a rune boundary.
- MSG is the same JSON as the HTTPS record, so all user-controlled text appears JSON-escaped. It can't contain raw CR or LF.
- Octet-counting means even a malformed value can't split a frame.

Each syslog frame is acknowledged once the TLS write succeeds. Syslog has no application-level acknowledgement, so the cursor advances after a successful write and flush of each batch. A broken connection resends from the cursor. This is at-least-once delivery.

## Checkpoint records

Checkpoints are ordinary events, sent only to instance destinations:

```json
{"id":5001,"seq":4990,"action":"system:audit:checkpoint","actor":{"type":"user","name":"System","kind":"system"},
 "scope":{"type":"system"},"metadata":{"checkpoint_seq":4989,"checkpoint_hash":"…"},"chain_hash":"…","prev_hash":"…", …}
```

A SIEM export of these records, as NDJSON (one record per line, other events allowed and ignored), is the input to `gitea admin audit verify --checkpoints`.

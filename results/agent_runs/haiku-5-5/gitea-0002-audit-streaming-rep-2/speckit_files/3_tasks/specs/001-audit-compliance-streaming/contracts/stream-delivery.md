# Contract: Stream delivery to SIEM destinations

This is the wire contract between Gitea and a receiving SIEM. Receivers depend on it, so changes are breaking. Event fields follow `contracts/audit-query.md`.

## Destinations

| Type | Transport | Framing | Credential |
|---|---|---|---|
| `https` | HTTPS `POST` (TLS required) | JSON array per request | Optional header set by the admin |
| `tls_syslog` | TCP with TLS | RFC 5425 octet-counted frames, one RFC 5424 message per event | None |

Plain `http://` and plain TCP syslog are refused on save with a reason (FR-011).

## HTTPS batch

Request:

```http
POST <destination address> HTTP/1.1
Content-Type: application/json
User-Agent: Gitea-Audit-Stream
<credential header>: <secret>      # only when a credential is set
X-Gitea-Audit-Batch: <batch id>    # unique per request, for receiver-side logging
```

Body: a JSON array of events, oldest first, in id order. Batch size is at most 100 events, sent after 5 s when fewer have accumulated.

```json
[
  { "id": 101, "action": "…", "time": "2026-12-24T10:00:00Z", "…": "…" },
  { "id": 102, "action": "…", "time": "2026-12-24T10:00:01Z", "…": "…" }
]
```

Response handling:

| Response | Meaning | Gitea action |
|---|---|---|
| `2xx` | Accepted | Advance the cursor; mark success; set health `healthy`. |
| `408`, `425`, `429`, `5xx`, network error, timeout | Transient | Retry the batch with backoff (1 s doubling, 1 h cap). Health `unhealthy` with `last_error`. |
| Other `4xx` | Permanent rejection | Split the batch in halves until one event is isolated, then park it (research.md section 5). |
| Redirect | Not followed | Treated as permanent (`3xx`). |

Timeout per request is 10 s. Redirects are not followed.

## RFC 5424 syslog message

One message per event, framed per RFC 5425 (`<length> <message>`):

```text
<PRI>1 <TIMESTAMP> <HOSTNAME> gitea <PROCID> <MSGID> [gitea@32473 id="101" action="…" organization_id="9" origin="ui"] <MSG>
```

Field mapping:

| Syslog field | Value |
|---|---|
| `PRI` | Facility `13` (log audit), severity `6` (informational). |
| `TIMESTAMP` | The event `time` in RFC 3339 with UTC. |
| `HOSTNAME` | The instance's configured app URL host, or `-` when unset. |
| `APP-NAME` | `gitea` |
| `PROCID` | `-` |
| `MSGID` | The event action name. |
| `SD-ID` `gitea@<PEN>` | Structured data: `id`, `action`, `organization_id` (when non-zero), `origin`. The id is always present for deduplication (FR-015). `<PEN>` is Gitea's IANA Private Enterprise Number, which must be registered before release; `32473` in RFC 5424 is the documentation example and must not ship. |
| `MSG` | The rendered event message, UTF-8. Metadata is not repeated here; the full event is in the HTTPS form. |

Syslog cannot carry a credential, so no credential is sent (research.md section 7).

## Ordering and delivery guarantees

- Events are sent in ascending id order per destination (FR-015 and Story 1.3 "in the order it occurred").
- Delivery is at least once. A receiver deduplicates on the event `id` (FR-015).
- A destination receives only events recorded after it was created (FR-017) and only events in its scope: the site destination receives every event, an organization destination receives events with `organization_id` equal to its organization (FR-016).
- A late-committing event may be delayed up to 30 s before its id is skipped (research.md section 4). Receivers must not assume contiguous ids.

## Health

- A periodic check runs every 5 minutes per enabled destination (FR-014).
- The check opens a connection (TLS handshake for both types) and, for HTTPS, sends an empty `HEAD` request with the credential header. It does not send events.
- Result: `healthy` on success; `unhealthy` on failure with `last_error` (credentials removed) and the time of the last successful delivery shown in the admin UI.
- The health result is also the result of the last real batch when a batch has been sent since the check.

## Undeliverable events

- An event parked for longer than 72 hours is dropped from the retry list and counted in `undeliverable_count` (Assumptions "Retry window", Edge Cases).
- An event that is purged by retention before delivery is counted as lost. The count is shown in the destination's status (Edge Cases, retention outage).

## Security

- Destination addresses are checked against the outbound policy on save and on every connection (FR-018).
- TLS certificates are verified. There is no option to skip verification.
- The credential is never logged, never returned by the API or UI, and never sent to a destination other than the one it was saved for.

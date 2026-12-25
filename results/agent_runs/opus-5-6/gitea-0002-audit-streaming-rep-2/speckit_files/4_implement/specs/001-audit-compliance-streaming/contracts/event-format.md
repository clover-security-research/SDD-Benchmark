# Contract: Event Format

Used by the query API, exports and both stream types. Existing export keys keep their names and meaning. New keys may be added; existing ones are not renamed or removed.

## Event

```json
{
  "type": "event",
  "id": "0b8f8a52-6c0e-4c53-9a0e-3f8f3a5d7f10",
  "time": "2027-02-01T09:30:12.345Z",
  "action": "repository:visibility:update",
  "outcome": "success",
  "actor": {"type": "user", "id": 7, "name": "dana"},
  "actor_credential": "access-token:42",
  "service_account": false,
  "impersonator": {"type": "user", "id": 1, "name": "root"},
  "scope": {"type": "repository", "id": 15, "name": "acme/billing"},
  "target": {"type": "repository", "id": 15, "name": "acme/billing"},
  "organization": {"type": "organization", "id": 3, "name": "acme"},
  "message": "Changed visibility of repository acme/billing to public.",
  "metadata": {"changes": {"visibility": {"old": "private", "new": "public"}}},
  "ip_address": "192.0.2.10",
  "origin": "api",
  "integrity": {"seq": 90211, "mac": "5b1c…", "key_id": "a1b2c3d4"}
}
```

| Key | Present |
|-----|---------|
| `id`, `outcome` | Not on events from before compliance mode |
| `actor_credential`, `impersonator`, `metadata` | When applicable |
| `organization` | When one owned the target at the time |
| `previous_organization` | Completed transfers only |
| `ip_address` | Empty when no network request was involved |
| `late` | `true` when recorded after a storage failure |
| `integrity` | **Site scope only.** Never in organization results, exports or streams |

- An unknown actor is `{"type": "user", "name": "Unknown"}`.
- `origin` is `ui`, `api`, `cli`, `git` or `system`.
- Redacted values are `***`. Shortened values end with `…[truncated]`.
- Receivers must ignore unknown keys and unknown `type` values.
- Use `id` to discard duplicates. Do not rely on delivery order after retries.

## Other records

| `type` | Where | Keys |
|--------|-------|------|
| `checkpoint` | Site stream, API, CLI | `version`, `chain_id`, `seq`, `mac`, `key_id`, `time`, `signature` |
| `probe` | Organization stream | `time` |
| `test` | Test delivery | `time` |
| `export_end` | Last line of an export | `complete`, `count` |

An export without `export_end` is incomplete.

## HTTPS delivery

```text
POST <address>
Content-Type: application/x-ndjson
User-Agent: Gitea-Audit-Stream
Authorization: <credential, if set>
```

One record per line, up to 500 events or 1 MiB.

| Response | Effect |
|----------|--------|
| 2xx | Accepted |
| 3xx | Failure. Not followed |
| 400, 413, 422 | Batch is split. A single event is skipped after 10 attempts and recorded as undeliverable |
| Anything else, or no response in 10 seconds | Whole batch is retried |

## Syslog delivery

RFC 5424 over TLS with octet-counted framing.

```text
<134>1 2027-02-01T09:30:12.345Z gitea.example.com gitea - audit - {"type":"event",…}
```

| Field | Value |
|-------|-------|
| Priority | Facility `local0`. Severity `info`, or `warning` for outcome `failure` |
| HOSTNAME | Host of `ROOT_URL` |
| APP-NAME, MSGID | `gitea`, `audit` |
| PROCID, STRUCTURED-DATA | `-` |
| MSG | The same JSON object as over HTTPS |

Syslog has no acknowledgment. After a reconnect the last batch is sent again.

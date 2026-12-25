# Contract: Event and Stream Formats

## Event (JSON)

Used by the API, export and both stream types. Fields that exist today keep their names. The fields marked † appear only in compliance mode, so existing exports are unchanged when it is off.

```json
{
  "type": "event",
  "id": "0b0d3c1e-6c55-4a8e-9d0a-0d2f5b1f3a77",
  "action": "repository:visibility:update",
  "actor": {"type": "user", "id": 12, "name": "dana"},
  "actor_kind": "token",
  "actor_credential": "access-token:81",
  "impersonator": {"type": "user", "id": 1, "name": "root"},
  "scope": {"type": "repository", "id": 40, "name": "acme/site"},
  "target": {"type": "repository", "id": 40, "name": "acme/site"},
  "organization_id": 7,
  "message": "Changed visibility of repository acme/site to public.",
  "metadata": {"visibility": {"old": "private", "new": "public"}},
  "time": "2026-12-24T10:15:00Z",
  "ip_address": "203.0.113.9",
  "origin": "api",
  "integrity": {"seq": 91822, "mac": "9f2c…"}
}
```

| Field | Notes |
|---|---|
| `type` † | `event` or `checkpoint` |
| `id` † | Use to discard duplicates |
| `actor_kind` †, `target` † | See [data-model.md](../data-model.md) |
| `organization_id` †, `previous_organization_id` † | Omitted when there is none. An organization owner sees only their own organization's ID |
| `integrity` † | Omitted for events that predate verification |
| `impersonator`, `metadata`, `actor_credential` | Omitted when empty |

New fields may be added; consumers must ignore unknown ones. Output is redacted with the current rules, so a value can be hidden in a later export of the same event.

**Encoding**: One object per line, UTF-8. Control characters (C0, DEL, C1), U+2028, U+2029 and bidirectional controls are escaped as `\uXXXX`, and invalid UTF-8 is replaced. A value therefore cannot start a new line or field.

## Checkpoint (JSON)

Sent only to site destinations, at least hourly.

```json
{"type":"checkpoint","version":1,"instance":"https://git.example.com/","seq":91900,"head_mac":"77ab…","time":"2026-12-24T11:00:00Z","mac":"c01d…"}
```

`mac` authenticates the other fields with the integrity key. Paste the whole object into the verification form or pass it to the CLI.

## HTTPS

```http
POST <path of the configured address>
Content-Type: application/x-ndjson; charset=utf-8
User-Agent: Gitea/<version>
Authorization: <credential, if configured>

<record>\n<record>\n…
```

- Up to 500 records or 1 MiB per request, whichever comes first. A single larger record is sent alone.
- Any 2xx status confirms the whole batch. Anything else, including a redirect, repeats the whole batch later.
- On 413 the batch is halved for the next attempt.
- Timeout: 30 seconds.
- A test sends one `{"type":"test", …}` record. A probe does the same when no event was delivered during the last 24 hours.

## Syslog over TLS

RFC 5424 messages in RFC 5425 octet-counted frames, TLS 1.2 or later, default port 6514.

```text
<length> <109>1 2026-12-24T10:15:00Z git.example.com gitea - EVENT - BOM{"type":"event",…}
```

| Part | Value |
|---|---|
| PRI | Facility 13 (log audit), severity 5: `109` |
| HOSTNAME | Host of `ROOT_URL` |
| APP-NAME, PROCID | `gitea`, `-` |
| MSGID | `EVENT`, `CHECKPOINT` or `TEST` |
| STRUCTURED-DATA | `-` |
| MSG | UTF-8 byte order mark, then the JSON object |

A message above 8,192 octets, the size RFC 5425 recommends receivers support, has its largest metadata values shortened with the truncation marker until it fits.

The sender closes TLS after each batch and waits up to 30 seconds for the receiver to close. Without that, the batch is sent again.

## Delivery guarantees

- At least once per destination, in `integrity.seq` order. Repeats are possible; the final event for a paused or removed destination can arrive out of order.
- Organization destinations receive only that organization's events, so gaps in `seq` are normal there.

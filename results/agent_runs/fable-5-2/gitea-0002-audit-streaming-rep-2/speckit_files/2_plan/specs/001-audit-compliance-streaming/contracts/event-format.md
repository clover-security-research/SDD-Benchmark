# Contract: Event format

**Feature**: `001-audit-compliance-streaming`

One serializer produces the event for the API, the export, HTTPS and syslog destinations and the integrity value, so an event reads the same everywhere (FR-042).

## Event object

```json
{
  "id": "5f2c9a0e6b7d4c1e9a3b8d2f4e6a1c07",
  "seq": 98110,
  "time": "2026-12-25T10:15:42Z",
  "action": "repository:visibility:update",
  "actor": { "type": "user", "id": 7, "name": "ravi" },
  "actor_kind": "token",
  "actor_credential": "access-token:31",
  "service_account": false,
  "impersonator": { "type": "user", "id": 1, "name": "sofia" },
  "target": { "type": "repository", "id": 44, "name": "acme/payments" },
  "owner_id": 12,
  "origin": "api",
  "ip_address": "203.0.113.9",
  "message": "Changed visibility of repository acme/payments from private to public.",
  "context": { "old_visibility": "private", "new_visibility": "public" },
  "truncated": false,
  "integrity": { "prev": "9b1f…", "hash": "c47a…" }
}
```

| Field | Notes |
|-------|-------|
| `id` | Stable identifier for de-duplication. `legacy-<seq>` for events recorded before compliance mode |
| `seq` | Position in the recording order |
| `time` | UTC, second precision |
| `actor_kind` | `user`, `token`, `runner`, `system` |
| `actor_credential` | Identifier of the credential, never its value; omitted when none |
| `impersonator` | Omitted when nobody acted on the actor's behalf |
| `target` | `type` is `system`, `user`, `organization` or `repository` |
| `owner_id` | Organization or user that owned the target at event time; 0 for instance events |
| `context` | What changed, after redaction; redacted values are the string `***`; omitted when empty |
| `integrity` | Omitted for events recorded without the chain |

Field names are stable. New fields may be added; receivers must ignore unknown fields.

## Encoding rules (FR-040, FR-041)

- **JSON line**: the object is serialised as UTF-8 JSON on a single line and terminated by one `\n`. Control characters inside strings, including line breaks, are escaped by the JSON encoding, so a value can neither end a record nor start another. Invalid UTF-8 in a value is replaced with U+FFFD before storage.
- **API list**: a JSON array of the same objects.
- **HTTPS destination**: `POST` to the address; `Content-Type: application/x-ndjson`; body = up to 100 JSON lines in `seq` order; `Authorization: <credential>` when one is configured; `User-Agent: Gitea`. Any `2xx` confirms the batch. Anything else, including `3xx`, is a failure and the batch is sent again later.
- **Syslog destination**: one RFC 5424 message per event over TLS with RFC 5425 octet-counting framing (`<length> <message>`):

  ```text
  <110>1 2026-12-25T10:15:42Z git.example.com gitea - repository:visibility:update - {"id":"5f2c…", …}
  ```

  `PRI` 110 = facility 13 (log audit), severity 6 (informational). `HOSTNAME` is the instance domain, `APP-NAME` is `gitea`, `MSGID` is the action, structured data is `-`, `MSG` is the JSON line without the trailing newline. Framing by length makes the message boundary independent of its content.

## Integrity value (FR-035, FR-037)

```text
hash = lowercase hex( SHA-256( prev || canonical ) )
```

- `prev` is the ASCII hex `integrity.prev` (empty for the very first chained event).
- `canonical` is the event object **without** the `integrity` member, serialised as UTF-8 JSON with object keys sorted by code point at every level, no whitespace between tokens, strings escaped minimally (`"`, `\`, and control characters below U+0020 as `\u00XX`), and numbers as integers. Context values that are not integers, booleans, strings, arrays, objects or null are stored as strings.

To verify a copy held outside the instance: order events by `seq`; for each event recompute `hash` from its own content and `integrity.prev`; check that `integrity.prev` equals the `hash` of the previous event received. A mismatch that coincides with a `system:audit:retention:purge` event's reported range is a sanctioned purge; a `system:audit:integrity:resume` event declares a range without coverage.

## Redaction guarantees visible in the format (FR-008, FR-009)

- A `context` key containing a sensitive term in any letter case, at any depth, has the value `***`.
- Credential-shaped substrings in any string of `context` and in `message` are replaced by `***`; the rest of the string is kept.
- Redaction is applied before storage; no interface returns an unredacted event.

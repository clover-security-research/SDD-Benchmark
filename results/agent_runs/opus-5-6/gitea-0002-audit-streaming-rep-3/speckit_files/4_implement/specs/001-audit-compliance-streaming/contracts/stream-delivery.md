# Contract: Stream Delivery

## Guarantees

- At least once. Remove duplicates by `id`.
- Normally in order. A repeated batch can arrive after later events have been seen.
- Undelivered events are kept until delivered or removed by retention. Removals are counted on the destination and in the cleanup event.
- An instance destination receives every event. An organization destination receives only events whose `organization` or `related_organization` is that organization, without `sequence` and `mac`.

## HTTPS

```http
POST <configured path> HTTP/1.1
Content-Type: application/x-ndjson
User-Agent: Gitea-Audit
<configured header>: <configured value>

{"id":"…","action":"…",…}
{"id":"…","action":"…",…}
```

- Up to 500 events or 1 MiB per request; a single larger event is sent alone.
- Any 2xx status accepts the whole batch. Everything else, including redirects, is a failure and the batch is sent again.
- 413 halves the batch size.
- The response must arrive within 30 seconds. Its body is ignored.
- Server certificates are always verified. A client certificate is presented if configured.

## Syslog over TLS

RFC 5424 messages with RFC 5425 octet-counting framing.

```text
<LENGTH> <109>1 2026-12-25T10:15:00Z git.example.com gitea - audit - {"id":"…",…}
```

- Facility 13 (log audit), severity 5 (notice).
- The host name is the one in `ROOT_URL`. MSGID is always `audit`. Structured data is empty.
- The message is ASCII-only JSON; other characters are written as `\uXXXX`.
- Syslog cannot confirm receipt. Gitea closes each batch's connection cleanly and resends if the connection reports an error. Use HTTPS where confirmed delivery matters.

## Retry and health

- Delays grow from 5 seconds to 5 minutes and continue without limit.
- A destination without recent deliveries is probed every 5 minutes with a TLS connection that sends no credentials.
- After 1 hour of failure its managers are notified once: site admins for instance destinations, organization owners for organization ones.

## Special events

| Action | Sent when |
|---|---|
| `system:audit:checkpoint` | Hourly while events occur, to instance destinations. `metadata` has `sequence` and `mac`. Keep it for verification. |
| `audit:stream:test` | The **Test** button is used. It is not stored in the log. |
| `…:audit:stream:update`, `…:disable`, `…:remove` | Sent to the previous configuration before it is dropped. |

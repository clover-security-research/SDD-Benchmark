# Contract: Recording and replay

## Chunk stream (subresource `recording`)

`GET .../workloadaccessrequests/<name>/recording` returns the list of sessions: `{id, index, user, verb, target, startTime, endTime, chunks, bytes}`.
`GET ...recording?session=<id>` streams chunks in sequence order, as `application/x-ndjson`, one JSON object per line:

```text
{"v":1,"session":"<id>","verb":"exec","start":"<RFC3339>"}          # header (first line)
[<offset_ms>, "i"|"o"|"e"|"r", "<base64 data>"]                     # i=stdin o=stdout e=stderr r=resize(cols,rows as JSON)
{"end":"<RFC3339>","reason":"closed|expired|revoked|budget|error"}  # footer
```

Port-forward sessions have only the header, `[offset_ms, "open"|"close", {"port":N}]` entries and a footer with `bytesIn`/`bytesOut` per port; no payload.

## Guarantees

- Chunk key is `(request UID, session id, seq)`; concurrent sessions never share keys (FR-026).
- A session is admitted only after its first chunk write succeeded; later chunk failure ends the session with footer reason `error` where possible and an Event (edge case "recording store slow or full").
- Over-budget: footer reason `budget`, client sees "recording budget for this request (64 MiB compressed) is exhausted; file a new request".
- Chunks are deleted with the request (owner reference), never earlier by requester action (FR-025).

## Replay

`kubectl access replay <request> [--session <id>]` fetches the stream and writes stdout/stderr data to the terminal, sleeping for offset deltas. No `--speed` in Alpha. Authorization is the `recording` subresource only (FR-023, Story 6).

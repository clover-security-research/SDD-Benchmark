# Contract: session lifetime and recording format

## Lifetime of a recorded session

| Step | Guarantee |
|---|---|
| Before any byte is relayed | quota reserved; session entry stored on the request and counted; recording header chunk stored |
| While open | everything relayed is buffered for the recorder; buffer flushed at least every 1 s or at 256 KiB |
| Request stops covering the session (revoked, done, expired, target or verb removed, enrolment deleted) | stream closed by the API server holding it within 30 s; typical is under 2 s; the client sees a normal stream close with status message "session ended: WorkloadAccessRequest \"{name}\" {reason}" |
| API server cannot confirm request state for 20 s | stream closed, `Interrupted` |
| Flush fails for 5 s | stream closed, `RecordingFailed` |
| Per-session cap reached | stream closed, `RecordingLimit` |
| On close | trailer written; session entry gets `endTime`, `endReason`, recording totals; unused quota released |
| API server process dies | stream dies with it; controller later marks the entry `Interrupted`; recording has no trailer and `complete: false`; at most the last unflushed buffer (≤ 1 s / 256 KiB) is missing |

Changes to a request that keep a session covered do not touch its stream (FR-030).

## Recording stream (`GET …/recording?sessionID=…`)

`Content-Type: application/x-ndjson`. One JSON object per line. First line is the header, last line
of a complete recording is the trailer.

### Header

```json
{"kind":"header","version":1,"request":{"namespace":"payments","name":"inc-4711","uid":"…"},
 "sessionID":"9f2c…","verb":"exec","target":{"kind":"Deployment","name":"api"},
 "pod":{"namespace":"payments","name":"api-7c9d-x2x","uid":"…"},"container":"app",
 "command":["sh"],"tty":true,
 "requester":{"username":"dana","uid":""},"approver":{"username":"lee","uid":""},
 "openedBy":"Direct","startTime":"2027-01-10T03:04:05Z"}
```

`command` is present for `exec` only.

### Events — `exec` and `attach`

```json
{"t":1532,"s":"o","d":"<base64>"}
```

| Field | Meaning |
|---|---|
| `t` | milliseconds since `startTime` |
| `s` | `i` stdin, `o` stdout, `e` stderr, `r` terminal resize |
| `d` | base64 of the bytes (for `r`: omitted; `w`, `h` give the size) |

### Events — `portforward`

```json
{"t":210,"s":"open","conn":3,"port":5432}
{"t":98110,"s":"close","conn":3,"port":5432,"bytesIn":18230,"bytesOut":992113}
```

No payload is recorded for `portforward`.

### Trailer

```json
{"kind":"trailer","endTime":"2027-01-10T03:31:40Z","endReason":"ClientClosed","bytes":48213,"events":1290}
```

Absence of a trailer means the recording is incomplete.

## Limits

| Limit | Default | Set in |
|---|---|---|
| Bytes per session (encoded size) | 4 MiB | `WorkloadAccessEnrollment.spec.recording.maxBytesPerSession` |
| Bytes per namespace | 64 MiB | `…maxBytesPerNamespace` |
| Retention after the request ends | 30 days | `…retentionDays` |

The namespace limit counts stored bytes plus one full per-session cap for each open session.

# Contract: Recording stream format

Returned by `GET …/workloadaccessrequests/{name}/recording?session=<id>` as `application/x-ndjson`:
one JSON object per line.

## Line 1: header

```json
{"version":1,"request":{"namespace":"payments","name":"inc-4821","uid":"…"},"session":"s-9x2bd",
 "accessType":"exec","user":"alice","viaCredential":false,
 "target":{"kind":"Pod","namespace":"payments","name":"api-7c9","uid":"…","container":"app"},
 "command":["sh"],"tty":true,"startTime":"2027-01-10T03:04:05Z"}
```

## Frames

`t` is milliseconds since `startTime`; `d` is base64 of the raw bytes.

| `k` | Meaning | Other fields |
|-----|---------|--------------|
| `i` | stdin | `d` |
| `o` | stdout | `d` |
| `e` | stderr | `d` |
| `r` | terminal resize | `w`, `h` |
| `c` | port-forward connection opened | `id`, `port` |
| `x` | port-forward connection closed | `id`, `port`, `in`, `out` (byte counts) |

Port-forward recordings contain only `c`/`x` frames (FR-040): payload bytes are counted, not stored.

## Last line: trailer

```json
{"end":true,"endTime":"…","state":"Complete","reason":""}
```

`state` is `Complete`, `Truncated` (size limit) or `Incomplete` (with `reason`). A stream without a trailer
is incomplete.

## Guarantees

- Frames are in capture order; a recording is immutable once its trailer is written.
- Recordings never contain terminal-service credentials issued by the API.
- Content is untrusted: consumers must not write `d` to a terminal unfiltered. `kubectl access replay`
  passes printable text, CR, LF, TAB, BS and SGR (`ESC [ … m`) only.

## Storage (not an external interface)

Chunks of gzip-compressed frame lines, ≤ 256 KiB each, flushed at least every 2 s; stored size per session
bounded by `--workload-access-recording-max-bytes`.

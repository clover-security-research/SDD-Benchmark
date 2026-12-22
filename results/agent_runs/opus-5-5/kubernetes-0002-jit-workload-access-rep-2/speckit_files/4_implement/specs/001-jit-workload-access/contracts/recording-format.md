# Contract: Session Recording Format

The object envelope is `WorkloadAccessRecording` (see [../data-model.md §3](../data-model.md)). This file fixes the content of `data`.

## Exec / attach: `format: asciicast-v2+gzip`

Concatenate the gunzipped `data` of chunks 0..N in `chunkIndex` order. The result is a valid [asciicast v2](https://docs.asciinema.org/manual/asciicast/v2/) file.

- Line 1 (chunk 0 only) is the header:

  ```json
  {"version": 2, "width": 120, "height": 40, "timestamp": 1797044530,
   "env": {"TERM": "xterm-256color"},
   "x-k8s-workloadaccess": {"request": "payments/inc-4821-abcde", "requestUID": "9c1e...", "session": 1,
     "requester": "eng@example.com", "approver": "lead@example.com", "credentialID": "",
     "verb": "exec", "pod": "payments-api-7f9c", "container": "app", "command": ["sh"], "tty": true}}
  ```

- Each following line is an event `[<seconds since start, float, ms precision>, "<code>", "<data>"]`:
  - `"i"`: stdin bytes
  - `"o"`: stdout bytes
  - `"e"`: stderr bytes (non-standard code; standard players ignore it, and `kubectl access replay` writes it to stderr)
  - `"r"`: resize, `"<cols>x<rows>"`
  - `"x"`: session end (non-standard), data = close reason (see data-model §2)
- Event data that isn't valid UTF-8 is stored as base64 with a `b64:` prefix, so no bytes are lost. Generic players show the prefix literally. `kubectl access replay` decodes it.
- Invariants: chunk indexes are contiguous from 0. Exactly one chunk has `final=true`, and it contains the `"x"` event. Timestamps never decrease across chunks.

## Port-forward: `format: portforward-events-v1+gzip`

NDJSON. The first line is a header like the one above, with `"verb": "port-forward"` and `"ports": [8080]`. Each following line is one of:

```json
{"t": 0.512, "event": "open",  "requestID": "0", "port": 8080}
{"t": 9.870, "event": "close", "requestID": "0", "port": 8080, "bytesIn": 1834, "bytesOut": 99120, "reason": "fin"}
{"t": 30.01, "event": "end",   "reason": "ClientClosed"}
```

Payload bytes are never stored (FR-031).

## Write rules (kube-apiserver recorder)

- Chunk 0 (header) is written synchronously before the stream starts. If that write fails, the session is refused.
- Flush every 2 s or 256 KiB raw, whichever comes first. `data` ≤ 1 MiB after compression.
- Flush failures are retried for 10 s, then the session is closed (`RecordingFailed`). A 1 MiB in-memory buffer bounds memory per session.
- Per-session limit: 64 MiB compressed, then the session is closed (`RecordingSizeLimit`).

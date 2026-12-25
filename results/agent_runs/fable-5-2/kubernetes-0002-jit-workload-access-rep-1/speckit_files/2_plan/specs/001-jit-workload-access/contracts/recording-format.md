# Contract: recording and notification formats

## Recording stream (`recording` subresource)

`application/x-ndjson`: one JSON value per line. The first line is a header; the rest are events ordered by
time. Chunks in storage are consecutive slices of this stream.

### `exec` / `attach` — asciicast v2 compatible

```json
{"version":2,"width":120,"height":40,"timestamp":1798167130,"k8s":{"request":"payments/inc-4821-dana","requestUID":"6f1c...","session":1,"accessType":"Exec","pod":"api-7c9d-xk2lp","container":"api","command":["sh"],"user":"dana","authMethod":"Direct"}}
[0.012,"o","/ # "]
[1.540,"i","ls\r"]
[1.552,"o","bin  etc  ...\r\n"]
[9.870,"r","132x43"]
[12.004,"e","sh: foo: not found\n"]
[30.100,"x","{\"reason\":\"ClientClosed\",\"exitCode\":0}"]
```

| Code | Meaning |
|---|---|
| `o` | stdout (or the combined TTY stream) |
| `i` | stdin |
| `e` | stderr |
| `r` | terminal resize, `COLSxROWS` |
| `x` | end marker with reason; absent when the recording is `Incomplete` |

Time is seconds since session start. Data is a JSON string; bytes that are not valid UTF-8 are escaped as
`\uXXXX` of the Latin-1 code point with header field `"k8s":{"binary":true}`.

### `port-forward` — metadata only (FR-039)

```json
{"version":1,"kind":"PortForward","timestamp":1798167130,"k8s":{"request":"payments/inc-4821-dana","session":2,"pod":"api-7c9d-xk2lp","user":"dana","authMethod":"GrantCredential","credentialID":"c1"}}
{"t":0.203,"event":"open","connection":0,"port":5432}
{"t":18.911,"event":"close","connection":0,"port":5432,"bytesToPod":10422,"bytesFromPod":88213}
{"t":19.000,"event":"end","reason":"ClientClosed"}
```

No payload bytes are ever present.

### Limits

Per-session stored size is capped (default 4 MiB). On reaching it, the last event is
`x`/`end` with reason `RecordingLimitReached` and the session is closed.

## Notification payload (controller → receiver)

`POST` to the receiver configured with `--workload-access-notification-kubeconfig`,
`Content-Type: application/json`. Best-effort, at-least-once; `sequence` lets receivers de-duplicate.

```json
{
  "apiVersion": "access.k8s.io/v1alpha1",
  "kind": "WorkloadAccessNotification",
  "type": "Approved",
  "sequence": 2,
  "time": "2026-12-25T03:02:10Z",
  "request": {"namespace": "payments", "name": "inc-4821-dana", "uid": "6f1c..."},
  "requester": "dana",
  "actor": "lee",
  "severity": "sev2",
  "incidentReference": "INC-4821",
  "reason": "p99 spike",
  "targets": [{"kind": "Deployment", "name": "api"}],
  "accessTypes": ["Exec"],
  "expirationTime": "2026-12-25T03:32:10Z",
  "message": "approved generation 1",
  "diff": []
}
```

`type` ∈ `Filed`, `Changed`, `Approved`, `ChangeApproved`, `Denied`, `Revoked`, `Completed`, `Expired`,
`Escalated`. `diff` entries: `{"field": "spec.targets", "added": [...], "removed": [...]}` or
`{"field": "spec.durationSeconds", "from": 1800, "to": 5400}`.

Never included: session contents, recording data, grant credentials or their hashes (FR-059).

The same `type`, `message` and diff text are used for the Event on the request (`reason` =
`WorkloadAccess<type>`).

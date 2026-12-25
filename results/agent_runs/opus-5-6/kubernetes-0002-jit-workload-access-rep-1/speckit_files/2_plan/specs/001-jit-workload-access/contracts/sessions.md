# Contract: Sessions, Recording, Audit and Metrics

## Session sequence

1. Resolve the pod and covering request with consistent reads.
2. Reserve: one atomic update appends the session and its first 1 MiB of storage budget. Check the namespace budget.
3. Store the header chunk.
4. Add audit annotations; upgrade the client connection; connect to the kubelet.
5. On kubelet connection, mark the session `Active`, **then** start copying data.
6. Copy through the recorder while the monitor watches the request.
7. On end, flush, store the final chunk, and record the end. The end record is retried until stored or the process exits.

Refusals in steps 1–3 are ordinary HTTP errors. Failures in step 4 or 5 mark the session `Failed`. If the `Active` write fails, the session closes without copying data.

Where the protocol has an error stream, a session closed by the server reports why, for example `session closed: request "checkout-x7k2p" was revoked`.

## Time limits

| Event | Behaviour |
|---|---|
| Revocation, expiry, JIT mode removed, scope reduced | Closed within 30 s on every server |
| Request state unconfirmed | New sessions: 503. Open sessions close 25 s after the last confirmation |
| Recording not savable | Closed 25 s after the first failure; streams block earlier if 1 MiB is unsaved |
| Storage limit reached | Closed with an explanation; never continues unrecorded |

## Recording format

Chunk `data` is newline-delimited JSON. Frames may not span chunks. `t` is seconds since the session became active.

Header, first line of chunk 0:

```json
{"v":1,"request":"checkout-x7k2p","requestUID":"…","session":"…","requester":"alice","approvers":["bob"],"verb":"exec","pod":"checkout-5d…","container":"app","command":["sh"],"tty":true}
```

| Frame | Meaning |
|---|---|
| `{"t":1.204,"k":"i","d":"bHMK"}` | stdin, base64 |
| `{"t":1.310,"k":"o","d":"…"}` | stdout |
| `{"t":1.311,"k":"e","d":"…"}` | stderr |
| `{"t":0.010,"k":"r","cols":120,"rows":40}` | terminal resize |
| `{"t":2.0,"k":"open","conn":1,"port":5432}` | forwarded connection opened |
| `{"t":9.8,"k":"close","conn":1,"in":812,"out":40960}` | closed, with byte counts |
| `{"t":63.2,"k":"end","reason":"ClientClosed"}` | end of session |

Port-forward payload is never recorded.

## Audit annotations

On the exec, attach or port-forward audit event:

| Key | Value |
|---|---|
| `workloadaccess.k8s.io/request` | `<namespace>/<name>/<uid>` |
| `workloadaccess.k8s.io/requester` | username, also for token sessions |
| `workloadaccess.k8s.io/approvers` | comma-separated usernames |
| `workloadaccess.k8s.io/session` | session ID |
| `workloadaccess.k8s.io/grant-token` | token ID (`jti`), if used |
| `workloadaccess.k8s.io/end-reason` | on completion |
| `workloadaccess.k8s.io/standing-access` | `true` for JIT-namespace sessions not backed by a request |

Operators must log `workloadaccessrequests/token` at `Metadata`, since `RequestResponse` would store the token. The policy in `cluster/gce/gci/configure-helper.sh` is updated the same way as `serviceaccounts/token`.

## Events and notification hook

Reasons: `RequestFiled`, `RequestApproved`, `RequestDenied`, `RequestUpdated`, `AmendmentApproved`, `AmendmentDenied`, `RequestRevoked`, `RequestExpired`, `RequestLapsed`, `RequestEscalated`. The object is the request.

The hook receives an HTTPS POST: `{id, type, time, namespace, name, uid, requester, actor, severity, reason, incidentRef, changes[]}`. `id` is `<uid>/<sequence>`; receivers use it to ignore duplicates. Recording content and tokens are never sent.

## Metrics

All Alpha. No user, namespace, request or reason-text labels.

| Metric | Type | Labels |
|---|---|---|
| `workload_access_requests_total` | counter | `result` |
| `workload_access_approval_duration_seconds` | histogram | `kind` (request, amendment) |
| `workload_access_active_sessions` | gauge | `verb` |
| `workload_access_recorded_bytes_total` | counter | `verb` |
| `workload_access_sessions_refused_total` | counter | `cause` |
| `workload_access_sessions_closed_total` | counter | `cause` |
| `workload_access_session_setup_duration_seconds` | histogram | `verb` |
| `workload_access_standing_sessions_total` | counter | `verb` |
| `workload_access_notifications_total` | counter | `result` |
| `workload_access_environment_cleanup_failures_total` | counter | – |

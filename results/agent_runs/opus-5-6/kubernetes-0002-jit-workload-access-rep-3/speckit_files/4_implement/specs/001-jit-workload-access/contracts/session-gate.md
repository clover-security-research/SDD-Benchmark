# Contract: Session Gate

Applies to `pods/exec`, `pods/attach` and `pods/portforward`, by GET or POST and any stream protocol. Internal Go contract, plus the behaviour clients see.

```go
// pkg/registry/core/pod/rest
type SessionGate interface {
	// Admit decides one upgrade request. A nil Session with a nil error means
	// "not governed by a request": use the existing pass-through handler.
	Admit(ctx context.Context, verb string, pod *api.Pod, opts runtime.Object) (Session, error)
}

type Session interface {
	// Handler serves the stream, records it and finalises the session.
	Handler(location *url.URL, transport http.RoundTripper, responder rest.Responder) http.Handler
	// Abandon releases a session whose Handler was never served.
	Abandon(ctx context.Context)
}
```

The existing `create` check (`AuthorizePodWebsocketUpgradeCreatePermission`) still runs first. Non-upgrade requests are refused before `Admit`, so they never consume a session. The gate's pod is the one used to build the kubelet URL.

## Decision order

1. Read the Namespace live. Not JIT and not `kube-workload-access`: return nil, unless a grant token was used, which is refused.
2. Find candidates. Grant token: only its own request, with the token hash still listed. Otherwise: the user's active requests in the namespace. In `kube-workload-access`: the request whose `nodeEnvironments` lists this pod UID.
3. Keep those that match requester (username, and UID when recorded), JIT epoch, expiry, verb and target. Prefer the latest expiry, then name.
4. None left: if the user has the permission cluster-wide and this is not `kube-workload-access`, audit as outside a request and return nil. Otherwise refuse.
5. Check recording capacity: namespace, cluster and process buffer.
6. Create the Session, then count it ([R6](../research.md#r6-exact-session-limit-fr-023)). If the limit is reached, delete the Session and try the next candidate.
7. Set audit annotations. This must precede the connection hijack, which emits `ResponseStarted`.

Impersonated grant-token identities are refused.

## Responses

| Situation | Code | Message content |
|---|---|---|
| No covering request | 403 | JIT namespace; how to file with `kubectl access request` |
| Session limit used | 403 | Limit; raise it by amendment, or file a new request |
| State unreadable, or CAS contention | 503 + `Retry-After` | Access state cannot be confirmed; retry |
| Session record cannot be stored | 503 + `Retry-After` | Recording unavailable; retry |
| Recording capacity reached | 503 | Which limit; contact the cluster operator |

Messages never name requests belonging to other users.

## Closing

| Cause | `endReason` |
|---|---|
| Client or process finished | `Completed` |
| Revoked, expired, deleted, JIT mode off | `AccessEnded` |
| State unconfirmed for 20 seconds | `StateUnavailable` |
| Storage stalled 30 seconds or buffer full | `RecordingUnavailable` |
| Recording limit | `RecordingLimit` |

Exec and attach users get a one-line explanation on stderr (stdout for a TTY) and in the error stream. At 80% of the session limit they get a warning the same way. These lines are recorded.

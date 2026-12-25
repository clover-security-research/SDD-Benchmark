# Contract: authentication and authorization behaviour

What the API server guarantees to callers and to operators. Reasoning is in
[../research.md](../research.md) R-03, R-04, R-07, R-11.

## Authorizer chain (gate on)

```text
[grant-token restriction] → [operator-configured authorizers, unchanged order] → [workload access grant]
```

With the gate off neither added authorizer exists.

### Workload access grant (last)

Returns `Allow` only when all hold; otherwise `NoOpinion`. Never `Deny`.

| Attribute | Required value |
|---|---|
| resource request | yes |
| API group / resource | `""` / `pods` |
| subresource | `exec`, `attach`, or `portforward` |
| verb | `get` or `create` |
| name | set (no collection requests) |
| caller | username and UID equal `spec.requester` of some request `R` |
| `R` | in the pod's namespace (or names the pod in `status.nodeEnvironments` when the pod is in `kube-node-debug`); `active(now)`; effective verbs include the subresource; effective targets cover the pod |
| informers | synced |

Allow reason string: `allowed by WorkloadAccessRequest {ns}/{name}`.

### Coverage of a pod by a target

| Target kind | Covered when |
|---|---|
| `Pod` | same namespace, same name |
| `StatefulSet`, `DaemonSet`, `Job` | pod's controller owner reference has that kind and name, and its UID is the live object's UID |
| `Deployment` | pod's controller owner is a ReplicaSet (UID matches live) whose controller owner is that Deployment (UID matches live) |
| `Node` | pod is in `kube-node-debug` and is the pod recorded for that node in this request's `status.nodeEnvironments` |

A pod in `kube-node-debug` is never covered by a `Pod` or workload target.

### Grant-token restriction (first)

Applies to any caller in group `system:workload-access-grants`. Returns `Allow` exactly when the
grant rule above holds for the request named in the token identity; returns `Deny` for everything
else, resource or non-resource.

## Grant-token authentication

| Input | Result |
|---|---|
| Bearer token without prefix `k8s-wag-v1.` | not handled; other authenticators proceed as today |
| Prefix present, anything wrong (malformed, unknown request, hash mismatch, request not active, token expired or evicted, informers not synced) | `401`; **not** forwarded to any other authenticator |
| Valid | user `system:workload-access-grant:{ns}:{request}`, groups `system:workload-access-grants` (+ `system:authenticated`), extra `access.k8s.io/request-uid`, `access.k8s.io/token-id` |

No other authenticator issues identities with the `system:workload-access-grant:` prefix through
this feature; if an operator's own authenticator asserts the group, that caller is only restricted
further.

## Session gate outcomes (`connect` on `pods/exec|attach|portforward`)

| Situation | Outcome |
|---|---|
| Gate off, or namespace neither enrolled nor `kube-node-debug` | unchanged behaviour |
| Enrolled namespace, caller allowed by the operator-configured authorizers alone | unchanged behaviour, not recorded |
| `kube-node-debug`, or caller is a grant token, or caller is allowed only by this feature | session must be registered and recorded |
| Registration succeeds | stream opens; audit annotations `access.k8s.io/request`, `access.k8s.io/session-id`, `access.k8s.io/approver`, `access.k8s.io/opened-by` are set on the request |
| No request covers pod and verb on fresh read | `403` "no active WorkloadAccessRequest of yours covers {verb} on pod \"{pod}\"" |
| Request ended between authorization and registration | `403` "WorkloadAccessRequest \"{name}\" is {phase}" |
| Session limit reached | `403` "WorkloadAccessRequest \"{name}\" has used all {n} of its sessions" |
| Session history full | `403` "WorkloadAccessRequest \"{name}\" cannot record more sessions; file a new request" |
| Recording quota exhausted | `403` "recording storage for namespace \"{ns}\" is full ({used}/{cap}); the session was not started" |
| Recording store or etcd unavailable | `503` "the session cannot be recorded right now and was not started" |
| Client did not offer the WebSocket protocol for `exec`/`attach` | `400` "sessions under a WorkloadAccessRequest require the WebSocket streaming protocol (kubectl 1.31 or newer)" |

## Admission: owner-reference guard

In enrolled namespaces, an update to a `Pod` or `apps/ReplicaSet` that adds or changes the owner
reference marked `controller: true` is rejected with
`403` "changing the controller of {kind} \"{name}\" is restricted in namespaces enrolled for
just-in-time access" unless the caller is authorized for `update` on that resource in all
namespaces. Removal is always allowed. Creates are not restricted. Non-enrolled namespaces are not
affected.

## Invariants operators can rely on

1. With the gate off, or in a non-enrolled namespace, every authorization decision is what it was
   before this feature.
2. The feature never returns `Deny` to anything except grant-token identities and the
   owner-reference guard above.
3. No permission other than `get|create` on `pods/exec|attach|portforward` for a named pod is ever
   granted.
4. A decision to open a session is always made against state read from etcd at that moment.

# Contract: Workload Access REST API and Stream Behavior

**Feature**: [../spec.md](../spec.md) | **Data model**: [../data-model.md](../data-model.md)

This document defines what the feature exposes to users, operators and terminal services. It does not repeat the internal types.

## 1. Served API group

Group `access.k8s.io`, version `v1alpha1`. Served only when the `WorkloadAccessRequests` gate is enabled and `--runtime-config=access.k8s.io/v1alpha1=true` is set (or the group is on by default for gate-enabled builds, as decided in the implementation).

| Resource | Verbs | Subresources | Notes |
|---|---|---|---|
| `workloadaccessrequests` | create, get, list, watch, update, patch | `status`, `approve`, `deny`, `revoke`, `complete`, `grants` (create) | `approve`/`deny`/`revoke` use `update` verb on the subresource. `grants` is `create` |
| `workloadaccesssessions` | get, list, watch | `recording` (get) | No create/update/delete by users; created by the apiserver on admission |
| `workloadaccessgrants` | get, list (own only) | none | Token is never returned after create |
| `workloadaccesspolicies` | get, create, update, patch, delete | none | Name must be `default` |

Chunks are internal (data-model) and are not served.

### 1.1 Request create

`POST /apis/access.k8s.io/v1alpha1/namespaces/{ns}/workloadaccessrequests`

Request body fields follow data-model §WorkloadAccessRequest. Server behavior:
- `spec.requester` overwritten from the caller (FR-002). A client value is ignored, not rejected, so older clients still work.
- Filing requires only the requester role in the namespace (FR-001). Filing is refused with `403` when the namespace lacks the `access.k8s.io/just-in-time` label, with the message `namespace "{ns}" is not enabled for just-in-time access; a cluster operator must add the label`.
- Refused with `422` and the named rule when the namespace policy is violated (e.g. `spec.maxSessions is required by the namespace policy "default"`).

### 1.2 Approve

`PUT /apis/access.k8s.io/v1alpha1/namespaces/{ns}/workloadaccessrequests/{name}/approve`

Body: empty, or `{ "kind": "WorkloadAccessRequest", "apiVersion": "access.k8s.io/v1alpha1" }`.

| Condition | Response |
|---|---|
| Caller is the requester | `403`: `cannot approve your own request "{name}": approval requires a different user (FR-009)` |
| Caller lacks `approve` in `{ns}` | `403`: standard RBAC message |
| Request not `Pending` and no `pendingChange` | `409`: `request "{name}" is {phase}; only pending requests can be approved` |
| Node target and no pod from `{ns}` on node | `403`: `node "{node}" runs no pod from namespace "{ns}"; ask a cluster operator to approve (FR-028)` |
| Success | `200` with the updated request, `phase: Active` (or pending change applied) |

### 1.3 Deny

`PUT …/{name}/deny` with body `{ "reason": "..." }`. Reason required. Same self-approval rule applies (`403`). Success: `phase: Denied` with `denial` filled.

### 1.4 Revoke

`PUT …/{name}/revoke`, requires `approve` rights in `{ns}`. Success: `phase: Revoked`. Open streams closed within 30 seconds (FR-022).

### 1.5 Complete

`PUT …/{name}/complete`, requester only. Success: `phase: Completed`, takes effect immediately (FR-018).

### 1.6 Grants

`POST …/{name}/grants` by the requester of an `Active` request.

Response `201` with a `WorkloadAccessGrant` whose `status.token` is returned once. Subsequent reads never include the token.

| Condition | Response |
|---|---|
| Request not `Active` | `409`: `request "{name}" is {phase}; grants are issued only for active requests` |
| Caller is not requester | `403` |

### 1.7 Scope changes

`PATCH …/{name}` (merge or JSON patch) on `spec.targets`, `spec.verbs`, `spec.durationSeconds`. Server classifies narrowing vs widening (data-model). Narrowing is applied immediately; widening sets `status.pendingChange`. A diff is appended to `status.history`.

Errors:
- `422`: `duration {n}s would end at {t}, past the 8-hour ceiling from original approval {t0} (FR-017)`
- `422`: `verb "{v}" is not allowed by namespace policy "default"`
- `422`: `node targets are disabled for namespace "{ns}" by policy "default"`

## 2. Session recording subresource

`GET /apis/access.k8s.io/v1alpha1/namespaces/{ns}/workloadaccesssessions/{name}/recording?cursor={seq}&limit={n}`

Returns ordered chunks, `{seq, offsetMillis, channel, data(base64)}`, with `nextCursor`. Readable by anyone with `get` on the session recording (FR-034, FR-046). Refused with `403` otherwise (US7-3).

Replay client: `kubectl access replay <session>` uses original timing from `offsetMillis`.

## 3. Pod stream subresources (unchanged paths, new refusal and admission behavior)

Paths: `pods/exec`, `pods/attach`, `pods/portforward` (existing).

### 3.1 Non-JIT namespace

No change. The gate-off and unlabelled paths must behave exactly as today (FR-043, FR-044).

### 3.2 JIT namespace: admitted

Preconditions checked in order:
1. Caller has an `Active` request (not expired) whose requester is the caller.
2. Some target in the request covers the pod (named, workload owner chain, or node debug pod).
3. The verb is in the request's verbs.
4. Session limit (if any) has a free slot (CAS, R-3).
5. Recording can start (R-4).

On success, the session object is created, an audit annotation is added (`access.k8s.io/request`, `access.k8s.io/approver`, `access.k8s.io/session`), and the stream proceeds with recording.

### 3.3 JIT namespace: refused

Status `403 Forbidden` with a message that names what failed. Each message is actionable:

| Failure | Message |
|---|---|
| No active request | `no active workload access request covers {verb} on pod/{name} in namespace "{ns}"; file a request with access.k8s.io/v1alpha1` |
| Target missing | `active request "{req}" does not cover pod/{name}; add it with a scope change (targets)` |
| Verb missing | `active request "{req}" does not allow {verb}; add it with a scope change (verbs)` |
| Expired | `request "{req}" expired at {t}; file a new request` |
| Revoked or completed | `request "{req}" is {phase}; file a new request` |
| Session limit | `request "{req}" has reached its session limit of {n}` |
| Recording cannot start | `session refused: recording could not be started for request "{req}" (FR-033)` |
| Pending widening only | `request "{req}" has a pending change awaiting approval; the approved scope is still in effect` (refused only if the attempted target is outside approved scope) |

### 3.4 Open stream on state change

- Revoke, expiry, completion: streams for the request close within 30 seconds (FR-022). Design target about 1 second.
- Scope change: open streams are not interrupted (FR-016).
- Storage failure: the stream closes; session `Failed`; request condition `RecordingFailure=True` (A-9).

## 4. Bearer grant authentication

`Authorization: Bearer <grant-token>` is accepted by the grant authenticator when the gate is enabled.

| Case | Result |
|---|---|
| Valid, request `Active`, `now < expiresAt` | Authenticated as the requester, with extras `access.k8s.io/request` and `access.k8s.io/grant` |
| Request revoked, expired, or completed | `401` with `grant refused: request "{req}" is {phase}` |
| Request state cannot be confirmed (informer not synced) | `401` with `grant refused: request state unavailable; retry` |
| Request used against a different request (URL or target name) | `403` with `grant is bound to request "{req}", not "{other}" (FR-040)` |

Grants are not refreshed automatically (FR-041).

## 5. Controller-owned behavior

- Sev1 pending for 10 minutes: escalation event and notification; no phase change (FR-024, A-3).
- Expiry: `phase: Expired` when `now >= expiresAt` (FR-048).
- Node debug pod create on approval, delete on end (FR-029).
- Retention delete 30 days after terminal timestamp (FR-035).

## 6. Operator configuration

| Setting | Where | Default |
|---|---|---|
| `WorkloadAccessRequests` gate | kube-apiserver, kube-controller-manager | `false` (Alpha, 1.39) |
| Namespace label `access.k8s.io/just-in-time: "true"` | Namespace | Absent |
| `--workload-access-allow-node-targets` | kube-controller-manager | `false` |
| `--workload-access-recording-retention` | kube-controller-manager | `720h` |
| `--workload-access-notification-kubeconfig` | kube-controller-manager | unset (no webhook) |
| PSA exemption for `system:serviceaccount:kube-system:workloadaccess-controller` | PodSecurity admission configuration | Not exempt (operator adds it when node targets are enabled) |
| `KUBECTL_WORKLOAD_ACCESS=1` | Client environment | Unset (kubectl subcommands hidden) |

## 7. Roles

| Role | Grants | Source |
|---|---|---|
| Requester (`workloadaccess-requester`, new ClusterRole, bound per namespace) | create/get/list/watch/update/patch requests; create grants; read own grants | FR-045, A-12 |
| `view` (aggregated) | get/list/watch requests and sessions; get session recording | FR-046 |
| `admin` (aggregated) | update on `approve`, `deny`, `revoke` subresources; policy write | FR-046 |

Approval rights are granted per namespace through RoleBindings (A-13). Cluster operators bind cluster-wide.

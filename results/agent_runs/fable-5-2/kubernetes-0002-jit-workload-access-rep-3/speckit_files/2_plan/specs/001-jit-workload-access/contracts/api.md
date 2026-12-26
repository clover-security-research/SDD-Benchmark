# Contract: `access.k8s.io/v1alpha1` REST API

Served only when the `WorkloadAccessRequests` gate is on **and** `access.k8s.io/v1alpha1` is enabled in
`--runtime-config`. Field-level schema: [../data-model.md](../data-model.md).

## Resources

| Resource | Scope | Verbs served |
|----------|-------|--------------|
| `workloadaccessrequests` | Namespaced | create, get, list, watch, update, patch, delete, deletecollection |
| `workloadaccessrequests/status` | Namespaced | get, update, patch |
| `workloadaccessrequests/approval` | Namespaced | create |
| `workloadaccessrequests/revocation` | Namespaced | create |
| `workloadaccessrequests/credential` | Namespaced | create |
| `workloadaccessrequests/recording` | Namespaced | get (streaming) |
| `workloadaccesspolicies` (+`/status`) | Namespaced | standard |
| `clusterworkloadaccesspolicies` | Cluster | standard |

Short names: `war`, `wap`, `cwap`. Category: none (not part of `all`).

Virtual resource used only in authorization checks (never served): `nodeaccess.access.k8s.io`,
cluster-scoped, `resourceName` = node name, verbs `approve` and `review`.

## Behavioural rules beyond RBAC

| Operation | Rule | Failure |
|-----------|------|---------|
| create request | `spec.requester` overwritten from the authenticated user; `status` dropped; policy checked | 422 naming `<policy kind>/<name>: <field>` |
| create request in a namespace that is not opted in | Accepted; confers nothing | Warning header |
| update/patch request | Caller must be the requester; request not ended; policy checked; narrowing applied to `status.approved` in the same write | 403 "only the requester can change a workload access request" / 422 |
| update `…/status` | Caller must hold the permission cluster-wide | 403 |
| delete request | If it was ever approved and retention has not passed, caller must hold `delete` cluster-wide | 403 |
| create/update Namespace changing `access.k8s.io/mode` or `access.k8s.io/opted-in-at` | Caller must pass cluster-scoped `set-access-mode` on `namespaces` | 403 |
| set/change `access.k8s.io/controller-owner-uid` on Pod/ReplicaSet in an opted-in namespace | Only stamped by admission for workload-controller creates | 403 |
| write Pods in `kube-workload-access` | Controller identity only | 403 |

## `POST …/workloadaccessrequests/{name}/approval`

```yaml
apiVersion: access.k8s.io/v1alpha1
kind: WorkloadAccessApproval
decision: Approve            # Approve | Deny
observedGeneration: 3        # required; metadata.generation the approver reviewed
message: "INC-4821, ok"      # optional, ≤ 1024, same character rules as reason
```

Returns the updated `WorkloadAccessRequest`.

| Condition | Status | Message (stable wording) |
|-----------|--------|--------------------------|
| Approver is the requester (username equal, or both UIDs present and equal) | 403 | `a different person must approve this request` |
| Approver identity class not allowed (service account not on the operator allow-list, system identity, terminal-service credential) | 403 | `approval requires a user identity; service account "<x>" is not an allowed approver` |
| `observedGeneration` ≠ current generation | 409 | `the request changed since it was reviewed (reviewed generation N, current M)` |
| Request ended (by phase or clock), or nothing to decide | 409 | `request is <phase>; it cannot be approved` |
| Pod or workload target missing | 422 | `target <kind>/<name> not found` |
| Node target without `approve` on `nodeaccess/<node>` and node not dedicated to the namespace | 403 | `node "<n>" is not dedicated to namespace "<ns>"; cluster-level approval is required` |
| Node targets not allowed by effective policy | 422 | names the policy |
| Spec no longer satisfies effective policy | 422 | names the policy |

`Deny` on a pending request makes it `Denied`. `Deny` with an amendment pending leaves approved terms
unchanged. `Deny` skips the target-existence and node checks; the self-decision and identity-class rules
still apply.

## `POST …/workloadaccessrequests/{name}/revocation`

```yaml
apiVersion: access.k8s.io/v1alpha1
kind: WorkloadAccessRevocation
message: "incident closed"
```

Allowed when the caller is the requester (recorded as `MarkedDone`) or is authorized for `create` on
`workloadaccessrequests/approval` in the namespace (recorded as `RevokedByApprover`). Holding only the
`…/revocation` permission is not enough for someone else's request (403). Works on `Pending` and `Active`;
idempotent on `Revoked`; 409 on other final phases.

## `POST …/workloadaccessrequests/{name}/credential`

```yaml
apiVersion: access.k8s.io/v1alpha1
kind: WorkloadAccessCredentialRequest
status:                      # response only
  credentialID: c7f2k
  token: k8s-wa-v1.payments.inc-4821.c7f2k.<secret>
```

| Condition | Status |
|-----------|--------|
| Caller is not the requester | 403 |
| Caller authenticated with a terminal-service credential | 401 (never reaches the handler) |
| Request not active by phase and clock | 409 |
| 16 credentials already issued | 409 |

The token has no expiry of its own; it is valid exactly while the request is active. It is shown once and
stored only as a SHA-256 hash.

### Using the token

`Authorization: Bearer <token>` or the WebSocket bearer subprotocol. Accepted **only** for
`GET|POST /api/v1/namespaces/{ns}/pods/{pod}/{exec|attach|portforward}` where `{ns}` is the request's
namespace or `kube-workload-access`, without `Impersonate-*` headers. Everything else: `401`.
Authenticated identity: user `system:workload-access-credential:<ns>:<request>`, group
`system:workload-access-credentials`. Each use reads the request with quorum; if it cannot be read: `401`.

## `GET …/workloadaccessrequests/{name}/recording?session=<id>`

Streams `application/x-ndjson` ([recording-format.md](./recording-format.md)). `404` unknown session;
`403` per the rules in research R-22. A session still in progress streams what has been flushed and then
ends.

## Session admission on `pods/exec|attach|portforward`

Applies in namespaces labelled `access.k8s.io/mode=jit` and in `kube-workload-access`.

| Situation | Result |
|-----------|--------|
| Caller has an active covering request | Session registered in `status.sessions`, recorded, audit `session-source=request` |
| Registration refused / no covering request, caller has standing permission | Session proceeds as today, audit `session-source=standing` |
| Neither | 403 with the most specific reason: `request "<n>" expired at <t>`, `session limit (N) reached`, `pod "<p>" is not covered by request "<n>"`, `access type "attach" is not approved`, `recording storage budget exhausted`, `request state could not be confirmed` |
| Covered session requested with legacy SPDY upgrade | 400 `sessions under a workload access request require the WebSocket streaming protocol (kubectl >= 1.31)` |
| Terminal-service credential | As row 1 or 403; never falls back to standing permission |

Open sessions are closed by the server within 30 s of revocation, expiry, narrowing that removes coverage,
namespace opt-out, request deletion, recording failure or size limit. Close status carries the reason.

## Component configuration

| Component | Setting | Default |
|-----------|---------|---------|
| all | feature gate `WorkloadAccessRequests` | off |
| kube-apiserver | `--runtime-config=access.k8s.io/v1alpha1=true` | off |
| kube-apiserver | `--authorization-mode=WorkloadAccess,Node,RBAC` or `authorizers: [{type: WorkloadAccess, name: workload-access}, …]` | absent |
| kube-apiserver | admission plugin `WorkloadAccess` | on by default, inert without the gate |
| kube-apiserver | `--workload-access-recording-max-bytes` | 8Mi |
| kube-apiserver | `--workload-access-recording-total-max-bytes` | 512Mi |
| kube-controller-manager | controller `workload-access-controller` | enabled with the gate |
| kube-controller-manager | `--workload-access-retention` | 720h |
| kube-controller-manager | `--workload-access-node-debug-image` | unset (node targets fail to provision) |
| kube-controller-manager | `--workload-access-notification-config` | unset |
| kubectl | `KUBECTL_ACCESS=1` (or `true`) | unset |

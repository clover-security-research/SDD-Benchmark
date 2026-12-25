# Contract: Workload access REST API

**Feature**: `001-workload-access-jit` | **Group**: `access.k8s.io/v1alpha1` | **Gate**: `WorkloadAccessRequests` (Alpha 1.39, off) | **Plan**: [../plan.md](../plan.md)

This contract covers what clients and other systems can call. Data shapes are in [../data-model.md](../data-model.md).

## Resources

| Resource | Scope | Verbs (client) | Notes |
|----------|-------|----------------|-------|
| `workloadaccessrequests` | namespaced | create, get, list, watch, update (spec, requester only), delete (requester only, pending or ended) | Create sets `spec.requester` from the authenticated user. |
| `workloadaccessrequests/status` | namespaced | get | Written by the apiserver and controller only. |
| `workloadaccessrequests/approve` | namespaced | create | Body is `{ "decision": "Approve" \| "Deny", "denial": "..." }`. Approve and deny share the subresource so one RBAC rule covers both. |
| `workloadaccessrequests/revoke` | namespaced | create | Approver only (FR-023). |
| `workloadaccessrequests/complete` | namespaced | create | Requester only (FR-021). |
| `workloadaccessrequests/token` | namespaced | create | Returns a grant token for an active request (FR-036). Refused if not Active (US8 AS5). |
| `workloadaccesspolicies` | namespaced | get, list, watch, create, update, delete | Namespace admin only. One object named `default`. |
| `workloadaccesssessions` | namespaced | get, list, watch | Read-only to clients. Readable by anyone who can read the request (FR-029). |
| `workloadaccessrecordings` | namespaced | get, list | Read-only to clients. Chunk data for replay (FR-030). |

Recordings and sessions are read through the request's namespace RBAC. A user without `get` on `workloadaccessrequests` in the namespace cannot read them (US7 AS2). Access is not granted by owning a session.

## Authorization

Standard RBAC on the resources above. The following distinctions are enforced by the apiserver, not by RBAC alone:

| Action | Who | Enforced by |
|--------|-----|-------------|
| File a request | Holder of `create` on `workloadaccessrequests` in the namespace | RBAC, plus `spec.requester` set by the system |
| Approve or deny | Holder of `create` on `workloadaccessrequests/approve` in the namespace | RBAC, plus approver ≠ requester (FR-009) |
| Approve a node request outside the namespace's own workloads | Cluster operator only | Approve subresource check (R9, FR-034) |
| Revoke | Approver of the namespace | RBAC on `revoke`; approver identity recorded |
| Complete | Requester | Subresource checks `spec.requester` |
| Update active request | Requester | Subresource checks `spec.requester` (FR-018) |
| Obtain grant token | Requester | Subresource checks `spec.requester` and Active phase (FR-036) |

A team lead cannot act on a request in another namespace (FR-013, SC-005). This follows from namespaced RBAC on the approve subresource.

## Session admission (exec, attach, port-forward)

These are the existing pod subresources. No new path is introduced.

| Subresource | Authorization step | Admission step (after authorization) |
|-------------|--------------------|--------------------------------------|
| `pods/exec` | JIT authorizer (R2) | Live read of request, state check, session limit (R4), session record write (FR-028), then forward and record |
| `pods/attach` | JIT authorizer | Same |
| `pods/portforward` | JIT authorizer | Same, recording records open, close, port and bytes |

Client tooling is unchanged. `kubectl exec`, `kubectl attach` and `kubectl port-forward` need no extra flags (FR-014).

## Refusal responses

All refusals are HTTP 403 Forbidden, except validation (422) and conflict (409). The `message` names the specific cause and the next step (FR-048). The cause strings below are the contract. Tests match on the cause, not on the whole message.

| Cause | HTTP | Message pattern |
|-------|------|-----------------|
| No covering request | 403 | `pods "<pod>" is forbidden: namespace "<ns>" is JIT-enabled and requires an approved WorkloadAccessRequest covering the pod for "<verb>"; file one with "kubectl access request"` |
| Request pending | 403 | `... request "<name>" is pending approval; ask an approver in "<ns>" to approve it` |
| Expired | 403 | `... request "<name>" expired at <time>; file a new request` |
| Revoked or completed | 403 | `... request "<name>" was <revoked|completed>; file a new request` |
| Session limit reached | 403 | `... request "<name>" has reached its session limit of <N>; file a new request or ask an approver to raise the limit` |
| Verb not in request | 403 | `... request "<name>" does not allow "<verb>"; update the request or file a new one` |
| Target not in request | 403 | `... request "<name>" does not cover pod "<pod>"; add it with "kubectl access update"` |
| Self-approval | 403 | `approval refused: the approver must be a different account from the requester; ask another approver` |
| Cross-namespace approval | 403 | `approval refused: you hold no approval rights in namespace "<ns>"; ask an approver of that namespace` |
| Node approval scope | 403 | `node approval refused: no pod from namespace "<ns>" runs on node "<node>"; a cluster operator must approve` |
| Policy violation | 422 | `request refused by namespace policy: <rule>` (names the rule: session limit required, max duration M, verb V disallowed, node targets disallowed) |
| Duration out of range | 422 | `duration must be greater than 0 and at most 8h (got <d>)` |
| Multi-namespace | 422 | `a request covers exactly one namespace; file one request per namespace` |
| Recording unavailable | 503 | `session refused: the recording store is unavailable; retry later or contact the cluster operator` |
| Recording setup failed | 503 | `session refused: recording could not be started; retry later` |
| Apiserver cache not synced | 503 | `session refused: workload access state is still loading after restart; retry in a few seconds` |
| Standing RBAC missing for non-JIT namespace | 403 | Unchanged standard Forbidden message (SC-007) |

Every refusal above has a test in the integration suite (SC-010).

## Update semantics

- `spec` changes on an Active request take effect immediately (FR-019). Open sessions are not interrupted.
- Each change appends an update event with a field diff (FR-020).
- Duration may be increased or decreased, but the total must not exceed 8 h (FR-018, US4 AS2).
- Updates to Revoked, Completed, Expired or Denied requests are refused with: `request "<name>" has ended; file a new request`.

## Status

`status` is written only by the apiserver and controller. Clients see the status fields listed in the data model.

## Versioning

Alpha group version `v1alpha1` only. Conversion between internal and external versions is generated (`make update`). No conversion webhook. Breaking changes are allowed in Alpha.

## Metrics (FR-047)

Exposed on the kube-apiserver and kube-controller-manager metrics endpoints:

| Metric | Type | Labels |
|--------|------|--------|
| `workloadaccess_requests_total` | counter | `outcome` (approved, denied, revoked, completed, expired, escalated) |
| `workloadaccess_approval_latency_seconds` | histogram | `escalated` (true/false) |
| `workloadaccess_active_sessions` | gauge | none |
| `workloadaccess_recording_bytes_total` | counter | `verb` |
| `workloadaccess_session_refusals_total` | counter | `cause` (the cause strings above) |

Metric labels use the cause and outcome vocabulary only, never user names or namespaces (privacy and cardinality).

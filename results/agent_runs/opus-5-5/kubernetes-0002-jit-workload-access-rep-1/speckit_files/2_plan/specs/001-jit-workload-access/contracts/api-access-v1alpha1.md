# Contract: `access.k8s.io/v1alpha1` REST API

Served when gate `WorkloadAccessRequests` is on and `--runtime-config=access.k8s.io/v1alpha1=true`. Field schemas: [data-model.md](../data-model.md).

## Resources

| Path (under `/apis/access.k8s.io/v1alpha1`) | Verbs | Notes |
|---|---|---|
| `namespaces/{ns}/workloadaccessrequests` | create, list, watch, deletecollection | `create`: requester stamped from caller; `spec.requester` input ignored. |
| `namespaces/{ns}/workloadaccessrequests/{name}` | get, update, patch, delete | Spec changes only by requester. Delete subject to retention protection. |
| `.../{name}/status` | get, update, patch | Controller only (RBAC). |
| `.../{name}/approval` | get, update, patch | Body: `WorkloadAccessRequest` with `status.approvalRequest` (write-only input field, not persisted) — see below. |
| `.../{name}/token` | create | Body/response: `authentication.k8s.io/v1 TokenRequest`. |
| `namespaces/{ns}/workloadaccessrecordings` | list, watch | Recording-reader role. |
| `namespaces/{ns}/workloadaccessrecordings/{name}` | get | Create/delete: apiserver/controller only; update always rejected. |
| `namespaces/{ns}/workloadaccesspolicies[/default]` | create, get, list, watch, update, patch, delete | Name must be `default`. |

Short names: `war` (requests), `warec` (recordings), `wap` (policies). Category `all` is **not** used.

Printer columns (requests): `REQUESTER`, `TARGETS`, `VERBS`, `DURATION`, `SEVERITY`, `MAX-SESSIONS`, `STATE` (derived phase), `AGE`.

## Approval subresource input

```yaml
apiVersion: access.k8s.io/v1alpha1
kind: WorkloadAccessRequest
metadata: {name: inc-4821, namespace: payments}
status:
  approvalRequest:
    decision: Approve | Deny | Revoke | ApproveAmendment | DenyAmendment
    generation: 3          # must equal current metadata.generation
    message: "ok, go"      # optional, ≤1024, stored in approvals[]
```

Server effects:

| Decision | Allowed from | Effect |
|---|---|---|
| `Approve` | Pending | `Approved=True`, `firstApprovalTime=now`, `approvedScope=spec`, `approvedGeneration`, append approval record. |
| `Deny` | Pending | `Denied=True` (terminal). |
| `Revoke` | Pending, Active | `Revoked=True` reason `RevokedByApprover` (terminal). |
| `ApproveAmendment` | Active + `AmendmentPending=True` | `approvedScope=spec`; duration still capped at `firstApprovalTime+8h`. |
| `DenyAmendment` | Active + `AmendmentPending=True` | `AmendmentPending=False` reason `Denied`. |

Authorization in the handler (beyond RBAC `update` on `workloadaccessrequests/approval`): research R-3. Errors:

| Condition | HTTP | Message |
|---|---|---|
| Caller is requester | 403 | `self-approval is not allowed: you (<user>) filed this request; ask another approver in namespace <ns>` |
| Identity incomparable | 403 | `cannot verify approver is not the requester: identity has neither UID nor username` |
| Node target, namespace-only rights | 403 | `request targets node <n>; node targets need cluster-scoped 'approve' on workloadaccessrequests.access.k8s.io (namespace admin rights are not sufficient)` |
| Service account without explicit grant | 403 | `service accounts cannot approve workload access requests unless granted cluster-scoped 'approve' on workloadaccessrequests/serviceaccount-approval` |
| Generation mismatch | 409 | `request changed since you reviewed it (generation <a> → <b>); re-read with 'kubectl access describe' and approve again` |
| Terminal request | 409 | `request is <Denied|Revoked|Expired>; ended requests cannot be approved — file a new request` |
| Grant-credential caller | 403 | `grant credentials can only open sessions` |

## Main resource update rules

- Spec change by non-requester: 403 `only the requester (<user>) can change this request; use 'kubectl access revoke' to end it`.
- Spec change on terminal request: 422 `request is <state>; file a new request`.
- Policy/ceiling violations (admission, CREATE and UPDATE): 422 naming the field, e.g. `spec.duration: 12h exceeds the maximum 4h set by WorkloadAccessPolicy payments/default`; `spec.maxSessions: required by WorkloadAccessPolicy payments/default (requireMaxSessions: true)`; `spec.verbs[1]: "portforward" is not in allowedVerbs [exec] of WorkloadAccessPolicy payments/default`; `spec.targets[0]: Node targets are disabled (cluster setting|WorkloadAccessPolicy payments/default)`.
- Delete during protection: 403 `request has recordings retained until <time>; deletion requires cluster-scoped 'delete' on workloadaccessrequests/retention-override`. Delete while active: 409 `request is active; revoke it first`.

## Token subresource

`POST .../{name}/token` with `TokenRequest{spec: {}}` (audiences and expiration are server-chosen; client values other than empty → 422). Response `status.token`, `status.expirationTimestamp`. Errors: non-requester 403 `only the requester can obtain a grant credential for this request`; not active 409 `request is <state>; grant credentials are issued only for active requests`. Token format: [grant-credential.md](./grant-credential.md).

## Pod session endpoints (existing, behaviour added)

`pods/exec`, `pods/attach`, `pods/portforward` keep their existing paths and options. Added behaviour when a covering request exists (gate on): see [authorization.md](./authorization.md) §Session admission.

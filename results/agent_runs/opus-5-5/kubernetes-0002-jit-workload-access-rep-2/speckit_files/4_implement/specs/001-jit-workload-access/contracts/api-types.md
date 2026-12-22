# Contract: `workloadaccess.k8s.io/v1alpha1` REST API

The fields and their rules are in [../data-model.md](../data-model.md). This file fixes the HTTP surface, object shapes and error contract.

The API is served only when both of these are set:

- `--feature-gates=WorkloadAccessRequests=true` on kube-apiserver and kube-controller-manager
- `--runtime-config=workloadaccess.k8s.io/v1alpha1=true`

## Endpoints

Base path: `/apis/workloadaccess.k8s.io/v1alpha1/namespaces/{ns}`

| Method & path | Verb (RBAC) | Body → Response | Notes |
|---------------|-------------|-----------------|-------|
| `POST   /workloadaccessrequests` | `create` | `WorkloadAccessRequest` → same | `spec.requester` is overwritten from the caller. Policy is enforced. |
| `GET    /workloadaccessrequests[/{name}]` | `get`/`list`/`watch` | → `WorkloadAccessRequest[List]` | Server-side table columns: `PHASE, REQUESTER, TARGETS, VERBS, REMAINING, SEVERITY, INCIDENT, REASON, AGE`. |
| `PUT/PATCH /workloadaccessrequests/{name}` | `update`/`patch` | `WorkloadAccessRequest` → same | Spec changes are allowed only for the requester. Narrowing applies immediately. Expansion sets `ExpansionPending`. |
| `DELETE /workloadaccessrequests/{name}` | `delete` | → `Status` | Ends access the same way revocation does. Recordings are kept. |
| `PUT    /workloadaccessrequests/{name}/status` | `update` on `.../status` | → `WorkloadAccessRequest` | System only: kube-apiserver loopback and the controller. The strategy enforces append-only sessions and immutable approval fields. |
| `POST   /workloadaccessrequests/{name}/approval` | `create` on `.../approval` | `WorkloadAccessApproval` → `WorkloadAccessRequest` | Approve or Deny. For node targets the caller also needs cluster-scoped `approve` on `nodetargets`. |
| `POST   /workloadaccessrequests/{name}/revocation` | `create` on `.../revocation` | `WorkloadAccessRevocation` → `WorkloadAccessRequest` | The requester may always revoke their own request (`done`). Anyone else needs `create` on `.../approval` in the namespace as well. |
| `POST   /workloadaccessrequests/{name}/credential` | `create` on `.../credential` | `WorkloadAccessCredential` → same with `status.token` | Requester only, while Active. |
| `POST/GET/PUT/PATCH/DELETE /workloadaccesspolicies[/default]` | standard | `WorkloadAccessPolicy` | Only the name `default` is accepted. |
| `GET    /workloadaccessrecordings[/{name}]` | `get`/`list`/`watch` | → `WorkloadAccessRecording[List]` | Label selectors `workloadaccess.k8s.io/request-uid`, `workloadaccess.k8s.io/session`. |
| `POST   /workloadaccessrecordings` | `create` | | Only `system:apiserver`. Anyone else gets 403. |
| `PUT/PATCH /workloadaccessrecordings/{name}` | — | | Always `422 Invalid: WorkloadAccessRecording objects are immutable`. |
| `DELETE /workloadaccessrecordings[/{name}]` | `delete`/`deletecollection` | | Only cluster-admin and the retention controller have this through RBAC. |

Unchanged core endpoints whose behaviour is extended in JIT namespaces: `pods/{name}/exec`, `pods/{name}/attach`, `pods/{name}/portforward` (see [authorization.md](./authorization.md)).

## Subresource bodies

```yaml
apiVersion: workloadaccess.k8s.io/v1alpha1
kind: WorkloadAccessApproval
spec:
  decision: Approve        # Approve | Deny (required)
  generation: 3            # required; must equal request metadata.generation, else 409
  message: "LGTM, INC-4821" # optional, ≤1024
```

```yaml
apiVersion: workloadaccess.k8s.io/v1alpha1
kind: WorkloadAccessRevocation
spec:
  message: "incident closed"   # optional, ≤1024
```

```yaml
apiVersion: workloadaccess.k8s.io/v1alpha1
kind: WorkloadAccessCredential
spec: {}                      # no client-settable scope (FR-040)
status:                       # response only
  token: k8swac.AbC....xyz
  credentialID: c-7f3a9e
  expirationTimestamp: "2026-12-13T03:31:00Z"   # hard max; live state may end it sooner
```

## Example request

```yaml
apiVersion: workloadaccess.k8s.io/v1alpha1
kind: WorkloadAccessRequest
metadata:
  generateName: inc-4821-
  namespace: payments
spec:
  targets:
  - kind: Pod
    name: payments-api-7f9c
  verbs: [exec]
  duration: 30m
  maxSessions: 1
  reason: "INC-4821 latency"
  incidentRef: INC-4821
  severity: sev2
status:                        # after approval
  phase: Active
  approvedScope: {targets: [{kind: Pod, name: payments-api-7f9c}], verbs: [exec], duration: 30m, maxSessions: 1}
  approval:
    approver: {username: lead@example.com, uid: "u-22"}
    approvedAt: "2026-12-12T03:01:00Z"
    approvedGeneration: 1
  expiresAt: "2026-12-12T03:31:00Z"
  sessionCount: 1
  sessions:
  - {number: 1, user: eng@example.com, verb: exec, target: {namespace: payments, pod: payments-api-7f9c, container: app}, startTime: "2026-12-12T03:02:10Z", recordingPrefix: "9c1e...-s00001"}
```

## Error contract (messages are part of the contract and tested verbatim)

| Situation | HTTP | Message |
|-----------|------|---------|
| Self-approval | 403 | `approval refused: the approver (<user>) is the requester; a different person must approve` |
| Node target approved without cluster permission | 403 | `approval refused: node targets require cluster-level approval (verb "approve" on nodetargets.workloadaccess.k8s.io "<node>")` |
| Approving a terminal request | 409 | `approval refused: request is <Phase>; denied, expired and revoked requests are final` |
| Stale generation on approval | 409 | `approval refused: request changed since generation <n> (now <m>); review the new diff and approve again` |
| Non-requester spec change | 403 | `only the requester (<username>) may change a workload access request; approvers may approve, deny or revoke it` |
| Policy requires a session limit | 422 | `spec.maxSessions: Required value: namespace policy "default" requires a session limit` |
| Duration over the cap | 422 | `spec.duration: Invalid value: "4h": must not exceed 2h (namespace policy "default")` or `... 8h (cluster maximum)` |
| Verb not allowed by policy | 422 | `spec.verbs[0]: Unsupported value: "port-forward": namespace policy "default" allows: "exec"` |
| Node target disallowed by policy | 422 | `spec.targets[0].kind: Forbidden: namespace policy "default" disallows node targets` |
| `port-forward` with a node target | 422 | `spec.verbs[1]: Invalid value: "port-forward": node targets allow only exec and attach` |
| Credential requested by a non-requester or for an inactive request | 403 / 409 | `credentials can only be issued to the requester (<username>) of an Active request` |
| Policy max above 8h | 422 | `spec.maxDuration: Invalid value: "12h": must not exceed the cluster maximum of 8h` |

Messages for refused sessions are listed in [authorization.md](./authorization.md).

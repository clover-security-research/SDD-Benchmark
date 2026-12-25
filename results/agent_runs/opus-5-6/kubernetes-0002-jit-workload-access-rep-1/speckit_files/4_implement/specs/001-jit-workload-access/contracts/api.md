# Contract: HTTP API

Base path: `/apis/workloadaccess.k8s.io/v1alpha1`. Served only with the feature gate on and the version enabled through `--runtime-config`. Fields are defined in [data-model.md](../data-model.md).

## Endpoints

| Resource | Verbs |
|---|---|
| `workloadaccessrequests` (short name `war`) | create, get, list, watch, update, patch, delete, deletecollection |
| `workloadaccessrequests/status` | get, update, patch (controller identities only) |
| `workloadaccessrequests/approval` | create |
| `workloadaccessrequests/revocation` | create |
| `workloadaccessrequests/token` | create |
| `workloadaccessrecordings` | get, list, delete, deletecollection |
| `workloadaccesspolicies` | all standard verbs |
| `workloadaccessnodedelegations` | all standard verbs |

- Listing recordings never returns `data`. Watch, create and update are not served.
- Deleting requests or recordings returns 403 unless the caller is the controller and retention has ended, or the namespace is terminating.

## Filing

```yaml
apiVersion: workloadaccess.k8s.io/v1alpha1
kind: WorkloadAccessRequest
metadata:
  generateName: checkout-
  namespace: payments
spec:
  targets:
  - kind: Deployment
    name: checkout
  verbs: [exec]
  durationSeconds: 3600
  reason: "Checkout latency, connection pool exhausted"
  incidentRef: INC-4821
  severity: sev1
  maxSessions: 1
```

Any client-supplied `status` is discarded. Rejected if the namespace is not in JIT mode, the caller is not a human identity, the policy is violated, or a Pod target is a node debug environment.

## Approval

`POST .../workloadaccessrequests/{name}/approval`

```yaml
apiVersion: workloadaccess.k8s.io/v1alpha1
kind: WorkloadAccessReview
decision: Approve        # or Deny
requestUID: 7f0c…        # required
generation: 3            # required; metadata.generation the approver reviewed
message: "ok for INC-4821"
```

Applies to the pending request or, if Active, the pending amendment. Checks run in one transaction:

1. Verb `approve` on `workloadaccessrequests/approval` in the namespace.
2. The approver is human, and is not the requester.
3. UID and generation match.
4. The request, or its amendment, is still pending; the namespace is still in JIT mode.
5. The current policy is satisfied.
6. For every Node target in the resulting scope: it is delegated to the namespace **and** runs at least one non-debug pod of the namespace, or the approver holds `approve` cluster-wide.

Policy and node rules (5 and 6) do not apply to Deny. `message` is optional, at most 1024 bytes, with the same character rules as `reason`.

## Revocation

`POST .../{name}/revocation` with `WorkloadAccessRevocation {requestUID, message}`. Allowed for the requester, or anyone with verb `revoke` on `workloadaccessrequests/revocation`. Repeating it on a revoked request succeeds.

## Token

`POST .../{name}/token` with an empty `WorkloadAccessGrant`. The response carries `status.token` and `status.expirationTimestamp`. Requester only, Active requests only. The token cannot be read again.

## Errors

| Case | Code | Reason |
|---|---|---|
| Invalid content or policy violation | 422 | `Invalid` |
| Self-approval, non-human approver, not the owner, missing permission, final state | 403 | `Forbidden` |
| Stale UID or generation | 409 | `Conflict` |
| Session limit or recording storage limit reached | 403 | `Forbidden` |
| State cannot be confirmed, or recording cannot be started | 503 with `Retry-After` | `ServiceUnavailable` |

Every message states the cause and the next step. Example: `session limit of 1 is exhausted for request "checkout-x7k2p"; file a new request or ask for an amendment`.

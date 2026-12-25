# Contract: Identity, Authorization and Admission

## Authorizer mode `WorkloadAccess`

Example: `--authorization-mode=Node,WorkloadAccess,RBAC`, or type `WorkloadAccess`, name `workloadaccess`, in the authorization config file.

Startup and reload fail with a specific error if:

- the `WorkloadAccessRequests` gate is off;
- the mode is listed after RBAC, ABAC, AlwaysAllow or AlwaysDeny;
- `workloadaccess.k8s.io/v1alpha1` is not enabled;
- the `WorkloadAccess` admission plugin is disabled.

The API and admission checks run at startup only, since neither can change on reload.

| Input | Decision |
|---|---|
| Not `get`/`create` on `pods/exec`, `pods/attach`, `pods/portforward` | NoOpinion |
| Namespace not in JIT mode | NoOpinion |
| Requester matches exactly, request effectively Active, limit not used up, verb and pod covered by `status.approved` | Allow |
| Otherwise | NoOpinion, with a reason naming the caller's own closest request, if any |
| State cannot be read | NoOpinion with the "state unavailable" error, returned as 503 if no later authorizer allows |

It never returns Deny, so RBAC behaves as today. SubjectAccessReview has no side effects. SelfSubjectRulesReview reports `incomplete` in JIT namespaces.

## Grant token guard

Always first in the chain when the gate is on, regardless of configured modes. For identities `system:workload-access-grant:*`:

- covered session of the token's own request: Allow;
- state unavailable: Deny with the "state unavailable" error;
- anything else: Deny.

Grant tokens authenticate only on the three pod session subresources. Everywhere else, including TokenReview, discovery and reading the pod, they are invalid credentials (401). A terminal service must therefore open the stream directly, for example with client-go `remotecommand`; `kubectl exec` reads the pod first and will not work with only a grant token.

## Handler decision

For each exec, attach or port-forward connection, with the gate on:

| Situation | Result |
|---|---|
| Pod is a node debug environment, and the caller is not its requester with an active request covering the node, or the verb is port-forward | 403 for every user, including `system:masters` |
| A covering request exists | Reserve, record, connect. Failure refuses; no fallback |
| No covering request; other authorizers allow | Connect as today. In JIT namespaces, annotate and count as standing access |
| Neither | 403 |

`pods/proxy` to a debug environment is always refused.

## Roles

Added only while the gate is on.

| Role | Requests | Sub-resources | Recordings | Policies |
|---|---|---|---|---|
| `view` | get, list, watch | – | – | get, list, watch |
| `edit` | as `view` | – | – | as `view` |
| `admin` | as requester | approval: create, approve. revocation: create, revoke. token: create | get, list | all |
| `workload-access-requester` | create, get, list, watch, update, patch | revocation: create. token: create | – | get, list, watch |
| `workload-access-approver` | get, list, watch | approval: create, approve. revocation: create, revoke | – | get, list, watch |
| `workload-access-recording-reader` | get, list, watch | – | get, list | – |

The three new roles are ClusterRoles intended for RoleBindings. Bound cluster-wide, the last two also satisfy the cluster-wide node approval and recording rules. No role grants write access to delegations; only `cluster-admin` has it.

Ownership still applies: holding `update` does not allow changing another person's request.

## Admission plugin `WorkloadAccess`

On by default; does nothing while the gate is off.

- **Pods, create**: the annotation `workloadaccess.k8s.io/debug-environment` is accepted only from the workload access controller, and only on a pod that still has the exact debug shape after mutation.
- **Pods, update**: the annotation cannot be added, changed or removed. Debug pods cannot be changed through any subresource except `status` by their node and lifecycle updates by system components.
- **Namespaces**: adding, changing or removing `workloadaccess.k8s.io/mode` requires `update namespaces` cluster-wide.

PodSecurity exempts a pod only when all of these hold: gate on, user is exactly `system:serviceaccount:kube-system:workload-access-controller`, exact debug shape. No PodSecurity configuration defaults change.

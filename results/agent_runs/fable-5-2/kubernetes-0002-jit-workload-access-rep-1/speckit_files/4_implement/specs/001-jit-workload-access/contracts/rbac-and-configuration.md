# Contract: roles, flags and operator configuration

## Enabling (FR-063, FR-064) — all four are required

1. `--feature-gates=WorkloadAccessRequests=true` on kube-apiserver and kube-controller-manager.
2. `--runtime-config=access.k8s.io/v1alpha1=true` on kube-apiserver.
3. `WorkloadAccess` as the **last** entry of `--authorization-mode` (or of the
   `AuthorizationConfiguration` file). Startup fails if it is present with the gate off, or not last.
4. Per namespace: label `access.k8s.io/workload-access: enabled`.

With any of 1–3 missing, no access is granted by this feature and no grant credential authenticates.

## Flags

| Component | Flag | Default | Meaning |
|---|---|---|---|
| kube-apiserver | `--workload-access-recording-max-session-bytes` | `4Mi` | Per-session recording bound |
| kube-apiserver | `--workload-access-recording-max-namespace-bytes` | `64Mi` | Per-namespace bound |
| kube-apiserver | `--workload-access-recording-max-total-bytes` | `512Mi` | Cluster bound |
| kube-controller-manager | `--workload-access-recording-retention` | `720h` | Kept after the request ends, then request and recordings are deleted (FR-048) |
| kube-controller-manager | `--workload-access-node-debug-image` | *(none)* | Image for node debugging pods. Unset ⇒ node targets cannot be provisioned (condition on the request says so) |
| kube-controller-manager | `--workload-access-node-debug-profile` | `general` | `general` or `sysadmin` (as in `kubectl debug`) |
| kube-controller-manager | `--workload-access-notification-kubeconfig` | *(none)* | Receiver endpoint and credentials (FR-059) |

Controller name: `workload-access-controller` (in `--controllers`, enabled by default when the gate is on).

## Roles (present only when the gate is on)

| ClusterRole | Rules (group `access.k8s.io`) | How it is used |
|---|---|---|
| `workload-access-requester` | `workloadaccessrequests`: create, get, list, watch, update, patch; `…/completion`, `…/grantcredential`: create; `workloadaccesspolicies`: get, list, watch | Bound per namespace |
| `workload-access-recording-reviewer` | `workloadaccessrequests`: get, list, watch; `…/recording`: get | Bound per namespace |
| `workload-access-node-approver` | `workloadaccessrequests`: get, list, watch; `…/nodeapproval`: create | Bound by the cluster operator only (no aggregated role holds it, so namespace admins cannot bind it) |
| aggregated into `admin` | everything in requester and recording-reviewer; `…/approval`, `…/revocation`: create; `workloadaccessrequests`: delete; `workloadaccesspolicies`: all verbs | G3 |
| aggregated into `view` (hence `edit`) | `workloadaccessrequests`, `workloadaccesspolicies`: get, list, watch | FR-045. Not `…/recording` (FR-044) |
| `system:controller:workload-access-controller` | requests: get, list, watch, delete; `…/status`: update, patch; `…/recording`: delete (cluster-wide); delegations, policies: get, list, watch; namespaces, nodes, leases: get, list, watch; pods in `kube-workload-access` (Role): create, get, list, watch, delete; events: create, patch | |
| `system:controller:namespace-controller` (existing) | + `workloadaccessrequests/recording`: delete | So namespace deletion can finish |

Not granted to anyone by default: `nodeaccessdelegations` (any verb), `workloadaccessrequests/status`
(except the controller), `workloadaccessrequests/nodeapproval` (except via the node-approver role),
`workloadaccessrequests/recording` delete, anything in namespace `kube-workload-access`.

What RBAC cannot express is enforced in the handlers: requester-only update/completion/credential,
human and not-the-requester approval, delegation for node approval, retention on delete.

## Reserved names

- Namespace `kube-workload-access` (system; requests and opt-in are rejected there).
- Username prefix `system:workload-access-grant:` and group `system:workload-access-grants`.
- Label `access.k8s.io/workload-access`; labels `access.k8s.io/request-*`, `access.k8s.io/node` on debugging pods.
- Bearer token prefix `k8s-wag-v1.`.

## Operator guidance shipped with the feature (docs follow-up, outside this repository)

- Migration: remove standing `pods/exec|attach|portforward` from opted-in namespaces (the built-in `edit`
  and `admin` roles include them); sessions through standing access are neither recorded nor limited.
- Encrypt `workloadaccessrecordingchunks.access.k8s.io` at rest; consider a separate etcd via
  `--etcd-servers-overrides`.
- Audit policy: `Metadata` level for `workloadaccessrequests/grantcredential` and `…/recording`.
- Use `node-restriction.kubernetes.io/` labels in `NodeAccessDelegation` selectors.

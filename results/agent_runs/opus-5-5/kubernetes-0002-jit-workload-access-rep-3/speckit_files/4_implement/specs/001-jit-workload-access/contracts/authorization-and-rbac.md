# Contract: Authorization configuration and built-in RBAC

## Enabling the authorizer (FR-001)

Structured config (`--authorization-config`):

```yaml
apiVersion: apiserver.config.k8s.io/v1
kind: AuthorizationConfiguration
authorizers:
  - type: Node
    name: node
  - type: WorkloadAccess        # new type; must be unique; rejected if feature gate is off
    name: workloadaccess   # built-in authorizers must be named after their type, lowercased
  - type: RBAC
    name: rbac
```

Or the legacy flag: `--authorization-mode=Node,WorkloadAccess,RBAC`.

Validation: `WorkloadAccess` may appear at most once and takes no type-specific options. If it is
configured while the `WorkloadAccessRequests` gate is off, startup fails with
`authorizer type "WorkloadAccess" requires feature gate WorkloadAccessRequests`.

## Authorizer decision table (FR-003, FR-025)

| Input | Decision |
|---|---|
| Resource is not `pods` with subresource `exec`/`attach`/`portforward`, or verb not in {create, get} | NoOpinion |
| Namespace not labelled `access.k8s.io/mode=jit` and not `workload-access-system` | NoOpinion |
| Informers not synced | NoOpinion, reason `workload access view not yet synced; retry` |
| An Approved, unexpired request exists for this user (or this grant identity's request UID) whose `approvedScope` covers pod + verb | **Allow** |
| Otherwise | NoOpinion, reason `namespace "<ns>" requires just-in-time access; file a request with 'kubectl access request -n <ns> ...'` |

It never returns Deny. The session gate re-checks every Allow against etcd before any byte is streamed.

## Additional authorization checks performed in-process

| Check | Attributes | Used by |
|---|---|---|
| Node target approval | verb `approve`, group `access.k8s.io`, resource `nodetargets`, namespace `""`, name `<node>` → `pool:<label>` → `""` | approve handler |
| Early deletion of requests/recordings | verb `delete`, group `access.k8s.io`, resource `workloadaccessrecordings`, namespace `""` | admission plugin `WorkloadAccess` |

## Built-in ClusterRoles (bootstrap policy, only when the gate is enabled)

```yaml
# workload-access-requester (bind per namespace with a RoleBinding)
- apiGroups: [access.k8s.io]
  resources: [workloadaccessrequests]
  verbs: [create, get, list, watch, update, patch]
- apiGroups: [access.k8s.io]
  resources: [workloadaccessrequests/done, workloadaccessrequests/token]
  verbs: [create]
- apiGroups: [access.k8s.io]
  resources: [workloadaccesspolicies]
  verbs: [get]

# aggregated into admin (rbac.authorization.k8s.io/aggregate-to-admin: "true")
- apiGroups: [access.k8s.io]
  resources: [workloadaccessrequests/approve, workloadaccessrequests/deny, workloadaccessrequests/revoke]
  verbs: [create]
- apiGroups: [access.k8s.io]
  resources: [workloadaccessrecordings]
  verbs: [get, list, watch]
- apiGroups: [access.k8s.io]
  resources: [workloadaccesspolicies]
  verbs: [create, get, update, patch, delete]

# aggregated into view (and therefore edit/admin)
- apiGroups: [access.k8s.io]
  resources: [workloadaccessrequests, workloadaccesspolicies]
  verbs: [get, list, watch]

# workload-access-recording-reader (explicit grant for replay)
- apiGroups: [access.k8s.io]
  resources: [workloadaccessrecordings]
  verbs: [get, list, watch]

# workload-access-node-approver (bind cluster-wide via ClusterRoleBinding; optionally restrict resourceNames)
- apiGroups: [access.k8s.io]
  resources: [nodetargets]
  verbs: [approve]
```

Explicitly **not** granted to any namespace role: `delete` on requests or recordings, any write on
recordings, `/status`, `approve` on `nodetargets`.

Controller roles: `system:controller:workload-access-request-controller` and
`system:controller:workload-access-node-debug` (the second is bound by the operator inside
`workload-access-system`; see [../quickstart.md](../quickstart.md)).

The `testdata/cluster-roles-featuregates.yaml` and `cluster-role-bindings-featuregates.yaml` golden files are
updated.

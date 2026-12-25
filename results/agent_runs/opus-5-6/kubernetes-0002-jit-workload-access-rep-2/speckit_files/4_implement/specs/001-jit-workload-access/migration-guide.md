# Moving to Just-in-Time Workload Access

**Draft for `kubernetes/website`.** Feature state: Kubernetes v1.39, alpha, off by default (`WorkloadAccessRequests`).
Flags and defaults are in [operator-config.md](./contracts/operator-config.md); the API is in [api.md](./contracts/api.md).

The feature lets people ask for `exec`, `attach` and `port-forward` for a limited time and records what they do. It only ever
**adds** access. Whoever may open sessions today still may, unrecorded, until you take that permission away. Steps 2 to 4 are
therefore the actual migration; the rest is preparation and care afterwards.

Commands below need cluster admin rights, `jq`, and `kubectl` 1.39 with `export KUBECTL_ACCESS=1` for `kubectl access`.

## 1. Prerequisites

**Individual identities.** Approval by a second person means nothing if two people share a user. Each person needs their own
username. Service accounts, nodes and other `system:` users can neither file nor decide, and impersonated callers (`--as`)
cannot open sessions.

**Encryption at rest.** Recordings contain everything that was typed and displayed, passwords included. List the group in the
[encryption configuration](https://kubernetes.io/docs/tasks/administer-cluster/encrypt-data/) of all API servers *before* the
first session:

```yaml
resources:
- resources: ["*.access.k8s.io"]
  providers:
  - kms: {apiVersion: v2, name: KMS_NAME, endpoint: unix:///run/kms.sock}
  - identity: {}
```

**etcd size.** Recordings use up to 512 MiB in the whole cluster by default, 256 MiB per namespace and 64 MiB per session,
for 30 days. At the cluster or namespace limit new sessions are refused and running ones closed; nothing is dropped to make
room. Check that etcd's quota (2 GiB unless set) has that much to spare. An interactive shell writes less than one object per
second.

**A separate etcd** for the content is recommended in production, so that recordings cannot compete with the cluster's state:

```text
--etcd-servers-overrides=access.k8s.io/workloadaccessrecordingchunks#https://etcd-recordings:2379
```

Set it before the feature is enabled. Changing it later does not move what is already stored.

**Upgrade first, enable afterwards.** Bring *all* API servers and controller managers to 1.39 with the feature off, then enable
it on the API servers, then on the controller managers:

```text
kube-apiserver
  --feature-gates=WorkloadAccessRequests=true
  --runtime-config=access.k8s.io/v1alpha1=true
  --authorization-mode=Node,RBAC,WorkloadAccess     # last
kube-controller-manager
  --feature-gates=WorkloadAccessRequests=true
```

While servers differ, those without the feature refuse the sessions that others allow, and do not know the API. Limits and
retention must be the same on all API servers.

**Audit policy.** Log `pods/exec`, `pods/attach` and `pods/portforward` at least at level `Metadata`. Step 2 depends on it.

## 2. Find who can open sessions

A session needs `create` on `pods/exec`, `pods/attach` or `pods/portforward`; `get` is enough for some clients. The built-in
`cluster-admin`, `admin` and `edit` roles have them, and so has every role with a matching wildcard.

List the roles, including custom ones:

```bash
kubectl get clusterroles,roles -A -o json | jq -r '
  def has($list; $names): any(($list // [])[]; IN($names[]));
  .items[]
  | select(any((.rules // [])[];
      has(.apiGroups; ["", "*"]) and has(.verbs; ["create", "get", "*"]) and
      has(.resources; ["*", "*/exec", "*/attach", "*/portforward", "pods/*", "pods/exec", "pods/attach", "pods/portforward"])))
  | "\(.kind)\t\(.metadata.namespace // "-")\t\(.metadata.name)"' | sort > /tmp/session-roles
```

Then who has them. Group bindings show up as `Group`; ask your identity provider for the members. Remember
`system:authenticated` and `system:serviceaccounts`.

```bash
kubectl get clusterrolebindings,rolebindings -A -o json | jq -r --rawfile roles /tmp/session-roles '
  ($roles | split("\n") | map(select(. != ""))) as $roles
  | .items[] | . as $b
  | (if .roleRef.kind == "Role" then .metadata.namespace else "-" end) as $ns
  | select($roles | index("\($b.roleRef.kind)\t\($ns)\t\($b.roleRef.name)"))
  | (.subjects // [])[]
  | "\($b.metadata.namespace // "ALL NAMESPACES")\t\(.kind)\t\(.namespace // "-")/\(.name)\t\($b.roleRef.name)\t\($b.metadata.name)"' | sort
```

This covers RBAC only. Look through webhook and ABAC authorizers separately, and check single users with

```bash
kubectl auth can-i create pods --subresource=exec -n NAMESPACE --as=USER --as-group=GROUP
```

(`create pods/exec` would ask about a pod with the name `exec`.) This shows standing access only: requests give nothing to
impersonated callers. Asked by the users themselves with the name of a pod, it includes their active requests.

**From the audit log.** In a namespace in JIT mode, sessions that were allowed by other means than a request carry the
annotation `access.k8s.io/standing-access: "true"`. You can label a namespace and leave all roles as they are: nobody loses
anything, and the log tells who still uses standing access:

```bash
kubectl label namespace NAMESPACE access.k8s.io/mode=jit
jq -r 'select(.annotations["access.k8s.io/standing-access"] == "true")
  | [.requestReceivedTimestamp, .user.username, .objectRef.namespace, .objectRef.name, .objectRef.subresource] | @tsv' audit.log
```

Keep that query as an alert after the migration.

## 3. Take the standing access away

RBAC has no deny rules, so `edit` and `admin` cannot be reduced for one namespace. Replace the bindings by a role without
session access. This one lets a team operate its workloads:

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: operate-without-sessions
rules:
- apiGroups: [""]
  resources: [configmaps, services, persistentvolumeclaims]
  verbs: [create, update, patch, delete]
- apiGroups: [""]
  resources: [pods]                     # to restart them; creating them is another route to a shell, see step 4
  verbs: [delete]
- apiGroups: [""]
  resources: [pods/eviction]
  verbs: [create]
- apiGroups: [apps]
  resources: [deployments/scale, statefulsets/scale]
  verbs: [update, patch]
- apiGroups: [autoscaling]
  resources: [horizontalpodautoscalers]
  verbs: [create, update, patch, delete]
```

Bind it together with `view`, in each namespace:

```bash
kubectl -n NAMESPACE create rolebinding team-view --clusterrole=view --group=TEAM
kubectl -n NAMESPACE create rolebinding team-operate --clusterrole=operate-without-sessions --group=TEAM
kubectl -n NAMESPACE delete rolebinding OLD_BINDING
```

Do not give such a role a label like `rbac.authorization.k8s.io/aggregate-to-edit`, and do not copy the rules of `edit`: they
include `pods/exec` and most of what step 4 lists.

Keep a **break-glass** identity with `cluster-admin`, outside of daily use and with an alert on it. If nobody can approve, or
recordings cannot be stored, there is no other way in.

## 4. Close the other routes

Each of these gives the equivalent of a shell, without approval or recording. Check who has them with the script in step 2
after changing its list of resources and verbs.

| Permission | Why it matters |
|---|---|
| `patch`/`update` on `pods/ephemeralcontainers` | `kubectl debug` starts a container of the caller's choice in a running pod |
| `get`/`create` on `pods/proxy`, `services/proxy` | reaches any port of the pod through the API server, including debug endpoints |
| `create`/`update`/`patch` on pods, Deployments, StatefulSets, DaemonSets, ReplicaSets, Jobs, CronJobs, ReplicationControllers | the new pod runs any command, with the namespace's Secrets and service accounts. Leave it to the deployment pipeline |
| `impersonate` on users, groups, serviceaccounts | acts as somebody who still has access |
| `create` on `serviceaccounts/token`; reading Secrets with tokens | same, as a service account |
| `escalate`, `bind` on roles; `create`/`update` on role bindings | people can only grant what they have, but `admin` has `pods/exec` and can grant it |
| `patch`/`update` on `namespaces` | can remove the JIT label, which ends all approved access; new sessions are then refused, not opened |
| `get`/`create` on `nodes/proxy` | runs commands in every pod of the node through the kubelet, bypassing admission and audit |
| access to the kubelet port, the container runtime socket, SSH to nodes, etcd | bypasses the API server altogether |

A policy engine or a `ValidatingAdmissionPolicy` can restrict *what* may be changed where a role must keep a permission, for
instance only the image of a Deployment.

## 5. Bind requesters and approvers, and delegate nodes

Nobody gets these roles by default. RBAC does not let people grant what they do not have, so a namespace `admin` cannot bind
the requester role either; the operator does it at onboarding.

```bash
kubectl label namespace NAMESPACE access.k8s.io/mode=jit
kubectl -n NAMESPACE create rolebinding team-request --clusterrole=workload-access-requester --group=TEAM
kubectl -n NAMESPACE create rolebinding leads-approve --clusterrole=workload-access-approver --group=LEADS
kubectl -n NAMESPACE create rolebinding security-replay --clusterrole=workload-access-recording-reader --group=SECURITY
```

- Use `workload-access-approver` for leads, not `admin`, which has standing session access and can also approve.
- People can have both roles. Nobody can approve their own request.
- `workload-access-recording-reader` shows everything that was typed in the namespace. Give it to few.
- Only someone who may write namespaces can add the JIT label.

Limits per namespace are set by a `WorkloadAccessPolicy` named `default`, for example `maxDuration`, `maxSessions` and
`allowedVerbs`.

**Nodes.** Approving access to a node needs `approve` on `nodetargets.access.k8s.io` in a ClusterRoleBinding, in addition to
the approver role in the namespace where the request is filed. It is root on the node, so delegate it to those who run the nodes:

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: approve-node-access
rules:
- apiGroups: [access.k8s.io]
  resources: [nodetargets]
  verbs: [approve]
  resourceNames: [node-1]       # leave out for all nodes
```

It also needs `--workload-access-node-debug-image` on kube-controller-manager, with an image that has a shell and that you
trust, and `--allow-privileged` on the API servers. The pods run in the namespace `kube-workload-access`. Give nobody
write or session access there; recordings of node sessions are stored there too.

**Try it** before removing the old bindings: let a member file, a lead approve, and open a session. Then check the audit log: if
the session has the `standing-access` annotation, the member still has other access.

## 6. Offboarding

Removing somebody's role, or their group membership, does **not** end a request that is already approved. It stays usable
until it expires. When a person leaves or changes teams, disable the identity and revoke what is active:

```bash
kubectl get workloadaccessrequests -A -o json | jq -r --arg user USER '
  .items[] | select(.status.phase == "Active" or .status.phase == "Pending")
  | select(.status.requester.username == $user)
  | "\(.metadata.namespace) \(.metadata.name)"' |
while read -r namespace name; do kubectl access revoke -n "$namespace" "$name" --message=offboarding; done
```

Open sessions close within 30 seconds, and grant tokens of the request stop working.

Requests that this person *approved* stay valid as well. They have `.status.approval.approver.username`.

## 7. Keep the evidence

**Deleting a namespace deletes its requests and recordings**, whatever their retention. Export them first:

```bash
kubectl -n NAMESPACE get workloadaccessrequests,workloadaccessrecordings,workloadaccessrecordingchunks -o json > evidence.json
```

Treat the file like a password. Recordings of node sessions are in `kube-workload-access`, not in the namespace of the request,
and survive it.

Requests and recordings are deleted by themselves once `--workload-access-recording-retention` (30 days) has passed since the
request ended. To keep them longer, export them; longer retention needs more room in etcd. Before that, only someone with
delete permission in the whole cluster can delete them.

**Encryption keys.** Recordings cannot be rewritten, so the usual `kubectl replace` after a key rotation does not work for
`workloadaccessrecordingchunks`. Keep the old key in the configuration, after the new one, until the retention period has passed.
Recordings whose key is gone cannot be read.

## 8. Going back

**Restore the standing access first.** As soon as the feature is off, all approved access stops working, and those who relied on
it have none. Bind the old roles again in the namespaces that need them, then

1. optional: revoke what is active and wait until the debug pods in `kube-workload-access` are gone;
2. optional: export and delete the stored objects (below), since that needs the API;
3. turn the feature off on the controller managers, then on the API servers: remove `WorkloadAccess` from
   `--authorization-mode`, the `access.k8s.io/v1alpha1` runtime configuration and the feature gate together. An API server does not
   start if the mode is left without the others.

**What stops at once**, on each API server as it restarts:

- all sessions through that server, whether approved or not, as with every restart;
- access by request and by grant token; filing, deciding and replaying; `kubectl access`;
- escalation, notifications and the deletion of old recordings.

**What stays:**

- the access that roles give, unchanged, also in namespaces that have the JIT label. The label then does nothing;
- debug pods that were running, until their own deadline, which is the end of the approved time. Without the feature only
  people with `pods/exec` in `kube-workload-access` can use them. Delete them to be sure;
- role bindings to the `workload-access-*` roles, and these roles themselves. They grant nothing without the API;
- **objects in etcd**. Nothing cleans them up while the feature is off, not even deleting their namespace. If the feature is
  enabled again they reappear, expired requests as expired.

To clean up, while the feature is still on:

```bash
kubectl delete workloadaccessrecordings,workloadaccessrecordingchunks,workloadaccessrequests,workloadaccesspolicies -A --all
```

If it is already off, enable the API once more for this, or delete the keys below `/registry/access.k8s.io/` in etcd, including
the separate one. This is also necessary before downgrading to a version without the API, and before upgrading to one that
no longer has `v1alpha1`: alpha versions come without a conversion guarantee.

# Operator Guide: Just-in-Time Workload Access

Draft for kubernetes/website. Applies to feature gate `WorkloadAccessRequests` (Alpha, off by default).

With this feature, `exec`, `attach`, `port-forward` and node debugging in selected namespaces can require a request that somebody else has approved. Access ends by itself, and the sessions are recorded. It does not take away access that people already have: that is a separate step, described under [Migrating a namespace](#migrating-a-namespace).

## Enabling

The order matters. An API server without the feature neither records sessions nor protects node debug pods, so finish each step on all control plane nodes before the next one.

1. **All kube-apiservers**: turn on the gate and the API. The `WorkloadAccess` admission plugin is on by default; do not disable it.

   ```text
   --feature-gates=WorkloadAccessRequests=true
   --runtime-config=workloadaccess.k8s.io/v1alpha1=true
   ```

   The gate depends on `APIServerIdentity`, which is on by default.

2. **All kube-apiservers**: add the authorization mode. It must come before `RBAC`, `ABAC`, `AlwaysAllow` and `AlwaysDeny`; otherwise the API server does not start.

   ```text
   --authorization-mode=Node,WorkloadAccess,RBAC
   ```

   With `--authorization-config`, add an authorizer with type `WorkloadAccess` and name `workloadaccess` instead. A reload with a wrong order is rejected, and the previous configuration stays in effect.

3. **kube-controller-manager**: turn on the gate. For access to nodes, also set the image and keep separate controller credentials, the default with kubeadm.

   ```text
   --feature-gates=WorkloadAccessRequests=true
   --use-service-account-credentials=true
   --workload-access-node-debug-image=<image>
   ```

   The node debug pod is privileged, so the API servers must also run with `--allow-privileged=true`, as kubeadm sets it. Otherwise the environment fails with the reason `PodRejected`.

   There is no default image. It must contain `/bin/sh` and the tools you debug with. It runs privileged on your nodes, so build it yourself or take it from a source you trust, scan it, and pin it by digest. Windows nodes are not supported.

4. **Audit policy**: responses to `workloadaccessrequests/token` contain credentials. Log this resource at `Metadata` level at most, before any rule with a higher level:

   ```yaml
   - level: Metadata
     resources:
     - group: workloadaccess.k8s.io
       resources: ["workloadaccessrequests/token"]
   ```

Without the controller, requests, approvals, limits, expiry and recording still work, because API servers enforce them. What is missing is cleanup after an API server crash, retention, events, notifications and node access.

### Other settings

| Component | Flag | Default | Notes |
|---|---|---|---|
| kube-apiserver | `--workload-access-recording-session-limit` | `16Mi` | A session is closed when it reaches this |
| kube-apiserver | `--workload-access-recording-namespace-limit` | `256Mi` | New sessions are refused when it is reached |
| kube-controller-manager | `--workload-access-retention` | `720h` | Counted from the end of the request |
| kube-controller-manager | `--workload-access-notification-config` | none | File in kubeconfig format; the server must be an `https://` URL |
| kube-controller-manager | `--concurrent-workload-access-syncs` | `5` | |

## Sizing etcd

Recordings are stored in etcd. In the worst case they need the namespace limit times the number of namespaces in just-in-time mode: 20 namespaces with the defaults can hold 5 GiB, more than the default etcd quota of 2 GiB. Terminal sessions usually take kilobytes; copying files through `exec` takes about a third more than the size of the files.

- Set the limits so that the total fits into the quota with room to spare.
- For more than a few namespaces, consider a separate etcd: `--etcd-servers-overrides=workloadaccess.k8s.io/workloadaccessrecordings#https://recordings-etcd:2379`.
- Watch `workload_access_recorded_bytes_total`, and `workload_access_sessions_refused_total` for refusals caused by storage limits.

Recordings contain whatever was typed and shown, including passwords. Enable encryption at rest for `workloadaccessrecordings.workloadaccess.k8s.io`.

## Migrating a namespace

### 1. Grant the new roles

| Who | ClusterRole, bound with a RoleBinding |
|---|---|
| People who need access | `workload-access-requester`, usually together with `view` |
| People who approve | `workload-access-approver` |
| People who review recordings | `workload-access-recording-reader` |

`admin` includes all three. Nobody can approve their own request, whatever their role. Only people can request and approve: service accounts and `system:` users are refused. Every approver should have a personal account, because recorded names are only as good as your authentication.

Bound with a ClusterRoleBinding, `workload-access-approver` also permits approving nodes that are not delegated to the namespace, and `workload-access-recording-reader` permits reading the recordings of sessions there.

### 2. Turn on just-in-time mode

```bash
kubectl label namespace payments workloadaccess.k8s.io/mode=jit
```

Setting, changing or removing this label requires permission to update namespaces in the whole cluster. A RoleBinding in the namespace is not enough.

Removing the label revokes the requests of the namespace and closes their sessions.

### 3. Set limits (optional)

```yaml
apiVersion: workloadaccess.k8s.io/v1alpha1
kind: WorkloadAccessPolicy
metadata:
  name: default          # the only name that is accepted
  namespace: payments
spec:
  maxSessions: 5         # requests must then set maxSessions
  maxDurationSeconds: 3600
  allowedVerbs: [exec]
  allowNodeTargets: false
```

Changes do not affect access that has already been approved.

### 4. Find and remove standing access

**The built-in roles `edit` and `admin` include `exec`, `attach` and `port-forward`.** As long as somebody has them, or `cluster-admin`, they do not need a request, and their sessions are not recorded unless a request covers them.

Sessions with standing access in just-in-time namespaces are counted in `workload_access_standing_sessions_total`, and their audit events have the annotation `workloadaccess.k8s.io/standing-access: "true"`. To see who still uses it:

```bash
jq -r 'select(.stage == "ResponseComplete" and .annotations["workloadaccess.k8s.io/standing-access"] == "true")
  | [.user.username, .objectRef.namespace, .objectRef.subresource] | @tsv' audit.log | sort | uniq -c
```

To see who could use it, list all roles that permit it, then their bindings:

```bash
kubectl get clusterroles,roles -A -o json | jq -r '
  .items[] | select(any(.rules[]?;
    (.apiGroups // [] | any(. == "" or . == "*")) and
    (.resources // [] | any(. == "*" or . == "*/exec" or . == "*/attach" or . == "*/portforward" or
                            . == "pods/exec" or . == "pods/attach" or . == "pods/portforward")) and
    (.verbs // [] | any(. == "create" or . == "get" or . == "*"))))
  | [.kind, .metadata.namespace // "-", .metadata.name] | @tsv'

kubectl get clusterrolebindings -o wide
kubectl -n payments get rolebindings -o wide
```

To check one person:

```bash
kubectl -n payments auth can-i create pods/exec --as=alice
```

This also says yes while a request of that person is active.

Then replace bindings to `edit` and `admin`:

- Do not edit the built-in roles. They are aggregated, and removed rules come back.
- Create a ClusterRole with the rules of `edit` except `pods/exec`, `pods/attach`, `pods/portforward` and `pods/proxy`, and bind that instead.
- Being able to create pods or workloads, to impersonate, or to change RBAC in the namespace is close to having access to its pods. Decide who needs these permissions.
- Keep one emergency identity with standing access, and alert on its use. Requests need a working API server and at least one other person.

### 5. Delegate nodes (optional)

Approvers of a namespace can approve access to a node only if it is delegated to the namespace and runs at least one of its pods. For all other nodes, somebody with the approver role in the whole cluster has to approve.

```yaml
apiVersion: workloadaccess.k8s.io/v1alpha1
kind: WorkloadAccessNodeDelegation
metadata:
  name: research-gpu
spec:
  namespace: research
  nodeNames: [gpu-a17, gpu-a18]
```

Access to a node is root access to everything that runs on it, including pods of other namespaces. Delegate only nodes that the namespace has to itself. Delegations can only be changed with `cluster-admin` or a role that you create for it.

## How node access works

After approval, the controller starts a privileged pod on the node, in the namespace of the request. `kubectl access describe` shows its name; the file system of the node is at `/host`.

- Only the requester can exec into it or attach to it, while the request is active. This also applies to `system:masters`. Nobody can use port-forward or the pod proxy.
- Only its node and the control plane can change it. Anybody with permission to delete pods can delete it, which only ends access.
- Pod Security does not apply to it, in any namespace. There is no need to relax the level of the namespace, or to add exemptions. All other pods are checked as before, and the exemption is visible as `pod-security.kubernetes.io/exempt: nodeDebugEnvironment` in the audit log.
- The admission webhook variant of Pod Security, and other policy engines, do not know about this exemption. Exempt the user `system:serviceaccount:kube-system:workload-access-controller` there.
- The pod must arrive unmodified. Exclude pods with the annotation `workloadaccess.k8s.io/debug-environment` from webhooks that inject sidecars or labels.
- The pod counts towards the ResourceQuota of the namespace.

If a pod cannot be started, `status.nodeEnvironments` of the request has the reason, for example `ImageNotConfigured` or `ControllerCredentialsRequired`.

## Grant tokens

A requester can turn an active request into a token for a tool such as a web terminal. The token opens sessions that the request covers, counts towards its limit, and is useless for everything else: other endpoints answer `401`. A tool must open the stream directly, for example with `remotecommand` of client-go. `kubectl exec` reads the pod first, and so does not work with only this token.

## Evidence

Requests and recordings cannot be changed or deleted before the retention period ends, not even by cluster admins. Deleting the namespace deletes them, so back up what you must keep, and restrict who can delete namespaces.

If you shorten `--workload-access-retention`, it also applies to requests that have already ended.

## Monitoring

| Signal | Meaning |
|---|---|
| `workload_access_standing_sessions_total` | People still connect without a request |
| `workload_access_sessions_refused_total` | By cause: limits, storage, unavailable state |
| `workload_access_sessions_closed_total{cause="RecordingFailed"}` | Recordings could not be saved, so sessions were closed |
| `workload_access_sessions_closed_total{cause="StateUnconfirmed"}` | API servers could not reach etcd for 25 seconds |
| `workload_access_environment_cleanup_failures_total` | A privileged pod could not be removed. Look at it |
| `workload_access_notifications_total` | By result: deliveries to the notification hook |

The controller also emits an event on the request for each transition, and `RequestEscalated` if a `sev1` request is undecided for 10 minutes. Escalation does not give access.

## Disabling

Reverse the order. Node debug pods are only protected as long as all API servers have the feature.

1. Revoke all active requests:

   ```bash
   kubectl get war -A -o json | jq -r '.items[] | select(.status.phase == "Active") | "\(.metadata.namespace) \(.metadata.name)"' |
     while read -r ns name; do KUBECTL_ACCESS=1 kubectl -n "$ns" access revoke "$name"; done
   ```

2. Wait until no debug pods are left. This must print nothing:

   ```bash
   kubectl get pods -A -o json | jq -r '.items[] | select(.metadata.annotations["workloadaccess.k8s.io/debug-environment"]) | "\(.metadata.namespace)/\(.metadata.name)"'
   ```

3. Export the recordings that you must keep.
4. Turn off the gate on kube-controller-manager.
5. Remove the `WorkloadAccess` mode on all kube-apiservers.
6. Turn off the gate and the API on all kube-apiservers. A gate that is off while the mode is still configured is a startup error.

Give people back the standing access that they need before step 1. Requests and recordings stay in etcd and are visible again if you re-enable the feature. They are not cleaned up meanwhile. The label on namespaces has no effect while the gate is off, and can then be changed by anybody who can update the namespace.

## Known limits

- **Direct access to kubelets**: whoever has `nodes/proxy` in the whole cluster can reach every container through the kubelet API, including node debug pods, without a request or recording. Such a person already controls the nodes. Find out who has it, and remove it where it is not needed:

  ```bash
  kubectl get clusterroles -o json | jq -r '.items[] | select(any(.rules[]?.resources[]?; . == "nodes/proxy" or . == "*/proxy" or . == "*")) | .metadata.name'
  ```

- **Direct access to etcd** bypasses everything, as for all of Kubernetes.
- **Up to 10 seconds** at the end of a recording can be missing if an API server crashes. Such recordings are marked as incomplete.
- **Command lines appear in API server logs and audit events**, as for every `kubectl exec`: they are part of the request URI, which audit events contain and verbose request logs print. The feature does not change that. Recordings contain the command line too, and are as sensitive as the output that they hold. Do not put secrets in command lines.
- **Port-forward** sessions record when connections were opened and how much they transferred, not the contents.
- **Rotating the encryption key** does not rewrite existing recordings. Keep the old key until they are deleted.
- **Restarting an API server** closes its sessions, as it always has. Each closed session still counts towards the session limit of its request.
- **A request holds at most 256 sessions**, even without a session limit. File a new one after that.
- **Files that a session creates** and processes that it leaves running stay after access has ended.

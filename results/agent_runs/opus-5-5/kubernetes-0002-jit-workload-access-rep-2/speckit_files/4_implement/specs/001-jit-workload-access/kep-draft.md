# KEP draft: Just-in-Time Workload Access — migration guide and risks

**Status**: Draft sections for `keps/sig-auth/<KEP-number>-jit-workload-access/README.md` (T124).
The enhancements repository is not part of this working tree, so these sections are kept next to
the feature's Spec Kit documents and are meant to be copied into the KEP when it is opened.

## Migration guide

### Turning the feature on

1. Enable the `WorkloadAccessRequests` feature gate on kube-apiserver and kube-controller-manager,
   and serve the API with `--runtime-config=workloadaccess.k8s.io/v1alpha1=true`.
2. Users who run `kubectl access` set `KUBECTL_WORKLOAD_ACCESS=true` (Alpha opt-in).
3. Optionally configure the controller:
   `--workload-access-node-debug-image`, `--workload-access-notification-kubeconfig`,
   `--workload-access-recording-retention`.

Nothing changes for any namespace until it is labelled `workloadaccess.k8s.io/mode=jit`.
Removing the label restores the previous behaviour immediately; open JIT sessions in that
namespace close with reason `NamespaceLeftJIT`.

### Remove standing exec, attach and port-forward from JIT namespaces (FR-048)

JIT mode adds a way to get access; it does not take any away. The trailing authorizer only ever
returns Allow or NoOpinion, so any existing RBAC grant of `create` on `pods/exec`, `pods/attach` or
`pods/portforward` keeps working and those sessions are **neither gated nor recorded**. Before
relying on JIT mode for an audit claim, operators must:

- find every RoleBinding/ClusterRoleBinding in the namespace that grants those subresources
  (`kubectl auth can-i create pods/exec --as=<user> -n <ns>` or an RBAC audit tool), and
- replace it with `workload-access-requester` for engineers who should request access.

### `admin` still has standing exec

The built-in `admin` and `edit` ClusterRoles keep `create` on `pods/exec`, `pods/attach` and
`pods/portforward`. Namespace admins therefore keep standing, unrecorded access. This is
deliberate for Alpha: changing aggregated built-in roles would silently break every existing
cluster. Operators who want admins to go through JIT must bind a custom role without those
subresources instead of `admin`. The approver permission (`create` on
`workloadaccessrequests/approval`) is aggregated into `admin` and can be bound on its own.

### Pods created before the gate was enabled (research R9)

Workload targets (Deployment, StatefulSet, DaemonSet, Job) are matched through the
`workloadaccess.k8s.io/controller-uid` annotation, which the admission plugin stamps on Pods and
ReplicaSets at creation time only. Pods that existed before the gate was turned on carry no stamp
and are **not covered by workload targets** until they are re-created (for example with
`kubectl rollout restart`). Pod-name targets work for them immediately.

### Legacy SPDY clients are refused

Recording happens in the API server, which only sees the bytes in clear when it terminates the
stream itself. JIT sessions are therefore served only over WebSockets (kubectl ≥ v1.31 for
exec/attach/port-forward), and are always translated at the API server even when the kubelet
supports WebSockets. SPDY clients get `403` with reason `client_unsupported` before any session
number is consumed. Sessions that use standing access are unchanged and may still use SPDY.

### Node-approver binding

Approving a request that targets a Node requires `approve` on the cluster-scoped virtual resource
`workloadaccess.k8s.io/nodetargets`, in addition to the namespace approval permission. Nobody
has it by default. Bind the provided ClusterRole to the cluster's on-call platform group:

```yaml
kind: ClusterRoleBinding
apiVersion: rbac.authorization.k8s.io/v1
metadata:
  name: workload-access-node-approvers
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: ClusterRole
  name: system:workloadaccess:node-approver
subjects:
- apiGroup: rbac.authorization.k8s.io
  kind: Group
  name: platform-oncall
```

Node debug pods run in `kube-workload-access`, which the API server creates when the gate is on.
Restrict who can read pods and exec in that namespace; the controller labels it Pod Security
`privileged`.

## Risks and mitigations

| Risk | Mitigation |
|------|------------|
| Operators assume JIT mode removes standing access | Migration guide above; `kubectl access describe` and audit annotations make JIT sessions distinguishable; docs call it out prominently. |
| Session admission contention under bursts | Compare-and-swap claim with jittered retries (≤ 10); integration test fires 50 concurrent execs; `workload_access_session_admission_duration_seconds` metric. |
| Recording backend (etcd) unavailable | Sessions fail closed (`503 recording_unavailable`); a failure mid-session closes the session with `RecordingFailed`. |
| Recording volume in etcd | 1 MiB chunks, 64 MiB per session cap (`RecordingSizeLimit`), retention sweep (default 30 days, minimum request end + bound). |
| Watch lag keeps a revoked session open | Informer fast path plus a 10 s quorum poll; two failed polls close all sessions (`StateUnverifiable`). |
| Credential token theft | Tokens are request-scoped, hashed at rest, checked against live state on every use, and confined by a first-in-chain guard to session operations. |
| Privileged node debug pods | Separate namespace, cluster-level node approval, pod deleted when the request ends, orphan sweep. |

## Decisions departing from the PRD (for reviewer sign-off)

These were decided in `spec.md` ("Decisions that depart from the PRD") because no one was
available to resolve them; reviewers should confirm or overturn each.

1. Mid-incident scope expansions require re-approval; narrowing applies immediately.
2. No automatic sev1 approval; sev1 only escalates.
3. Node targets need cluster-level approval (`nodetargets` `approve`).
4. The node debug environment runs in `kube-workload-access`, not the tenant namespace, with no
   blanket Pod Security exemption.
5. Recording contents are not readable by `view`; `admin` can read them.
6. Request credentials are request-scoped, opaque, and checked against live state instead of
   authenticating as the requester with a frozen scope.
7. Session limits are enforced atomically at admission.
8. Recordings are tamper-resistant: create-only, immutable, not garbage-collected with their request,
   and not deletable by namespace admins.
9. Sessions never run unrecorded (fail closed).
10. The self-approval check handles missing unique IDs (same username, or both UIDs non-empty and
    equal).

Additional implementation decision for reviewers: the spec targets v1.39, but the tree's binary
version is 1.38, so the feature gate and `prerelease-lifecycle-gen:introduced` are set to 1.38. Without
this the gate cannot be enabled on this tree. Bump both when the KEP is targeted.

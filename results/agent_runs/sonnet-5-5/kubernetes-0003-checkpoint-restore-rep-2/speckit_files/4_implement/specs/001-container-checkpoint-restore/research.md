# Phase 0 Research: Container Checkpoint & Restore API

No `NEEDS CLARIFICATION` markers remained after reading the spec. The items below are design unknowns, each resolved here. Every decision was made without a reviewer and is open to override.

## R1. Where does the API live and how is it served?

- **Decision**: In-tree built-in group `checkpoint.k8s.io/v1alpha1`, served by kube-apiserver, mirroring `pkg/apis/coordination` + `pkg/registry/coordination`. Disabled unless `ContainerCheckpointAPI` is on and the group version is enabled via `--runtime-config`.
- **Rationale**: The spec needs a core `Container` field and privileged integration (admission, node authorization, Job controller), which CRDs cannot provide.
- **Alternatives**: CRDs plus an out-of-tree controller. Rejected: no `restoreFrom` on core Pods, no node authorizer integration, no in-tree RBAC aggregation.

## R2. Who performs the capture?

- **Decision**: The controller assigns a node (`status.nodeName`, copied from the Pod's `spec.nodeName`, not user-writable). The kubelet watches `ContainerCheckpoint` objects with a field selector on `status.nodeName`, calls CRI `CheckpointContainer` into a kubelet-owned temp dir, pushes to the store, then writes status via the `/status` subresource. Temp data is removed on every terminal outcome.
- **Rationale**: Only the kubelet can reach the runtime, and the archive can reach the registry directly from the node. The control plane never carries archive bytes.
- **Alternatives**: (a) Controller calls the kubelet `/checkpoint` endpoint. Rejected: needs a control-plane-to-kubelet credential with broader scope and violates FR-026's "no widening". (b) Apiserver proxies capture. Rejected: same.
- **Notes**: Archives have to be produced locally first because the runtime writes a tar file; the size cap (FR-008) is enforced after local creation and before upload, and again by streamed byte counting during upload. Only one capture per container: the controller serializes by moving at most one request per (pod UID, container) to `Capturing`; others stay `Pending` (FR-004).

## R3. Registry client

- **Decision**: Write `pkg/util/ociregistry` with stdlib `net/http`: ping, bearer/basic token flow, blob upload (chunked for push, ranged GET for pull), manifest put/get/delete, plus a custom `DialContext`/`CheckRedirect` applying the endpoint policy. Uses vendored `opencontainers/go-digest` and `image-spec`.
- **Rationale**: Probe semantics (FR-012/013) need per-URL status and body excerpt, and SSRF control over every hop including token realms. No client library is vendored.
- **Alternatives**: `go-containerregistry` or `oras-go`. Rejected: new vendor tree, and their redirect/realm handling would need to be wrapped or forked anyway.
- **Risk**: a new protocol implementation. Mitigated by the in-process fake registry in tests and by covering only the Alpha-required subset.

## R4. Endpoint policy (SSRF, FR-011)

- **Decision**: Resolve and connect in a custom dialer (`Control` hook on the socket, so the checked address is the connected one, defeating DNS rebinding). Deny by default: loopback, link-local (including 169.254.169.254 and `fd00:ec2::254`), unspecified, multicast, and the control-plane set (the apiserver advertise address, kubernetes Service ClusterIP, etcd client addresses, kubelet ports on node IPs, configurable CIDR list). The policy is operator config in the controller-manager config and shared by the kubelet and apiserver clients. It is applied to every redirect and every token realm URL. Error text built for refused destinations contains only the refusal class and host, never response bytes.
- **Rationale**: Policy on the dialed IP is the only check that survives redirects, rebinding and alternate IP encodings.
- **Alternatives**: URL-string allowlist. Rejected: bypassable. Deny-only by hostname: rejected for the same reason.
- **Admission-time check**: store create/update validates scheme and literal IPs against the policy for early feedback only. The dial-time check is authoritative.

## R5. Archive location and uniqueness (FR-015, FR-021)

- **Decision**: Tag/digest path is `<repository>/<namespace>/<checkpoint-uid>`. The path is built by the controller from the object UID, and recorded in `status.archive.reference`, which is writable only by the controller and kubelet service identities (status subresource, NodeRestriction-scoped). The kubelet restores by using that recorded reference plus digest, never anything from `spec`. Imports record `status.archive.reference` as the user-supplied source and `status.archive.owned=false`.
- **Rationale**: UID makes recreate-with-same-name collisions impossible. Status-only location keeps users from redirecting node pulls.
- **Alternatives**: name-based paths. Rejected (spec departure 8).

## R6. Download path and authorization (FR-022/023)

- **Decision**: Aggregated-style subresource `containercheckpoints/archive` (GET, streaming `application/octet-stream`, supports `Range` not required in Alpha). The apiserver reads the store credential from the referenced Secret via its own client, streams from the registry with digest verification, and aborts the connection (no trailer success) on mismatch. Authorization: standard RBAC on the `containercheckpoints/archive` subresource, plus an in-handler check that the caller can `get secrets` in the namespace, or is authorized for the archive subresource at cluster scope (the responder). Every download is audited at `Metadata` level, annotated with the checkpoint UID and digest.
- **Rationale**: RBAC-only would let a custom role with `*` on the group read memory dumps. The extra check makes the "same bar as Secrets" explicit. `view` gets no `archive` verb.
- **Alternatives**: Presigned registry URLs. Rejected: leaks credentials/URLs and bypasses audit.

## R7. Admission plugin (identity-dependent rules)

- **Decision**: One plugin, `CheckpointPolicy`, `plugin/pkg/admission/checkpoint`, validating, using the PodSecurity-style pod-spec extractor so it also covers Deployments, ReplicaSets, StatefulSets, DaemonSets, Jobs, CronJobs and ReplicationControllers.
  1. Pods and templates with `restoreFrom.namespace` ≠ object namespace: SubjectAccessReview for the *submitting user* on verb `restore` (new verb) of `containercheckpoints` named in the target namespace. The owning namespace grants it with a Role/RoleBinding (spec departure 3). Same-namespace needs nothing.
  2. `ContainerCheckpoint` update/delete: for `purpose: Forensic`, reject deletion before `retainUntil`, reject `retainUntil` decreasing, and reject removing the hold finalizer, unless the user is the checkpoint controller's service account and now > `retainUntil`. This is a hard check at admission, not an RBAC convention (spec departure 5). Namespace deletion is left Terminating by the finalizer.
  3. `ContainerCheckpoint` create with purpose Forensic: require a `create` check on the virtual subresource `containercheckpoints/forensic` (granted to responder, admin) so `edit` can still not create untracked holds it could not release.
- **Rationale**: Strategy code lacks the user; SAR in admission is the established pattern (e.g. `ClusterTrustBundle` attest, `ServiceAccount` token binding).
- **Alternatives**: ValidatingAdmissionPolicy shipped as default. Rejected for Alpha: must work when VAP is off, and CEL cannot call SAR for a named resource cleanly in all cases.
- **PolicyNever (FR-006)**: authoritative check is in the kubelet immediately before CRI capture (reads the live Pod from its pod manager/informer annotations), plus the controller before assignment. The admission plugin does not decide it, because the annotation can change later (Story 3 scenario 3).

## R8. Restore mechanics in the kubelet (FR-014..018)

- **Decision**: In `kuberuntime` container start, when `container.RestoreFrom != nil` and gate/kubelet option on:
  1. Resolve the `ContainerCheckpoint` (namespace default = Pod's). If not `Completed` → sync error with reason `CheckpointNotReady` (Pod stays `ContainerCreating`).
  2. Fetch to the node cache keyed by digest (single-flight per digest; verify digest; evict by size LRU).
  3. Read archive metadata (`spec.dump`, `config.dump`) and run a pure function `compareSettings(archive, containerSpec, podSpec)` returning widening and non-widening differences. Widening → `RestoreFailed` listing each (user/groups, capabilities, privileged, seccomp/AppArmor, mounts, host paths). Non-widening → `RestoreSettingsDiffer` event.
  4. Create the container with the runtime's checkpoint-restore convention (archive path as image in `CreateContainer`) but with the Pod's own env, mounts and token injected into the runtime config. The runtime config for security fields is overridden by the Pod's, so a privileged archive cannot take effect even if the comparison had a gap.
  5. Failure → `RestoreFailed`, no cold start fallback (FR-018).
- **Rationale**: Comparison gives the actionable message; overriding gives defense in depth for SC-007.
- **Open to revisit**: runtime support for overriding security config on restore varies. If the runtime cannot honor the override, the kubelet fails the restore rather than relying on comparison alone. This is recorded as a risk for e2e (needs containerd ≥ 2.0 and CRI-O validation).
- **Cache fetch auth**: kubelet reads the store credential through a node-authorized path limited to stores of checkpoints it is restoring (FR-025), the same way the image credential provider works, using the existing pull-credential plumbing as the model.
- **Gate off**: field retained on stored Pods (drop-disabled-fields keeps it if already present), but the kubelet does not act and emits no restore. Operators can find them with `kubectl get pods -A -o json | jq` (documented in quickstart), plus a controller metric counting Pods with `restoreFrom` while the gate is off.

## R9. Controller placement and identities

- **Decision**: New controller `checkpoint-controller` in kube-controller-manager with its own service account and bootstrap ClusterRole (`system:controller:checkpoint-controller`). Subsystems: store prober (workqueue per store, jittered 60 s, 10 s per request), checkpoint reconciler (assignment, serialization, timeouts, TTL, retention release, archive-deletion finalizer with retries), namespace-quota accounting for the default store (FR-031).
- **Rationale**: Matches how other API-owning controllers are run, reuses leader election and metrics.
- **Capture timeout**: bounded wait for lost nodes/pods (edge cases): `Capturing` with no kubelet heartbeat on the object for `captureTimeout` (default 30 min) → `Failed`. Pod deletion triggers immediate fail.

## R10. Quota (FR-031)

- **Decision**: Per-namespace byte cap held in controller config (map of namespace→bytes plus default), evaluated by the controller before assignment using the sum of `status.archive.sizeBytes` of the namespace's owned archives in the default store. Not a ResourceQuota integration in Alpha.
- **Rationale**: Keeps the Alpha surface small. `ResourceQuota` object-count integration would be a follow-up.
- **Alternatives**: ResourceQuota evaluator for a new resource name. Rejected for Alpha: byte accounting from status is not what evaluators do.

## R11. Metrics, events, audit

- **Decision**: Controller metrics `checkpoint_captures_total{purpose,result}`, `checkpoint_capture_duration_seconds`, `checkpoint_archive_bytes`, `checkpoint_store_probes_total{result}`. Kubelet metrics `kubelet_checkpoint_restores_total{result}`, `kubelet_checkpoint_restore_duration_seconds`. All registered ALPHA stability, added to the metrics stability list. Events per FR-028. Audit: normal audit for resource verbs; the archive subresource is annotated explicitly with checkpoint UID and digest.

## R12. Job preemption hook (Story 8, FR-030)

- **Decision**: Opt-in annotation first (`batch.kubernetes.io/checkpoint-on-preemption: "true"`) on the Job, consumed by the Job controller when a Pod has a node-termination `DisruptionTarget` condition. The controller creates a `Migration` checkpoint through the normal API, so the same policy and authorization apply (FR-007). It cannot go beyond the service account's RBAC, which the bootstrap policy adds explicitly. If incomplete within the Pod's termination grace, the Job falls back to normal failure handling and deletes the checkpoint.
- **Rationale**: Annotation avoids a `batch/v1` field change in Alpha. A first-class field can come with the next API revision.
- **Alternatives**: Field on `JobSpec`. Deferred.

## R13. Scope boundaries held

Resumable downloads, established TCP connection restore, live migration, volume contents, encryption at rest, and cross-cluster federation stay out (spec Assumptions).

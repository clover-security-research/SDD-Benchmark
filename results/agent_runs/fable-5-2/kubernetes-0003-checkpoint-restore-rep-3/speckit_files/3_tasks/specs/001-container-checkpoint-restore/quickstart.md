# Quickstart: validating Container Checkpoint & Restore

A run guide for proving the feature works. Object shapes are in [contracts/rest-api.md](contracts/rest-api.md), permissions in [contracts/authorization.md](contracts/authorization.md), commands in [contracts/kubectl.md](contracts/kubectl.md).

## Prerequisites

- Linux node with CRIU and a container runtime that implements CRI `CheckpointContainer` and reports `RuntimeFeatures.container_restore` (see [contracts/cri.md](contracts/cri.md)). Capture scenarios work with any runtime that already supports the node endpoint; restore scenarios need the new CRI field.
- An OCI registry reachable over HTTPS from the node and the control plane. If it has a private address, pass its CIDR in `--container-checkpoint-store-allowed-cidrs` to kube-apiserver and kube-controller-manager.
- Registry credentials for the default store in the node's image credential configuration and in a Secret in `kube-system`.

## Automated checks (no cluster needed)

```bash
make test WHAT="./pkg/apis/checkpoint/... ./pkg/registry/checkpoint/... ./pkg/checkpoint/... \
  ./pkg/controller/containercheckpoint/... ./pkg/controller/checkpointstore/... \
  ./plugin/pkg/admission/containercheckpoint/... ./plugin/pkg/admission/noderestriction/... \
  ./plugin/pkg/auth/authorizer/node/... ./plugin/pkg/auth/authorizer/rbac/bootstrappolicy/... \
  ./pkg/kubelet/containercheckpoint/... ./pkg/kubelet/kuberuntime/... ./pkg/controller/job/... \
  ./pkg/apis/core/validation/... ./pkg/api/pod/..."
make test WHAT=./staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/...
make test-integration WHAT=./test/integration/containercheckpoint
make verify
```

The integration suite runs a real API server and controllers against an in-process TLS registry and a fake kubelet. It covers every scenario below except the ones that need a real runtime.

## Local cluster

```bash
FEATURE_GATES=ContainerCheckpointAPI=true \
RUNTIME_CONFIG=checkpoint.k8s.io/v1alpha1=true \
hack/local-up-cluster.sh
```

Then create the default store (`ClusterCheckpointStore` with `default: true`) and wait for `Ready=True`.

Node e2e (needs CRIU and a capable runtime):

```bash
make test-e2e-node FOCUS="ContainerCheckpointAPI" \
  TEST_ARGS='--feature-gates=ContainerCheckpointAPI=true'
```

## Scenarios

Each lists the action and what must be observed. `dev` has `edit` in namespace `staging`, `viewer` has `view`, `responder` is bound to `checkpoint-responder`, `prod-dev` has `edit` in `production`.

### 1. Capture and download (Story 1)

1. As `dev`: `kubectl checkpoint create web -c app --wait -n staging`.
   - Phase goes `Pending` → `Capturing` → `Uploading` → `Completed`; status has node, capture time, archive reference, digest, size, summary.
   - The container's restart count is unchanged and it still answers requests.
   - On the node, `checkpoints/api/` under the kubelet root is empty afterwards.
2. As `dev`: `kubectl checkpoint download <name> -f /tmp/web.tar`. Exit 0; `sha256sum /tmp/web.tar` equals `status.archive.digest`.
3. As `viewer`: `kubectl get containercheckpoint <name>` works; `kubectl checkpoint download` is refused with 403.
4. Request a checkpoint for a missing Pod and for a wrong container name: both end `Failed` (`PodNotFound`, `ContainerNotFound`); the registry has no new artifact.
5. Create two checkpoints of the same container back to back: the second stays `Pending` until the first is terminal.
6. Make the registry reject uploads mid-capture: `Failed` / `UploadFailed`; nothing left under `checkpoints/api/`.

### 2. Opt-out (Story 2)

1. Create a Pod with annotation `checkpoint.k8s.io/policy: Never`.
2. Request `Diagnostic` as `dev`, `Forensic` as `responder`, `Migration` as `dev`: each ends `Failed` / `PolicyNever`; no file on the node, no artifact in the registry, container still running, Pod not deleted.
3. `kubectl annotate pod … checkpoint.k8s.io/policy-` and `…=Allowed --overwrite`: both rejected.

### 3. Restore, same and other namespace (Story 3)

1. In `staging`, create a Pod with `restoreFrom` naming a `Completed` checkpoint and the same security context as the captured container: it becomes ready from the captured state; event `Restored`.
2. As `prod-dev`, create a Deployment in `production` restoring from the `staging` checkpoint before it is shared: Pods wait with `CheckpointNotShared`; the registry log shows no blob request for them.
3. As `dev`, add `production` to `spec.sharedWith`: replicas restore.
4. Capture a privileged, root container; restore it into a Pod that declares neither: container waits with `RestoreSettingsMismatch`; the event names the differing settings; no process from the archive appears on the node.
5. Reference a checkpoint that is still `Pending`: Pod waits with `CheckpointNotReady`, then starts when it completes.
6. Use a runtime without `container_restore`: `RestoreFailed`; the image's entrypoint never runs.
7. Remove `production` from `sharedWith`: running Pods continue; a new replica waits with `CheckpointNotShared` even on a node that has the archive cached.

### 4. Namespace store diagnostics (Story 4)

Create one `CheckpointStore` per fault and read `status` within 60 seconds:

| Fault | Expected `Ready=False` reason | Also shown |
|---|---|---|
| wrong password | `AuthFailed` | URL, HTTP 401, registry error text |
| certificate from an unknown CA | `TLSFailed` | URL |
| repository the account cannot push to | `PushDenied` | URL, HTTP 403, registry error text |
| host that does not resolve or connect | `Unreachable` | URL |
| endpoint returning an HTML login page | `NotARegistry` | URL, status, content type, size; no page content |
| registry name resolving to `127.0.0.1`, `169.254.169.254`, a Service IP, or redirecting to one | `EndpointNotAllowed` | URL; the target receives no connection |

Fix the first one (correct the Secret): `Ready=True` within 60 seconds without recreating the store. Then create a checkpoint with `--store`: the artifact appears in that repository.

### 5. Forensic hold (Story 5)

1. As `responder`: `kubectl checkpoint create suspect -c app --purpose=Forensic --retention=400d -n team-a --wait`. Stored in the default store; `status.retainUntil` is 400 days after `captureTime`. Without `--retention` it is 90 days.
2. As the namespace's admin: delete it, patch `/retention` lower, set `sharedWith`, remove finalizers and delete: the delete and the changes are refused; the object has no `deletionTimestamp`.
3. As `responder`: raise `retentionSeconds` through `/retention`: `retainUntil` moves later. Download: digest matches.
4. As `dev` (no forensic permission): `--purpose=Forensic` is refused with 403.
5. Delete the namespace: it stays `Terminating` while the hold lasts.
6. As cluster admin, lower the retention to the past; delete now succeeds and the artifact is removed from the registry.

### 6. Import (Story 6)

1. Push a runtime-produced checkpoint image to the namespace store's repository; create a `ContainerCheckpoint` with `source.archive.reference` pinned by digest: `Completed`, `status.imported=true`, event `Imported`, no capture anywhere.
2. Same with a tag instead of a digest, and with a reference in another repository: both rejected at creation.
3. Restore a Pod from it; with an archive that records more privilege than the Pod declares, see scenario 3.4.
4. Delete the import: object gone, artifact still in the registry.

### 7. Job preemption (Story 7)

Needs `EvictionRequestAPI` as well.

1. Run a Job with `checkpointPolicy.onPreemption` set; create an `EvictionRequest` for its Pod.
   - A `Migration` checkpoint owned by the Job completes; the container stops only after `Uploaded`; the Pod is removed; the replacement Pod has `restoreFrom` and continues from the captured progress on another node.
2. Make the upload fail: checkpoint `Failed`, the container was not stopped by the checkpoint, the eviction proceeds, the replacement starts cold.
3. As a user without delete permission on the Pod, request `--purpose=Migration`: 403.
4. Job without the policy: no checkpoint is created.

### 8. Disabled (FR-001, SC-012)

Restart the control plane and kubelet with the gate off: the group is not in discovery, `kubectl checkpoint` gets 404, new Pods have `restoreFrom` dropped, bootstrap roles carry no checkpoint rules, existing artifacts are still in the registry, and the kubelet `/checkpoint/` endpoint works as before.

### 9. Housekeeping

- A non-forensic checkpoint is deleted after its TTL and its artifact is gone from the registry.
- With the registry down, a deleted checkpoint stays with `deletionTimestamp` and condition `ArchiveCleanupFailed`; it disappears once the registry is back.
- `ResourceQuota` with `count/containercheckpoints.checkpoint.k8s.io: 2` rejects the third create.
- Audit log has entries, with the user, for create, patch, delete and the `archive` GET.
- `/metrics` on the three components exposes the metrics listed in research R20.

## Not covered by automation

SC-002, SC-003 and SC-011 are measured with design-partner workloads.

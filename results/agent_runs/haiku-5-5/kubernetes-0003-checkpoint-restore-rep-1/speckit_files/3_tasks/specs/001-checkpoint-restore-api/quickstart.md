# Quickstart: validate Container Checkpoint & Restore (Alpha)

**Feature**: `001-checkpoint-restore-api` | **Contracts**: [contracts/api.md](./contracts/api.md), [contracts/node-cri.md](./contracts/node-cri.md), [contracts/operations.md](./contracts/operations.md)

This guide proves the feature works end to end. It is a run guide, not an implementation reference. Implementation detail lives in `tasks.md`.

## Prerequisites

- A Linux cluster built from this tree, with `ContainerCheckpointAPI=true` on kube-apiserver, kube-controller-manager, and kubelet.
- Nodes running containerd 2.0 or later (CRI `CheckpointPod` and `RestorePod` support, confirmed by spike S1), with `ContainerCheckpoint` enabled (on by default).
- A reachable OCI registry for a namespace store, and a default `ClusterCheckpointStore` created by an operator.
- Test identities: `dev-user` with `edit` in `team-a`, `dev-user-b` with `edit` in `team-b`, `responder` bound to `checkpoint-security-responder`, and `viewer` with `view` in `team-a`.

## Setup

```bash
# Build the binaries and start a local cluster with the gate on
make WHAT="cmd/kube-apiserver cmd/kube-controller-manager cmd/kubelet cmd/kubectl"
FEATURE_GATES="AllAlpha=false,ContainerCheckpointAPI=true" ./hack/local-up-cluster.sh

kubectl create namespace team-a
kubectl create namespace team-b
```

## Scenario 1: capture without node access (User Story 1)

```bash
kubectl --as=dev-user -n team-a run trainer --image=registry.example.com/train:1.4 --restart=Never
kubectl --as=dev-user -n team-a wait --for=condition=Ready pod/trainer

kubectl --as=dev-user -n team-a apply -f - <<'EOF'
apiVersion: checkpoint.k8s.io/v1alpha1
kind: ContainerCheckpoint
metadata: {name: trainer-warm}
spec:
  source: {podContainer: {podName: trainer, containerName: trainer}}
  purpose: Diagnostic
EOF

kubectl --as=dev-user -n team-a wait --for=jsonpath='{.status.phase}'=Completed containercheckpoint/trainer-warm --timeout=2m
kubectl --as=dev-user -n team-a get containercheckpoint trainer-warm -o jsonpath='{.status.archive.digest}{"\n"}'
```

Expected:
- The phase passes through `Capturing` and `Uploading` to `Completed`.
- `status.nodeName`, `captureTime`, `archive.reference`, `archive.digest`, `sizeBytes`, and `summary` are set.
- `kubectl exec` into `trainer` still shows the same PID 1 as before the capture.

## Scenario 2: opt-out is absolute (User Story 3)

```bash
kubectl --as=dev-user -n team-a annotate pod trainer checkpoint.k8s.io/policy=Never
kubectl --as=responder -n team-a apply -f - <<'EOF'
apiVersion: checkpoint.k8s.io/v1alpha1
kind: ContainerCheckpoint
metadata: {name: trainer-forensic}
spec:
  source: {podContainer: {podName: trainer, containerName: trainer}}
  purpose: Forensic
EOF
```

Expected: the create is refused with reason `PolicyNever`. No object exists, and no archive exists in the store (check the registry repository is unchanged).

## Scenario 3: cross-namespace restore (User Story 2)

```bash
kubectl --as=dev-user-b -n team-b apply -f - <<'EOF'
apiVersion: v1
kind: Pod
metadata: {name: trainer-restored}
spec:
  containers:
  - name: trainer
    image: registry.example.com/train:1.4
    restoreFrom: {name: trainer-warm, namespace: team-a}
EOF

kubectl --as=dev-user-b -n team-b wait --for=condition=Ready pod/trainer-restored --timeout=2m
kubectl --as=dev-user-b -n team-b get events --field-selector involvedObject.name=trainer-restored
```

Expected:
- While the referenced checkpoint is not `Completed`, the Pod shows `ContainerCreating` with reason `CheckpointNotReady` and never a cold start.
- After restore, a `Restored` event is present, and the process tree and open files match the capture.
- If the restoring container's security context differs, a `RestoreSettingsDiffer` event is present and the Pod is not rejected.

## Scenario 4: self-diagnosing store (User Story 4)

```bash
kubectl --as=dev-user -n team-a create secret generic bad-creds --from-literal=username=x --from-literal=password=wrong
kubectl --as=dev-user -n team-a apply -f - <<'EOF'
apiVersion: checkpoint.k8s.io/v1alpha1
kind: CheckpointStore
metadata: {name: team-a-registry}
spec:
  registry: registry.example.com:5000
  repository: team-a/checkpoints
  credentialsSecretRef: {name: bad-creds}
EOF

kubectl --as=dev-user -n team-a wait --for=condition=Ready=False checkpointstore/team-a-registry --timeout=90s
kubectl --as=dev-user -n team-a get checkpointstore team-a-registry -o jsonpath='{.status.conditions[?(@.type=="Ready")].message}{"\n"}'
```

Expected: reason `AuthFailed` (or `Unreachable`, `TLSError`, `NotWritable`), with the failing URL, HTTP status, and up to 1 KiB of response body in the message.

Fix the Secret in place (same name, valid password) and confirm recovery without changing the store object:

```bash
kubectl --as=dev-user -n team-a create secret generic bad-creds --from-literal=username=x --from-literal=password=good --dry-run=client -o yaml | kubectl --as=dev-user -n team-a replace -f -
kubectl --as=dev-user -n team-a wait --for=condition=Ready checkpointstore/team-a-registry --timeout=90s
```

## Scenario 5: forensic retention (User Story 6)

```bash
kubectl --as=responder -n team-a apply -f - <<'EOF'
apiVersion: checkpoint.k8s.io/v1alpha1
kind: ContainerCheckpoint
metadata: {name: suspect-01}
spec:
  source: {podContainer: {podName: suspect, containerName: app}}
  purpose: Forensic
EOF
# ... wait for Completed ...
kubectl --as=responder -n team-a delete containercheckpoint suspect-01   # expect refusal until retention passes
```

Expected: the delete is refused with the retention date in the message. Extending retention is accepted, and shortening it is refused.

## Scenario 6: download and verify (User Story 8)

```bash
kubectl --as=viewer -n team-a checkpoint download trainer-warm --verify -o /tmp/trainer-warm.tar
echo $?   # 0 when the digest matches
```

Tamper test: modify one byte in `/tmp/trainer-warm.tar`, then run `kubectl checkpoint verify /tmp/trainer-warm.tar --digest <recorded digest>`. Expected: exit code 1 with an explicit digest mismatch message.

## Scenario 7: gate off is unchanged (SC-010)

```bash
FEATURE_GATES=ContainerCheckpointAPI=false ./hack/local-up-cluster.sh
kubectl api-resources | grep -c checkpoint.k8s.io    # expect 0
```

Expected: the group is not served, `restoreFrom` is dropped on create, and the node-level `/checkpoint/` endpoint still behaves as before.

## Automated checks (what CI runs for this feature)

| Scope | Command | Covers |
|-------|---------|--------|
| API types and generated code | `make update` then `make verify` | Generated files are in sync (AGENTS.md) |
| Unit: validation, strategy, controllers, kubelet capture and restore | `make test WHAT=./pkg/apis/checkpoint/... GOFLAGS=-v` and `make test WHAT=./pkg/kubelet/checkpoint/... GOFLAGS=-v` | FR-001 to FR-036 logic |
| Integration: API server with the gate, against a fake registry | `make test-integration WHAT=./test/integration/checkpoint` | Scenarios 1 to 5 at API level |
| Node e2e with containerd | `make test-e2e-node FOCUS="Checkpoint"` | Capture and restore on a real runtime; SC-002 timing is measured, not gated |
| Cluster e2e | `hack/ginkgo-e2e.sh --ginkgo.focus="\[Feature:ContainerCheckpointAPI\]"` | Scenarios 1 to 6 on a real cluster |
| Dependency and vendor | `hack/verify-vendor.sh` | Pinned registry client (D5, S2) |

## Clean up

```bash
kubectl delete namespace team-a team-b
```

Forensic captures inside retention cannot be deleted before their retention date. That is intended behavior (FR-022), so clean-up of those objects happens after the date passes.

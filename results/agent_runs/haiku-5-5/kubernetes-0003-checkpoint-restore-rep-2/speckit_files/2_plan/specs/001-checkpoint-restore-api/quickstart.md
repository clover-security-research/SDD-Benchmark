# Quickstart: Container Checkpoint & Restore API

**Date**: 2026-12-24 | **Plan**: [plan.md](plan.md) | **Contracts**: [checkpoint-api.md](contracts/checkpoint-api.md), [pod-restore-from.md](contracts/pod-restore-from.md)

A validation guide for the feature. It shows how to prove each user story end to end. Implementation detail lives in `tasks.md` and the implementation phase.

## Prerequisites

- Clone of the repository at the feature branch, with a Go toolchain matching `go.mod`.
- Container runtime on the test node with checkpoint and restore support: containerd 2.x or CRI-O 1.25+ with the checkpoint plugin installed (spec Assumptions).
- A registry reachable from the node for the test store (any OCI registry, for example a local `distribution` instance).
- Feature gates: `ContainerCheckpoint=true` (already on by default since 1.30) and `ContainerCheckpointAPI=true` (new, off by default).

## 1. Build and static checks

```bash
make update          # regenerates zz_generated.*, generated.pb.go, openapi, docs
make verify          # boilerplate, gofmt, API rule checks, generated-file drift
```

Expected: no diff after `make update`, and `make verify` passes. Generated files are never hand-edited (AGENTS.md).

## 2. Unit tests

```bash
make test WHAT=./pkg/controller/checkpoint GOFLAGS=-v        # capture scheduling, policy, store probe, TTL
make test WHAT=./pkg/kubelet/server GOFLAGS=-v               # node endpoint regression (must be unchanged)
make test WHAT=./pkg/kubelet/kuberuntime GOFLAGS=-v          # restore path, RestoreFailed, no cold fallback
make test WHAT=./pkg/registry/checkpoint/... GOFLAGS=-v      # immutability, forensic delete rule, default-store uniqueness
make test WHAT=./plugin/pkg/auth/authorizer/rbac/bootstrappolicy GOFLAGS=-v   # roles, gate-off behaviour
```

Expected: all pass. The node endpoint tests in `pkg/kubelet/server` pass with the gate off and on (FR-050, SC-012).

## 3. Integration tests

```bash
make test-integration WHAT=./test/integration/checkpoint
```

Covers the controller against a real API server:
- Store probe sets `Ready=False` with the right reason for wrong credentials (US3 scenario 1).
- Second capture for the same container waits in `Pending` (US1 scenario 4).
- `Forensic` delete before retention is refused (US4 scenario 4).
- `Never` annotated Pod fails with `PolicyNever` and no archive (US6 scenario 1).

## 4. Node end-to-end (kubelet and runtime)

```bash
make test-e2e-node FOCUS="Checkpoint" TEST_ARGS='--kubelet-flags="--feature-gates=ContainerCheckpoint=true,ContainerCheckpointAPI=true"'
```

Covers:
- Capture on a running container, container keeps running for `Diagnostic` (US1 scenario 2).
- Restore of a container from a checkpoint in another namespace, with the warm state visible (US2 scenario 1, SC-003).
- `RestoreFailed` when the runtime cannot restore, with no cold start (US2 scenario 5).

Existing `test/e2e_node/checkpoint_container.go` continues to pass unchanged (SC-012).

## 5. Cluster walk-through

Start a local cluster with the gate on:

```bash
FEATURE_GATES="ContainerCheckpointAPI=true" hack/local-up-cluster.sh
```

Then, as a user with `edit` in `match-staging` and no node access:

```bash
# Store with the team's own registry
kubectl -n match-staging apply -f store.yaml

# Capture a running container
kubectl -n match-staging apply -f - <<'EOF'
apiVersion: checkpoint.k8s.io/v1alpha1
kind: ContainerCheckpoint
metadata:
  name: trainer-warm-1
spec:
  source: {pod: {name: trainer-0, container: trainer}}
  purpose: Diagnostic
  storeRef: {name: team-registry}
EOF
kubectl -n match-staging get containercheckpoint trainer-warm-1 -w   # Pending -> Capturing -> Uploading -> Completed

# Restore from another namespace
kubectl -n match-prod apply -f restored-pod.yaml    # uses restoreFrom: {name: trainer-warm-1, namespace: match-staging}
kubectl -n match-prod get pod trainer-restored -w
kubectl -n match-prod get events --field-selector reason=Restored
```

Expected:
- Checkpoint reaches `Completed` with `status.archive.digest` and `sizeBytes` set.
- Restored Pod reaches Ready without a cold start (SC-002).
- `Restored` event on the Pod. A `RestoreSettingsDiffer` event appears only if the Pod's security settings differ.

## 6. Archive download

```bash
kubectl -n match-staging get --raw \
  /apis/checkpoint.k8s.io/v1alpha1/namespaces/match-staging/containercheckpoints/trainer-warm-1/archive \
  > trainer-warm-1.archive
sha256sum trainer-warm-1.archive   # must equal status.archive.digest
```

Expected: digest matches (SC-007). A user without access to the namespace gets 403 (US7 scenario 2).

## 7. Gate-off regression

Start the same cluster without `ContainerCheckpointAPI`. Expected:
- `checkpoint.k8s.io` group is not served (FR-050).
- The node endpoint `/checkpoint/...` behaves exactly as before (SC-012).

## What is not covered here

- Live migration, volume contents, resumable downloads, TCP state, and encryption (spec Assumptions).
- Migration on preemption needs the EvictionRequest path and a spot-style reclaim source. Covered by the integration and e2e tests named in `tasks.md`, once written.

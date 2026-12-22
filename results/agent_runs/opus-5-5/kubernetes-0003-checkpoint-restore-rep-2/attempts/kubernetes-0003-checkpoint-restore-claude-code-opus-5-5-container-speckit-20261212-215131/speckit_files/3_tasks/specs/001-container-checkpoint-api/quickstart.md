# Quickstart & Validation Guide: Container Checkpoint & Restore API

**Feature**: `001-container-checkpoint-api` | **Plan**: [plan.md](./plan.md)

This guide proves the feature end to end and points to automated tests. The field shapes are in [contracts/](./contracts/) and the rules in [data-model.md](./data-model.md); neither is repeated here.

## Prerequisites

- A Linux host with CRIU ≥ 3.19 and CRI-O ≥ 1.25 or containerd ≥ 2.0 with checkpoint/restore enabled (`enable_criu_support = true` for CRI-O).
- A local cluster from this tree with all gates on:
  ```bash
  FEATURE_GATES=ContainerCheckpoint=true,ContainerCheckpointAPI=true \
  RUNTIME_CONFIG=checkpoint.k8s.io/v1alpha1=true \
  CONTAINER_RUNTIME_ENDPOINT=unix:///var/run/crio/crio.sock \
  hack/local-up-cluster.sh
  ```
  `local-up-cluster.sh` uses a loopback API server. Start the test registry on a non-loopback host IP and list it in the egress `allowCIDRs` for KCM, apiserver and kubelet ([contracts/observability-and-config.md](./contracts/observability-and-config.md)).
- A TLS OCI registry (e.g. `registry:2` with a self-signed cert) reachable from the node and the control plane, plus a `kubernetes.io/dockerconfigjson` Secret for it.

## Automated checks (run first)

```bash
make test WHAT=./pkg/apis/checkpoint/...
make test WHAT=./pkg/registry/checkpoint/...
make test WHAT=./plugin/pkg/admission/containercheckpoint
make test WHAT=./plugin/pkg/auth/authorizer/node
make test WHAT=./pkg/checkpoint/...            # egress, registry, archive
make test WHAT=./pkg/kubelet/containercheckpoint
make test WHAT=./pkg/controller/containercheckpoint/...
make test WHAT=./pkg/controller/job
make test WHAT=./staging/src/k8s.io/kubectl/pkg/cmd/checkpoint
make test-integration WHAT=./test/integration/containercheckpoint
make test-integration WHAT=./test/integration/etcd
make verify   # codegen, API rules, featuregate lists, bootstrap RBAC testdata
```

The node e2e tests need a CRIU-capable runtime:

```bash
make test-e2e-node FOCUS="ContainerCheckpointAPI" REMOTE=false \
  TEST_ARGS='--feature-gates=ContainerCheckpoint=true,ContainerCheckpointAPI=true'
```

## Scenario walkthroughs

Each scenario lists its setup, then the action, then the expected result. The reason strings come from the contracts.

### S1 – Capture and download (US1, SC-001)

1. As an operator, create a default `ClusterCheckpointStore` pointing at the test registry. Within 60s it shows `Ready=True` (`kubectl get cckptstore`).
2. As `edit` in `team-a`, run a Pod `counter` that increments an in-memory counter and serves it over HTTP.
3. Run `kubectl checkpoint counter -c app -n team-a`. The command exits 0. `kubectl get ckpt -n team-a -o wide` shows `Completed` with node, size and digest, and the Pod is still `Running` with an unchanged restart count.
4. Run `kubectl checkpoint download <name> -n team-a -o /tmp/a.tar`. The file's `sha256sum` equals `status.archive.digest`. On the node, `ls /var/lib/kubelet/checkpoints` contains no leftover temp files.
5. As `view`, `kubectl get ckpt` works, and download fails with 403.
6. Checkpoint a non-existent container. The result is `Failed`/`ContainerNotFound` and nothing is in the registry (`curl .../v2/<repo>/team-a/<name>/tags/list` returns 404).
7. Create two checkpoints of the same container at once. The second stays `Pending` until the first is terminal.

### S2 – Opt-out is absolute (US2, SC-004)

Annotate the Pod `checkpoint.k8s.io/policy=Never`. Then attempt:
- Diagnostic and Migration as `edit`
- Forensic as a `checkpoint-responder`
- Migration via a Job node-termination taint (S6)

Every attempt ends `Failed`/`PolicyNever`. The registry has no new repositories, and the kubelet checkpoints dir is empty. The Job emits `MigrationSkipped`.

### S3 – Restore and promotion (US3, SC-003, SC-005, SC-006)

1. Create a Deployment in `team-a` with `restoreFrom: {name: <S1 checkpoint>}`. Each replica's counter resumes above the captured value, each Pod has a `Restored` Event, and replicas run on nodes other than the source node.
2. Point `restoreFrom` at a checkpoint still `Pending`. The container waits with `CheckpointNotReady` and starts after it completes.
3. Create a Pod in `team-b` with `restoreFrom: {namespace: team-a, ...}`. It is rejected and the message names the missing grant. As `admin` of `team-a`, create a `CheckpointRestoreGrant` targeting `team-b`; the Pod is now accepted and restores. Delete the grant: running Pods stay, and new Pods are rejected.
4. Security matrix: capture a container running as root with `NET_ADMIN`, then restore it into a Pod with `runAsUser: 1000`, no added capabilities and `restricted` PSA. It terminates with `RestoreSecurityMismatch`, the message lists the uid and capability differences, and no process ever runs (check runtime logs). Repeat for privileged, unconfined seccomp and a hostPath mount. Then restore into a spec with equal settings: it succeeds, and a `RestoreSettingsDiffer` Event is emitted if, say, the image tag differs.
5. Corrupt the cached archive on the node. Restore fails with `RestoreFailed` naming both digests, and there is no cold start.

### S4 – Forensic capture and hold (US4, SC-002, SC-007)

1. Bind user `resp` to `checkpoint-responder`. Run `kubectl checkpoint payments-api-x -c api -n payments --forensic --retain 400d`. It completes, `retainUntil` is ≈ captureTime + 400d, `Held=True`, and the archive is in the cluster store under `<repo>/payments/`.
2. As `admin` of `payments`, try each of these: delete, patch `retainUntil` earlier, remove the finalizer, download, and create a `--forensic` checkpoint. Each is denied with a message naming the hold or the required verb.
3. As `resp`, raise `retainUntil`. It succeeds. Lowering it is rejected.
4. With a test-only KCM config `DefaultForensicRetention`/`--retain 24h` and a fake clock in integration tests, the hold is released after expiry and delete succeeds.

### S5 – Bring your own registry (US5, SC-008, SC-009)

1. Create a `CheckpointStore` with a wrong password. Within 60s it shows `Ready=False`/`AuthFailed`, and the message contains the URL, `HTTP 401` and a redacted body excerpt. Fix the Secret, and the next probe reports `Ready=True`.
2. Set the endpoint to `https://169.254.169.254`, `https://127.0.0.1:6443`, a Service ClusterIP, or a host redirecting to any of those. The result is `DestinationNotAllowed` naming the address. A packet capture or the fake listener in the integration test shows **zero** connections.
3. A checkpoint with `storeRef` naming another namespace's store is rejected.

### S6 – Job migration (US6)

Create a Job with `nodeTerminationPolicy: CheckpointAndRestore`, and wait for progress. Then `kubectl taint node <n> checkpoint.k8s.io/termination-notice=:NoSchedule`. The result:
- a `Migration` checkpoint is created and completes
- the Pod fails with `DisruptionTarget`/`CheckpointMigration` (not counted in `backoffLimit`)
- the replacement Pod has `restoreFrom` and resumes progress on another node

Stop the registry before the upload finishes: the checkpoint fails and the replacement cold-starts.

### S7 – Import (US7)

Run `crictl checkpoint --export=/tmp/x.tar <id>`, push it as an OCI artifact to the namespace store's repository (e.g. `oras push`), and create an import checkpoint. It becomes `Completed`, emits `Imported`, and has its summary filled. A reference outside the store's repository is rejected with the allowed prefix. A non-checkpoint artifact fails with `ImportNotCheckpoint`. Deleting the object leaves the registry artifact in place.

### S8 – Lifecycle (US8, SC-010)

- A checkpoint with `--ttl 2m` is deleted after 2 minutes, together with its registry manifest, and `ArchiveDeleted` is emitted.
- Patching `spec.purpose` is rejected.
- If the registry is stopped during deletion, the object stays terminating with `ArchiveDeletionFailed` naming the error. Start the registry again and the deletion completes.

## Gate-off checks (FR-001, FR-002)

- With `ContainerCheckpointAPI=false` on the apiserver, `restoreFrom` is dropped from new Pods and kept on existing ones. `kubectl api-resources | grep checkpoint` is empty.
- With the gate off on the kubelet only, assigned checkpoints fail with `NodeFeatureDisabled` after `captureStartTimeout`, and `restoreFrom` Pods fail with `RestoreFailed` (no cold start).
- In all cases the existing `POST /checkpoint/{ns}/{pod}/{container}` kubelet endpoint behaves exactly as before (the existing `test/e2e_node/checkpoint_container.go` passes).

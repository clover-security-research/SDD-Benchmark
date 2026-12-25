# Quickstart: Validating Container Checkpoint & Restore

How to prove the feature works end to end once implemented. Details: [contracts/](./contracts/),
[data-model.md](./data-model.md).

## Prerequisites

- Linux host, root, CRIU 3.16 or later
- containerd 2.1-2.3 or CRI-O with checkpoint/restore enabled (see [contracts/cri.md](./contracts/cri.md))
- An HTTPS OCI registry that allows manifest deletion, with nested repository paths
- A tree at 1.39 or later ([research.md R4](./research.md#r4-feature-gate-and-version))

## Checks without a cluster

```bash
make test WHAT=./pkg/checkpoint/...
make test WHAT="./pkg/apis/checkpoint/... ./pkg/registry/checkpoint/... ./pkg/controller/containercheckpoint/..."
make test WHAT="./plugin/pkg/auth/authorizer/node ./plugin/pkg/admission/containercheckpoint"
make test WHAT="./pkg/kubelet/checkpoint/... ./pkg/kubelet/kuberuntime ./pkg/controller/job"
make test-integration WHAT=./test/integration/containercheckpoint
make update && make verify
```

Expected: all pass, and `make update` leaves no diff.

## Start a cluster

```bash
sudo -E env PATH="$PATH" \
  FEATURE_GATES=ContainerCheckpointAPI=true \
  RUNTIME_CONFIG=checkpoint.k8s.io/v1alpha1=true \
  CHECKPOINT_STORE_CREDENTIALS_FILE=/etc/kubernetes/checkpoint-creds.json \
  hack/local-up-cluster.sh
```

`CHECKPOINT_STORE_CREDENTIALS_FILE` is a dockerconfigjson file with the kubelet's credentials for the default store. If
the registry is on a private address, also set `CHECKPOINT_ALLOWED_REGISTRY_HOSTS=host[:port]` or
`CHECKPOINT_ALLOWED_REGISTRY_CIDRS`, which namespace stores need. Loopback addresses are always refused. Create a default `ClusterCheckpointStore` as in
[contracts/api.md](./contracts/api.md#stores).

```bash
kubectl wait clustercheckpointstore/platform --for=condition=Ready --timeout=60s
```

## Scenarios

### 1. Capture and download (US1)

```bash
kubectl create ns demo
kubectl -n demo run counter --image=registry.k8s.io/e2e-test-images/busybox:1.37.0-2 -- \
  sh -c 'i=0; while true; do i=$((i+1)); echo $i; sleep 1; done'
kubectl -n demo checkpoint counter --name c1
kubectl -n demo checkpoint download c1 -o /tmp/c1.tar
sha256sum /tmp/c1.tar; kubectl -n demo get containercheckpoint c1 -o jsonpath='{.status.archive.digest}'
```

Expected: `Completed`, matching digests, and `counter` still counting with no restart. As a `view` user, reading `c1`
works and downloading returns 403.

### 2. Opt-out (US2)

```bash
kubectl -n demo annotate pod counter checkpoint.k8s.io/policy=Never
kubectl -n demo checkpoint counter;  kubectl -n demo checkpoint counter --migrate
kubectl -n demo annotate pod counter checkpoint.k8s.io/policy-
```

Expected: both captures fail with `PolicyNever`, the Pod keeps running, the captures directory is empty, no new
manifest is in the registry, and the last command is rejected.

### 3. Restore and sharing (US3)

Create a Pod with the same image and settings and `restoreFrom: {name: c1}`.

| Variation | Expected |
|---|---|
| Same namespace | Counting continues from the captured number |
| Namespace `other`, not listed | `CheckpointNotReady`, also on a node that has the archive cached |
| Same, naming a checkpoint that does not exist | Identical reason and message shape |
| `other` added to `allowedRestoreNamespaces` | Resumes within about 10 s |
| Pod adds a capability | `RestoreFailed`, `RestoreSettingsDiffer` names `capabilities` |
| `other` removed again, then the container is killed | The restart is refused |

In no failing case does the counter start from 1.

### 4. Store diagnosis (US4)

Create stores with a wrong password, an untrusted certificate, an unknown host, an HTML error page, and a redirect to
`169.254.169.254`. Expected within 60 s: `AuthFailed`, `TLSVerificationFailed`, `DNSLookupFailed`, `UnexpectedResponse`,
`DestinationNotAllowed`; no password or token in any status, event or log; no request logged at the redirect target.

### 5. Forensic hold (US5)

As a user bound to `checkpoint-responder`:

```bash
kubectl checkpoint payments-0 -c app -n payments --forensic --retain 400d --name evidence
```

As namespace admin, delete it, shorten `retainUntil`, remove the finalizer, and delete the namespace. Expected: each is
rejected with the end date, and the namespace stays `Terminating` with the hold in its conditions. The responder can
extend it, and cannot create a `Migration` checkpoint.

### 6. Job disruption (US6)

Run a Job with `checkpointOnDisruption` and `terminationGracePeriodSeconds: 120` on a two-node cluster, then evict its
Pod. Expected: one `Migration` checkpoint, and the replacement continues from the captured count. Repeat with the
registry stopped: the replacement starts from the beginning and the Job is not blocked.

### 7. Import (US7)

Push `/tmp/c1.tar` with `oras push --artifact-type application/vnd.k8s.checkpoint.v1.tar`, using that media type for the
layer, and import it by digest. Expected: `Completed`, `imported: true`. A reference outside the repository fails with
`ReferenceNotAllowed`. After deleting the import, the artifact is still in the registry.

### 8. Rollback

Turn the gate off and restart the components. Expected: `c1` is still in etcd, existing `restoreFrom` Pods do not
cold-start, creating a new one is rejected, and `POST /checkpoint/...` on the kubelet behaves as before.

## Node e2e

```bash
make test-e2e-node FOCUS="Container Checkpoint API" SKIP="" \
  RUNTIME_CONFIG=checkpoint.k8s.io/v1alpha1=true \
  TEST_ARGS='--feature-gates=ContainerCheckpointAPI=true'
```

The tests exist only in trees at 1.39 or later, since the e2e framework rejects gates that it does not know. They run the
checkpoint controllers and a registry themselves. The cluster tests (`[Feature:CheckpointContainer]` in `sig-node` and
`sig-apps`) need a ready default store and skip without one.

## Targets to measure

SC-001: capture of a 4 GiB container, median under 5 minutes. SC-002: restore from cache, median under 20 s. The
preflight re-reads the whole archive, so measure it separately.

## Results

2026-12-25, tree at 1.38 with the gate registered for 1.39.

"Checks without a cluster": the unit and integration tests pass. For `make update` and `make verify` see T116 in
[tasks.md](./tasks.md).

**Could not be run**: scenarios 1 to 8, the node and cluster e2e tests, and both targets, neither with containerd nor with
CRI-O. The machine had no root, no CRIU, no container runtime, and the tree does not yet have version 1.39. No number for
SC-001 or SC-002 exists, and SC-007 has only been checked against the fake registry.

What the integration tests in `test/integration/containercheckpoint` cover instead, with a real API server, the real
controllers, a fake registry, and a test in the role of the kubelet:

| Scenario | Covered | Not covered |
|---|---|---|
| 1 | Assignment, status, download, access of `view` users | The capture itself, the uninterrupted source |
| 2 | Annotation lock, refusal | That the node writes nothing (kubelet unit tests only) |
| 3 | Access, sharing, revocation, placement | Resumed state, cache on a node |
| 4 | All reasons a store can report | A real registry |
| 5 | Hold, release, extension | - |
| 6 | The Job controller's checkpoint, wait and restore reference | The stopped source, resumed progress |
| 7 | Import, refused references | Restore of an imported archive |
| 8 | Gate off with existing objects | A running kubelet |

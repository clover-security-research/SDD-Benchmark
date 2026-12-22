# Quickstart: Validating Container Checkpoint & Restore API

**Feature**: `001-container-checkpoint-api` | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

This is a validation guide, not an implementation guide. Each scenario maps to a spec user story and names the
contract it exercises. Object shapes: [data-model.md](./data-model.md); error texts:
[contracts/rest-and-admission.md](./contracts/rest-and-admission.md); CLI:
[contracts/kubectl-checkpoint.md](./contracts/kubectl-checkpoint.md).

## 0. Fast checks (no cluster)

```bash
make update                                    # generated code, OpenAPI, protobuf, bootstrap policy fixtures
make test WHAT=./pkg/apis/checkpoint/...        # validation, defaults
make test WHAT=./pkg/registry/checkpoint/...    # strategies, field selectors, archive subresource
make test WHAT=./plugin/pkg/admission/checkpoint
make test WHAT=./plugin/pkg/auth/authorizer/node
make test WHAT=./plugin/pkg/auth/authorizer/rbac/bootstrappolicy
make test WHAT=./pkg/checkpoint/...             # egress guard, registry client
make test WHAT=./pkg/controller/checkpoint/...
make test WHAT=./pkg/kubelet/checkpoint/...     # capture worker, restore policy comparison
make test WHAT=./pkg/api/pod                    # restoreFrom drop-disabled-field behaviour
make test WHAT=./staging/src/k8s.io/kubectl/pkg/cmd/checkpoint
make test-integration WHAT=./test/integration/checkpoint
make verify
```

Expected: all pass; `make verify` reports no diff in generated files, API rule violations, or boilerplate.

## 1. Test cluster

Requirements: a CRIU-capable node runtime (CRI-O ≥ 1.25 with `enable_criu_support = true`, or containerd ≥ 2.0 with
CRIU installed), and an OCI registry reachable from the control plane and nodes on a **non-blocked** address.

```bash
# local-up-cluster with the gates on; CONTAINER_RUNTIME_ENDPOINT points at CRI-O/containerd with CRIU
FEATURE_GATES=ContainerCheckpoint=true,ContainerCheckpointAPI=true \
RUNTIME_CONFIG=checkpoint.k8s.io/v1alpha1=true \
CONTAINER_RUNTIME_ENDPOINT=unix:///var/run/crio/crio.sock \
  hack/local-up-cluster.sh

export KUBECTL_CONTAINER_CHECKPOINT=true   # top-level `kubectl checkpoint`; otherwise use `kubectl alpha checkpoint`
```

Run an in-cluster registry (e.g. `registry:2`) and, because it lives on a private Service IP, leave
`--checkpoint-store-denied-cidrs` empty for the test or add the registry's IP to `--checkpoint-store-allowed-cidrs`.
Create a `ClusterCheckpointStore` with `default: true` and another (or the same) with `forensic: true`, pointing
at the registry with a `kubernetes.io/dockerconfigjson` Secret in `kube-system`.

Verify: `kubectl get clustercheckpointstores` shows `Ready=True` within 60 s.

Create namespaces `team-a`, `match-staging`, `match-prod`, and users bound to `view`, `edit`, `admin` in them and to
`checkpoint-responder` cluster-wide (impersonate with `--as`).

## 2. Scenarios

### S1 — Capture and download (Story 1, SC-001)

1. In `team-a`, run a Pod `counter` whose container `app` increments an in-memory counter and serves it over HTTP.
2. `kubectl --as=dev checkpoint counter -c app -n team-a --name c1`
   - Expect phases `Pending → Capturing → Uploading → Completed`; `status.nodeName`, `captureTime`,
     `archive.{reference,digest,sizeBytes}` and `summary` set; the Pod is still Running with restart count unchanged.
3. `kubectl --as=dev checkpoint download c1 -n team-a -o c1.tar` → digest verified.
4. `kubectl --as=viewer checkpoint download c1 -n team-a -o x.tar` → 403; `kubectl --as=viewer get ckpt c1` works.
5. Create two checkpoints of `app` back-to-back → the second stays `Pending` until the first is terminal.
6. Checkpoint a Pending Pod and a non-existent container → `Failed` `PodNotRunning` / `ContainerNotFound`.
7. On a node with a runtime lacking CRIU → `Failed` `RuntimeUnsupported` naming runtime and version.

### S2 — `Never` policy (Story 2, SC-004)

Annotate a Pod `checkpoint.k8s.io/policy: Never`. Attempt `Diagnostic` (as `dev`), `Forensic` (as `responder`),
`Migration` (`--migrate` as `dev`). Expect every one `Failed` `PolicyNever`, nothing in the registry for those names,
and `<kubelet-root>/checkpoint-api/` empty. Then annotate a Pod mid-capture (pause the runtime with a large memory
footprint) → `PolicyNever` if the annotation lands before the CRI call.

### S3 — Namespace store diagnostics and SSRF guard (Story 3, SC-007, SC-010)

1. As `admin` in `team-a`, create a `CheckpointStore` with a wrong password → within 60 s `Ready=False`
   `AuthFailed`, message has URL, HTTP status and ≤ 1 KiB excerpt, no credentials.
2. Fix the Secret → `Ready=True` on the next probe with no other change.
3. Endpoints `https://127.0.0.1`, `https://169.254.169.254`, a hostname resolving to `127.0.0.1`, and a registry that
   redirects or issues a token realm pointing at `169.254.169.254` → `Ready=False` `DestinationNotAllowed`, no
   response content in the message. Confirm with a listener on the blocked address that no connection arrived.
4. As `edit`, creating a store → 403.
5. A checkpoint naming a not-Ready store → `Failed` `StoreNotReady` with the store's message.

### S4 — Warm start, cross-namespace sharing (Story 4, SC-003, SC-006)

1. Capture `counter` in `match-staging` after the counter reaches a known value (`warm1`).
2. In `match-staging`, a Pod with `restoreFrom: {checkpointName: warm1}` → resumes at the captured value; Pod Event
   `Restored`; env/SA token from the new Pod (check the projected token's `iat`).
3. In `match-prod`, a Deployment (3 replicas) with `restoreFrom: {checkpointName: warm1, namespace: match-staging}` →
   containers wait `CheckpointNotShared`; registry access log shows no blob fetch from those nodes.
4. As `admin` in `match-staging`, create a `CheckpointShare` naming `warm1` and `match-prod` → all 3 replicas restore.
5. Delete the share → running replicas unaffected; scale to 4 → new replica waits `CheckpointNotShared`.
6. Reference a checkpoint still `Capturing` → `CheckpointNotReady`, then starts once `Completed`.
7. Delete the archive's layer blob from the registry (or restore on a node with a different runtime) →
   `RestoreFailed` with the cause; the container never starts cold.

### S5 — Privilege ceiling (Story 5, SC-005)

1. In a namespace labelled `pod-security.kubernetes.io/enforce=restricted`, import a crafted archive whose
   `spec.dump` records `privileged`, extra capabilities, UID 0 and a host bind mount.
2. Restore it into a restricted-compliant Pod → waiting `RestoreSettingsExceedPod`, message lists every exceeding
   setting, Event emitted, container never started (check runtime `crictl ps -a`).
3. Restore a normal archive into a Pod declaring a broader-but-allowed setting → runs; `RestoreSettingsDiffer` Event.
4. A Pod declaring `privileged: true` in that namespace → rejected by PSA as usual.

### S6 — Forensics (Story 6, SC-002, SC-008)

1. `kubectl --as=responder checkpoint suspect -c app -n team-a --forensic --retain 400d` → `Forensic` object, archive
   in the forensic store, `retainUntil` ≈ capture + 400 d, finalizer `checkpoint.k8s.io/forensic-hold`, container
   still running. Measure creation→`Completed` (target < 5 min).
2. As `team-a` `admin`: delete, shorten `retainUntil`, remove the finalizer, change labels → all 403 (A9–A11).
3. As responder: extend retention → OK; shorten → 403; download → digest verified.
4. As responder: create `Diagnostic` checkpoint → 403 (A1); create a Pod → 403.
5. As `admin`/`edit`: create a `Forensic` checkpoint → 403.
6. Import the forensic archive's reference into another checkpoint → rejected (outside prefix); a second captured
   checkpoint sharing the digest is deleted → forensic archive still present.
7. Set a short retention in a test (`--retain 2m`), wait → controller releases the hold; responder deletes → archive
   removed, `ArchiveDeleted` Event.

### S7 — Job migration (Story 7, SC-009)

1. Job annotated `checkpoint.k8s.io/on-preemption: Migrate`, a trainer that writes progress to stdout.
2. Simulate termination: create an `EvictionRequest` for the Pod (with `EvictionRequestAPI`) or taint the node with a
   key listed in `--checkpoint-preemption-taint-keys`.
3. Expect `Migration` checkpoint → `Completed`, container stopped, Pod evicted, replacement Pod on another node with
   `restoreFrom` set, progress continues from the captured step; checkpoint labelled `consumed-by`.
4. Same Job without the annotation → today's behaviour (cold restart).
5. Kill the node during `Uploading` → checkpoint `Failed` `NodeLost` after the timeout; replacement starts cold.

### S8 — Import (Story 8)

1. `crictl checkpoint` on a test node, wrap the tar as a single-layer checkpoint image, push to the team store.
2. `kubectl checkpoint import imp1 --reference <store-endpoint>/<repo>@sha256:… --store team-store` → `Completed`,
   `origin: Imported`, `Imported` Event.
3. Reference outside the store's repository → 422 naming the allowed prefix. Non-checkpoint image → `InvalidArchive`.
4. Delete `imp1` → artifact still in the registry.
5. Restore `imp1` → S5 checks apply.

### S9 — Gate off

Disable `ContainerCheckpointAPI` on one kubelet; a Pod with `restoreFrom` scheduled there waits `RestoreDisabled`.
Disable on the API server: existing objects still readable from etcd after re-enable; new Pods drop `restoreFrom`.

## 3. e2e suites

```bash
make test-e2e-node FOCUS="ContainerCheckpointAPI" \
  TEST_ARGS='--feature-gates=ContainerCheckpoint=true,ContainerCheckpointAPI=true' \
  CONTAINER_RUNTIME_ENDPOINT=unix:///var/run/crio/crio.sock

# against the cluster from step 1
go run hack/e2e.go -- --test --test_args="--ginkgo.focus=\[Feature:ContainerCheckpointAPI\]"
```

Expected: S1, S2, S4, S5, S6, S8 automated in e2e/e2e_node; S3 and the RBAC/forensic matrix in integration; S7 in e2e
with a taint-based trigger.

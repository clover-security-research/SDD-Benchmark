# Quickstart: Validating Container Checkpoint & Restore API

**Feature**: `001-container-checkpoint-api` | **Plan**: [plan.md](plan.md)

This is a validation guide, not an implementation guide. The API shapes are in [contracts/](contracts/) and the
semantics in [data-model.md](data-model.md).

## Prerequisites

- A Linux host able to run `hack/local-up-cluster.sh`, with a CRI runtime that implements checkpoint and the new
  `RestoreContainer` RPC, and with CRIU installed. Until runtimes ship it, use the fake runtime path in the node e2e
  tests (scenario 9).
- An OCI registry reachable over HTTPS, e.g. `registry:2` with a self-signed CA, at an address **not** in a blocked
  range. Because local-up uses loopback, add it with `--checkpoint-egress-allowed-cidrs` in local setups only.
- `oras` CLI, used only to push a hand-crafted archive for scenarios 6 and 8.

## Setup

```bash
export FEATURE_GATES=ContainerCheckpoint=true,ContainerCheckpointAPI=true
export RUNTIME_CONFIG=checkpoint.k8s.io/v1alpha1=true
export KUBECTL_CONTAINER_CHECKPOINT=true
hack/local-up-cluster.sh   # plus KCM/apiserver flags: --checkpoint-default-store-credentials-file, --checkpoint-egress-allowed-cidrs=<registry ip>/32
```

Then:

1. Create a `ClusterCheckpointStore` with `default: true` that points at the registry.
2. Create namespaces `team-a`, `match-staging`, `match-prod` and `payments`.
3. Create users `dev` (edit in `team-a`), `viewer` (view in `team-a`) and `responder` (bound to `checkpoint-responder`).

## Automated validation

```bash
make test WHAT=./pkg/apis/checkpoint/... GOFLAGS=-v
make test WHAT="./pkg/registry/checkpoint/... ./plugin/pkg/admission/checkpoint/... ./plugin/pkg/auth/authorizer/node/..."
make test WHAT="./pkg/checkpoint/... ./pkg/controller/checkpoint/... ./pkg/kubelet/checkpointapi/..."
make test WHAT=./staging/src/k8s.io/kubectl/pkg/cmd/checkpoint
make test-integration WHAT=./test/integration/checkpoint
make test-e2e-node FOCUS='ContainerCheckpointAPI'   # node e2e
make verify   # generated code, API rules, feature-gate lists, boilerplate
```

**Expected**: all tests pass, and `make verify` is clean with no hand-edited generated files.

## Manual end-to-end scenarios

Each scenario maps to a spec user story. "Expect" lines are the pass criteria.

| # | Story | Steps | Expect |
|---|---|---|---|
| 1 | US1 | As `dev`: `kubectl checkpoint web-1 -c app -n team-a --wait`, then `kubectl checkpoint download <name> -o w.tar` | Phases go Pending→Capturing→Uploading→Completed. `status.archive` is populated. `sha256sum w.tar` = `status.archive.digest`. The container still runs, and no node-local tar remains under the kubelet checkpoints dir. |
| 1b | US1-AS5 | As `viewer`: `kubectl get ckpt -n team-a`, then the download | The list works. The download fails with `Forbidden … containercheckpoints/archive`. |
| 1c | US1-AS3/4 | Checkpoint a Succeeded Pod, a wrong container name, then two checkpoints of one container back-to-back | `PodNotRunning`, `ContainerNotFound`. The second checkpoint stays Pending until the first is terminal. |
| 2 | US2 | Checkpoint a counter app in `match-staging`, create a Deployment with `restoreFrom` (no grant) in `match-prod`, then add a `CheckpointRestoreGrant` in `match-staging` with `from: [{namespace: match-prod}]` | Without the grant, ReplicaSet Pod creation is rejected with the grant message. After the grant, the replicas run, the counter continues from the captured value, and each Pod has a `Restored` event. The registry access log shows one blob GET per node. |
| 3 | US3 | Use `oras push` with a tar whose `spec.dump` has `privileged: true`, `CAP_SYS_ADMIN` and a `/host` bind mount, import it in a `restricted` PSA namespace, then restore it | The container waits with `RestoreSettingsExceedPod`. The event lists privileged, capabilities and mount. No process starts (`crictl ps -a` shows no running container). |
| 4 | US4 | Create a `CheckpointStore` with a wrong password, then one with endpoint `https://169.254.169.254`, then one with `http://…` | `Ready=False AuthFailed` within 60 s, with the URL, `HTTP 401` and an excerpt. `DestinationNotAllowed` names the link-local rule. The `http://` store is rejected at create with `only HTTPS endpoints are accepted`. Fixing the Secret gives `Ready=True` on the next probe. |
| 5 | US5 | As `responder`: `kubectl checkpoint pay-1 -c api -n payments --forensic --retain 400d --wait`; as `payments` admin: delete it, remove the finalizer, lower `retentionSeconds`; as `responder`: raise it; as `responder`: create a Diagnostic checkpoint | It is stored in the forensic/default store, and `status.retainUntil` ≈ now+400d. Every admin action is denied with the missing `release` permission. The extension succeeds. The Diagnostic create is denied (`containercheckpoints/capture`). |
| 6 | US6 | Annotate a Pod `checkpoint.k8s.io/policy: Never`, request Diagnostic, Migration and Forensic captures, then label the namespace instead | All end `Failed/PolicyNever`. There are no new registry manifests and no node-local file. |
| 7 | US7 | Create a Job with `checkpoint.k8s.io/migrate-container: trainer`, then `kubectl taint node <n> checkpoint.k8s.io/termination-notice=:NoSchedule` | A Migration checkpoint is Completed, then the Pod is evicted. The replacement Pod has `restoreFrom` and anti-affinity to `<n>`, and resumes from its progress. |
| 8 | US8 | Use `oras push` with a `crictl checkpoint` tar into the team store's repository, then create an import checkpoint by digest. Then try a reference outside the prefix, and delete the import. | It becomes Completed with an `Imported` event. The out-of-prefix reference is rejected, naming the allowed prefix. After the delete, the artifact is still in the registry (`oras manifest fetch` succeeds). |
| 9 | TTL / cleanup | Create a Diagnostic checkpoint with `--ttl 2m` | It is deleted after ~2 m with an `ArchiveDeleted` event, and the manifest returns 404 in the registry. |
| 10 | Gate off | Restart the apiserver with the gate off and create a Pod with `restoreFrom` | The field is dropped on create. Existing checkpoint objects remain readable. |

## Security regression checks (must stay green)

These map to SC-006 through SC-011:

| Check | Coverage |
|---|---|
| SC-006 | Policy-Never matrix: integration plus node e2e. |
| SC-007 | Over-privileged archive table, one row per dimension and per PSA level: unit tests for the kubelet pre-check, plus node e2e. |
| SC-008 | Grant admission and Node authorizer tests; RBAC tests that `view` cannot GET `archive`. |
| SC-009 | Forensic hold admission matrix, with the namespace `admin` as the actor. |
| SC-010 | Egress transport tests: loopback, `169.254.169.254`, IPv4-mapped IPv6, a DNS name resolving to a blocked IP, a redirect to a blocked IP, a token `realm` on a blocked IP, and 6 redirects. |
| SC-011 | Deletion and cleanup tests against the in-process registry, covering both captured and imported origins. |

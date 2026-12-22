# Quickstart: Validating Container Checkpoint & Restore API

**Feature**: `001-container-checkpoint-restore` | **Plan**: [plan.md](./plan.md)

Validation guide only. Field details: [data-model.md](./data-model.md); API/RBAC/CLI contracts: [contracts/](./contracts/).

## 1. Automated checks (no cluster)

```sh
make test WHAT=./pkg/apis/checkpoint/...                  # validation, defaulting
make test WHAT=./pkg/registry/checkpoint/...              # strategies, retention/archive subresources
make test WHAT=./plugin/pkg/admission/containercheckpoint # purpose verbs, policy Never, grants, forensic delete
make test WHAT=./plugin/pkg/auth/authorizer/node          # graph edges for checkpoints/stores/secrets
make test WHAT=./plugin/pkg/admission/noderestriction     # kubelet status-update limits
make test WHAT=./pkg/checkpoint/registry/...              # egress guard, OCI client, redaction
make test WHAT=./pkg/controller/containercheckpoint/...   # queueing, deadlines, TTL, hold, import, cleanup
make test WHAT=./pkg/controller/checkpointstore/...        # probe reasons and messages
make test WHAT=./pkg/kubelet/checkpointrestore/...        # settings comparator, cache, capture worker
make test WHAT=./pkg/controller/job                       # migrate-on-eviction responder
make test WHAT=./staging/src/k8s.io/kubectl/pkg/cmd/checkpoint
make test-integration WHAT=./test/integration/containercheckpoint
hack/verify-codegen.sh && hack/verify-featuregates.sh && hack/verify-api-groups.sh
```

Expected: all pass. The integration suite must include the RBAC matrix of [authorization.md](./contracts/authorization.md)
(view/edit/admin/checkpoint-responder × create per purpose, archive, forensicarchive, retention, delete) — this
covers SC-001 (control-plane half), SC-006 (grant half) and SC-007.

## 2. Local cluster

Prerequisites: Linux host with CRIU ≥ 3.19, a CRI runtime that advertises `RuntimeFeatures.container_restore`
(for runtimes that do not yet, the restore scenarios fail with `RestoreFailed`, which is itself scenario 2.7), and a
local HTTPS registry (e.g. `registry:2` with a self-signed cert).

```sh
FEATURE_GATES=ContainerCheckpoint=true,ContainerCheckpointAPI=true,EvictionRequestAPI=true \
  CONTAINER_RUNTIME_ENDPOINT=unix:///run/containerd/containerd.sock hack/local-up-cluster.sh
```

Because the registry runs on the host, start controller-manager/apiserver/kubelet with
`--checkpoint-store-egress-allow-cidrs=<registry-ip>/32` (and `checkpointRestore.storeEgress.allowCIDRs` in kubelet
config); without it the store must report `EndpointNotAllowed` — which is scenario 5.3.

Create a `ClusterCheckpointStore` with `default: true` pointing at the registry, its credential Secret in
`kube-system`, and namespaces `team-a`, `team-b`, `payments`, `match-staging`, `match-prod`. Bind user `dev` to
`edit` in `team-a`, `viewer` to `view` in `team-a`, `responder` to `checkpoint-responder` cluster-wide.

## 3. Scenarios

Run as the stated user with `kubectl --as=<user>`. Expected outcomes reference spec acceptance scenarios.

| # | Action | Expected |
|---|---|---|
| 3.1 | `dev`: run a counter Pod `web-1/app` in `team-a`; `kubectl alpha checkpoint web-1 -c app --wait` | `Completed`; `status.archive`, `summary` set; `app` restartCount unchanged; nothing in `/var/lib/kubelet/checkpoints/` (US1#1, FR-008) |
| 3.2 | Create two checkpoints of `web-1/app` back-to-back | second shows `Queued=True` until first finishes (US1#2) |
| 3.3 | Checkpoint a non-existent container | `Failed`, `ContainerNotFound` naming pod and container (US1#3) |
| 3.4 | Deployment `replicas: 3` in `team-a` with `restoreFrom.checkpoint.name` of 3.1 | each replica continues from captured counter; `Restored` Event (US2#1) |
| 3.5 | Pod in `team-b` restoring the `team-a` checkpoint | Pod CREATE rejected with grant message (US2#3); add `team-b` to `restoreGrant` → succeeds (US2#2) |
| 3.6 | Restore into a Pod declaring fewer capabilities / non-privileged when the archive was privileged | container waits `RestoreSettingsExceedPod`, Event lists settings, never starts (US2#5) |
| 3.7 | `responder`: `kubectl alpha checkpoint web-1 -c app -n team-a --forensic --retain 400d --wait` | `Forensic`, finalizer present, `retainUntil ≈ capturedAt+400d`, archive in forensic store (US3#1) |
| 3.8 | As `team-a` admin: delete it, remove finalizer, shorten `retainUntil`, `download`, restore it | all rejected with specific messages (US3#3–5, SC-007) |
| 3.9 | `responder`: `kubectl alpha checkpoint download <forensic> -o ev.tar` | file written, digest verified (US3#4) |
| 3.10 | `responder`: create `Diagnostic` / `--migrate` checkpoint | rejected: missing `capture` / `migrate` verb (FR-034) |
| 3.11 | Annotate a Pod `checkpoint.k8s.io/policy: Never`; attempt Diagnostic, `--migrate`, `--forensic` | all rejected / `Failed PolicyNever`; registry has no new repo, node dir empty (US4, SC-005) |
| 3.12 | Create `CheckpointStore`s: wrong password, SSO HTML page, unreachable, `https://169.254.169.254`, `http://…` | `AuthFailed` with URL/status/body excerpt (credentials redacted), `InvalidResponse`, `Unreachable`, `EndpointNotAllowed`, create rejected — each within 90 s; fixing the password → `Ready=True` within 90 s (US5, SC-004) |
| 3.13 | Job annotated `checkpoint.k8s.io/migrate-on-eviction: trainer`; create an `EvictionRequest` for its Pod | `Migration` checkpoint completes, container stops after upload, replacement Pod restores and continues counter (US6#1) |
| 3.14 | Push a `crictl checkpoint` tar as an OCI artifact to the team repo; `kubectl alpha checkpoint import` | `Completed` with summary; restore works (US7#1); a reference to another repo is rejected (US7#2) |
| 3.15 | `viewer`: `download` | `403` naming `containercheckpoints/archive` (US8#2) |
| 3.16 | Checkpoint with `--ttl 2m` | object and registry manifest gone within ~2 min + 10 min max; `ArchiveDeleted` Event (US9#1, SC-008) |

## 4. Node e2e

```sh
make test-e2e-node FOCUS="ContainerCheckpointAPI" TEST_ARGS='--feature-gates=ContainerCheckpoint=true,ContainerCheckpointAPI=true'
```

Covers capture → upload → restore on one node, settings exceed/differ, `checkpointRestore.enabled: false`, cache
reuse (second restore faster, `checkpoint_restore_duration_seconds{cached="true"}`), and policy re-check on the node.

## 5. Gate off

Restart components with `ContainerCheckpointAPI=false`: creating `containercheckpoints` fails with
`the server could not find the requested resource`; new Pods have `restoreFrom` dropped; existing objects in etcd
and archives in the registry are untouched.

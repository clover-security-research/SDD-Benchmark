# Quickstart: validating Container Checkpoint & Restore API

Runnable scenarios proving each user story. Contracts: [contracts/](./contracts/); fields: [data-model.md](./data-model.md).

## Prerequisites

- Linux host with CRIU ≥ 3.19 and a checkpoint-capable runtime (CRI-O ≥ 1.25 with `enable_criu_support = true`, or containerd ≥ 2.0).
- A local HTTPS OCI registry reachable from nodes and control plane at a non-blocked address (e.g. `registry:2` with a self-signed cert on a host IP outside Pod/Service CIDRs), plus a second registry instance configured to return 401 for testing.
- Build from this branch: `make WHAT="cmd/kube-apiserver cmd/kube-controller-manager cmd/kubelet cmd/kubectl"`.

## Automated checks

```bash
make update                                         # regenerate after API changes; must produce no diff afterwards
make verify WHAT=codegen                            # or full `make verify`
make test WHAT=./pkg/apis/checkpoint/...
make test WHAT=./pkg/apis/core/validation
make test WHAT=./pkg/registry/checkpoint/...
make test WHAT=./pkg/checkpoint/...                 # destination policy, registry client, sanitizer, archive, security comparator
make test WHAT=./plugin/pkg/admission/containercheckpoint
make test WHAT=./plugin/pkg/admission/noderestriction
make test WHAT=./plugin/pkg/auth/authorizer/node
make test WHAT=./plugin/pkg/auth/authorizer/rbac/bootstrappolicy   # updates testdata via UPDATE_BOOTSTRAP_POLICY_FIXTURE_DATA=true
make test WHAT=./pkg/controller/containercheckpoint/...
make test WHAT=./pkg/controller/job
make test WHAT=./pkg/kubelet/checkpoint/...
make test WHAT=./pkg/kubelet/kuberuntime
make test WHAT=./staging/src/k8s.io/kubectl/pkg/cmd/checkpoint
make test-integration WHAT=./test/integration/containercheckpoint
make test-integration WHAT=./test/integration/etcd
```

Expected: all pass. Integration suite must include the RBAC matrix (SC-007), opt-out × purpose × requester (SC-006), cross-namespace without grant (SC-008), and blocked destinations including redirect-to-loopback and DNS rebinding (SC-009).

Node e2e (real runtime):

```bash
make test-e2e-node FOCUS="ContainerCheckpointAPI" \
  TEST_ARGS='--feature-gates=ContainerCheckpointAPI=true,ContainerCheckpoint=true'
make test-e2e-node FOCUS="Checkpoint Container"     # existing suite, gate OFF: must pass unmodified (SC-010)
```

## Local cluster

```bash
FEATURE_GATES=ContainerCheckpointAPI=true,EvictionRequestAPI=true \
RUNTIME_CONFIG="checkpoint.k8s.io/v1alpha1=true,lifecycle.k8s.io/v1alpha1=true" \
CONTAINER_RUNTIME_ENDPOINT=unix:///var/run/crio/crio.sock \
hack/local-up-cluster.sh
```

Create the default store (operator) with a dockerconfigjson Secret in `kube-system`, and configure the kubelet credential provider for the registry host (see [contracts/configuration.md](./contracts/configuration.md)). Expect `kubectl get clustercheckpointstores` → `READY=True` within 60 s.

## Scenario 1 — capture & download (US1)

```bash
kubectl create ns team-a
kubectl create rolebinding dev --clusterrole=edit --user=dev -n team-a
kubectl create rolebinding viewer --clusterrole=view --user=viewer -n team-a
kubectl -n team-a run api-1 --image=registry.k8s.io/e2e-test-images/agnhost:2.68.0 -- netexec
kubectl --as=dev -n team-a checkpoint api-1 -c api-1
kubectl --as=dev -n team-a checkpoint download <name> -o /tmp/a.tar
kubectl --as=viewer -n team-a checkpoint download <name> -o /tmp/b.tar
```

Expect: phases `Pending → Capturing → Uploading → Completed`; status has node, captureTime, archive (reference/digest/size), summary; Pod still `Running`, restartCount 0; `sha256sum /tmp/a.tar` equals `status.archive.digest`; viewer download → 403. No file left in `/var/lib/kubelet/checkpoints/` on the node. With `ttlSecondsAfterCompletion: 60`, object and registry manifest gone after ~1 min with `ArchiveDeleted` event.

## Scenario 2 — opt-out (US2)

```bash
kubectl -n team-a annotate pod api-1 checkpoint.k8s.io/policy=Never
kubectl --as=dev -n team-a checkpoint api-1 -c api-1                # Diagnostic
kubectl --as=dev -n team-a checkpoint api-1 -c api-1 --migrate      # Migration
kubectl --as=responder -n team-a checkpoint api-1 -c api-1 --forensic
# legacy endpoint as cluster-admin:
kubectl get --raw "/api/v1/nodes/<node>/proxy/checkpoint/team-a/api-1/api-1" -X POST
```

Expect: every checkpoint `Failed/PolicyNever`; no registry manifest; legacy endpoint returns 403 naming `checkpoint.k8s.io/policy`.

## Scenario 3 — namespace store diagnostics (US3)

Create `CheckpointStore`s pointing at: the good registry; the 401 registry; a server returning an HTML SSO page; `https://127.0.0.1:5000`; `https://169.254.169.254`; a hostname whose DNS resolves to a Service ClusterIP; a registry that redirects to `https://localhost`.

Expect within 60 s: `Ready=True`; `AuthFailed` with URL + 401 + ≤1 KiB excerpt and no password/token; `AuthFailed`/`EndpointUnreachable` with sanitized HTML excerpt; three/four `EndpointNotAllowed` naming host, IP and rule; no request logged by a listener on 127.0.0.1. Fix the Secret → `Ready=True` next probe. `edit` user creating a store → 403. Checkpoint with `storeRef` to another namespace's store → 422.

## Scenario 4 — restore and cross-namespace (US4)

1. Run agnhost with in-memory state, checkpoint it in `match-staging`.
2. Deployment in `match-staging` with `restoreFrom` → `Restored` event, state present.
3. Deployment (3 replicas, 2 nodes) in `match-prod` referencing `match-staging/<cp>` without grant → ReplicaSet `FailedCreate` naming missing grant; create `CheckpointRestoreGrant` in `match-staging` → replicas restore; kubelet metric `kubelet_container_checkpoint_cache_hits_total` > 0, one registry blob GET per node in registry logs.
4. Restoring Pod with `capabilities.drop: [ALL]` against an archive recorded with default caps → `RestoreFailed` listing capabilities; with `privileged: true` archive and non-privileged Pod → `RestoreFailed` listing `privileged`.
5. Reference a `Pending` checkpoint → Pod `ContainerCreating`, waiting reason `CheckpointNotReady`, starts after completion.
6. Mismatched image → `RestoreFailed` naming both images; tampered registry blob → `DigestMismatch`.

## Scenario 5 — forensic hold (US5)

```bash
kubectl create clusterrolebinding resp --clusterrole=checkpoint-responder --user=responder
kubectl create ns payments; kubectl create rolebinding adm --clusterrole=admin --user=nsadmin -n payments
kubectl --as=responder -n payments checkpoint payments-api-6f8-qwz -c api --forensic --retain 400d
```

Expect: object has `retainUntil ≈ captureTime + 400d`, finalizer `checkpoint.k8s.io/forensic-hold`, stored in default store. As `nsadmin`: create Forensic → 403; delete, remove finalizer, shorten `retainUntil`, edit labels, download → all rejected. As responder: extend `retainUntil` → OK; shorten → 422; download → digest verifies. Audit log contains create, CONNECT archive, update with user `responder`. With `retainUntil` set ~2 min ahead (test config), controller removes finalizer after expiry; delete then removes archive.

## Scenario 6 — Job migration (US6)

Create an Indexed Job annotated `checkpoint.k8s.io/migrate-on-preemption: "true"`; verify its Pods list responder `checkpoint.k8s.io/job-migration`. Create an `EvictionRequest` for one Pod (simulating a node termination handler). Expect `Migration` checkpoint `Completed` before the Pod terminates; replacement Pod has `restoreFrom` and resumes progress on a different node (cordon the original). With `activeDeadlineSeconds: 1` forced, expect `CaptureDeadlineExceeded` and cold replacement with event. With the opt-out annotation on the Pod template → `CheckpointSkipped`.

## Scenario 7 — import (US7)

Push an archive produced in scenario 1 (download + push with the artifact layout in [contracts/oci-artifact.md](./contracts/oci-artifact.md)) to the namespace store by tag; create an import checkpoint.

Expect: `Completed`, `Imported` event, `archive.imported=true`, reference pinned to `@sha256:`. Import pointing at another prefix or at the default store → 422 with allowed prefix. Non-checkpoint artifact → `UnknownMediaType`/`InvalidArchive`. Delete import → artifact still in registry. Kubelet `allowImportedRestore: false` → restore `RestoreFailed` saying imported restores are disabled.

## Gate off

Restart components without the gate: `kubectl api-resources | grep checkpoint.k8s.io` empty; Pod with `restoreFrom` created → field dropped; existing node e2e checkpoint suite passes unmodified.

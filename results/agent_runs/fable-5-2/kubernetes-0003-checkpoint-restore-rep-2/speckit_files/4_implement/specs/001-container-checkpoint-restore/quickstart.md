# Quickstart: validating Container Checkpoint & Restore

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

How to prove the feature works once implemented. Object shapes are in [contracts/api.md](./contracts/api.md); settings in [contracts/operations.md](./contracts/operations.md).

## 1. Checks that need no cluster

```bash
make update                      # after API, proto, feature-gate or RBAC changes
make verify
make test WHAT=./pkg/apis/checkpoint/... GOFLAGS=-v
make test WHAT=./pkg/registry/checkpoint/...
make test WHAT=./pkg/checkpoint/...                       # registry client, egress policy
make test WHAT=./pkg/controller/containercheckpoint/...
make test WHAT=./pkg/kubelet/containercheckpoint/...
make test WHAT=./plugin/pkg/admission/containercheckpoint/...
make test WHAT=./plugin/pkg/auth/authorizer/node/...
make test WHAT=./plugin/pkg/admission/noderestriction/...
make test WHAT=./plugin/pkg/auth/authorizer/rbac/bootstrappolicy/...
make test WHAT=./staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/...
make test-integration WHAT=./test/integration/checkpoint
make test-integration WHAT=./test/integration/etcd
```

Expected: all pass. `test/integration/checkpoint` runs a real kube-apiserver and controller with an in-process TLS registry and a fake node identity. It is where the security rules are proven:

| Scenario (spec) | What the test asserts |
|---|---|
| US1.5, US1.6, US4.6, US5.7 | RBAC matrix for `view` / `edit` / `admin` / `checkpoint-responder` / outsider, including `archive` |
| US2.3, US2.4, SC-009 | node identity gets `403` on checkpoint, store and Secret without a grant; `200` with one; `403` again after the grant is removed |
| US4.5, SC-010 | store pointing at loopback, link-local, service range — directly, via redirect, via token realm, via a rebinding resolver — yields `EndpointNotAllowed`, and the target server records zero requests |
| US4.2 | `AuthFailed` message has URL, status and ≤ 1 KiB excerpt with the credential redacted |
| US5.2 – US5.4, SC-007 | delete / shorten / clear by `edit`, `admin` and responder refused before `retainUntil`; extend by responder accepted; delete accepted afterwards |
| US6.2 | import outside store, by tag, wrong artifact type, oversize |
| FR-036 | a node-written bogus `archive.reference` does not change what `…/archive` serves |
| FR-038 | download number N+1 gets `429`; unrelated requests stay fast |
| SC-013 | gate off: group absent from discovery, `restoreFrom` dropped |

## 2. Local cluster

Prerequisites: Linux node with CRIU and a container runtime that advertises `container_restore` (see [contracts/pod-restore.md](./contracts/pod-restore.md)); a registry reachable over HTTPS for the default store.

```bash
FEATURE_GATES=ContainerCheckpointAPI=true \
RUNTIME_CONFIG=checkpoint.k8s.io/v1alpha1=true \
hack/local-up-cluster.sh
```

Create the default store as cluster admin: a `kubernetes.io/dockerconfigjson` Secret in `kube-system` and a `ClusterCheckpointStore` with `default: true`.

```bash
kubectl get clustercheckpointstore            # READY=True within ~70s
```

### US1 — capture and download

```bash
kubectl create ns demo
kubectl -n demo run counter --image=registry.k8s.io/e2e-test-images/busybox:1.37.0-1 -- sh -c 'i=0; while true; do i=$((i+1)); echo $i; sleep 1; done'
kubectl -n demo checkpoint counter -c counter --name c1 --as=dev --as-group=demo-editors   # bound to `edit`
kubectl -n demo get containercheckpoint c1
kubectl -n demo checkpoint download c1 -o /tmp/c1.tar --as=dev --as-group=demo-editors
```

Expected: phases `Pending → Capturing → Uploading → Completed`; the Pod keeps counting; `/tmp/c1.tar` exists and its `sha256sum` equals `status.archive.digest`. With a `view`-only user the download is `Forbidden`.

### US2 — restore

Create a Pod in `demo` with the same image and security settings and `restoreFrom: {name: c1}`.

Expected: its log continues from the captured count rather than from 1; event `Restored`.

Negative checks:

| Action | Expected |
|---|---|
| Same Pod in namespace `other`, `restoreFrom: {name: c1, namespace: demo}`, no grant | container `Waiting`, reason `CheckpointNotPermitted` |
| Create `CheckpointRestoreGrant` in `demo` for `other` / `c1` | the Pod starts restored on its next retry |
| Pod with `restoreFrom` and `securityContext.privileged: true` (capture was unprivileged) | `RestoreFailed`, event `RestoreSettingsDiffer`; never runs |
| `restoreFrom: {name: missing}` | `ContainerCreating`, reason `CheckpointNotReady` |

### US3 — opt-out

```bash
kubectl -n demo annotate pod counter checkpoint.k8s.io/policy=Never
kubectl -n demo checkpoint counter -c counter --name c2
```

Expected: exit 1, `Failed`, reason `PolicyNever`; no file under the kubelet's `checkpoints/api` directory and no new repository in the registry. Same with `--migrate` and with `--forensic` as a responder.

### US4 — team store diagnostics

Create a `CheckpointStore` in `demo` whose Secret has a wrong password.

Expected: `Ready=False`, reason `AuthFailed`, message with URL, status and registry body, no password. Fix the registry account → `Ready=True` at the next probe. A store with `endpoint: https://169.254.169.254` → `EndpointNotAllowed`, no body in the message.

### US5 — forensic

```bash
kubectl create clusterrolebinding soc --clusterrole=checkpoint-responder --user=responder
kubectl -n demo checkpoint counter2 -c counter2 --forensic --retain 400d --name f1 --as=responder
kubectl -n demo delete containercheckpoint f1 --as=dev --as-group=demo-editors   # Forbidden
kubectl -n demo checkpoint download f1 -o /tmp/f1.tar --as=dev --as-group=demo-editors   # Forbidden
kubectl -n demo checkpoint download f1 -o /tmp/f1.tar --as=responder             # ok, digest matches
```

### US6 — import

Push `/tmp/c1.tar` into the team store's repository with any OCI artifact tool using the artifact and layer media types in [contracts/store-and-artifact.md](./contracts/store-and-artifact.md), then create a `ContainerCheckpoint` with `source.import.reference` set to the pushed manifest digest.

Expected: `Completed` without any capture; a Pod restores from it; deleting it leaves the artifact in the registry.

### US7 — migration

Requires `EvictionRequestAPI=true` as well. Create a Job with `checkpointOnEviction.containerName` set, wait for progress, then create an `EvictionRequest` for its Pod (the stand-in for a node termination notice).

Expected: a `Migration` checkpoint completes, the Pod ends `Failed/Migrated`, the replacement Pod carries `restoreFrom` and resumes on another node. Without the Job field: behaviour as today.

## 3. End-to-end suites

```bash
make test-e2e-node FOCUS="ContainerCheckpointAPI" FEATURE_GATES=ContainerCheckpointAPI=true
# cluster e2e: test/e2e/node, label [Feature:ContainerCheckpointAPI]
```

Tests that need real restore skip when the runtime does not advertise `container_restore`.

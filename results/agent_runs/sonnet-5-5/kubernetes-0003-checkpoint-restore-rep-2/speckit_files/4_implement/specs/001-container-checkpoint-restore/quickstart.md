# Quickstart: validating the feature end to end

This is a validation guide. Implementation detail is in `tasks.md` (produced by `/speckit-tasks`). Types and rules referenced here are in [data-model.md](data-model.md) and [contracts/](contracts/).

## Prerequisites

- A cluster (or `local-up-cluster.sh`) with `--feature-gates=ContainerCheckpoint=true,ContainerCheckpointAPI=true` on apiserver, controller-manager, kubelet; `--runtime-config=checkpoint.k8s.io/v1alpha1=true`; the `CheckpointPolicy` admission plugin enabled.
- Nodes with containerd ≥ 2.0 (or CRI-O ≥ 1.25) and CRIU.
- An OCI registry reachable from nodes and control plane. Allow its address through the endpoint policy if it is on a private range.
- Default `ClusterCheckpointStore` created by the operator.

## Fast checks (no cluster needed)

```bash
make update                                  # generated code, openapi, RBAC fixtures
make verify
make test WHAT=./pkg/apis/checkpoint/...
make test WHAT=./pkg/registry/checkpoint/...
make test WHAT=./pkg/util/ociregistry/...
make test WHAT=./pkg/controller/checkpoint/...
make test WHAT=./plugin/pkg/admission/checkpoint/...
make test WHAT=./plugin/pkg/auth/authorizer/rbac/bootstrappolicy/...
make test WHAT=./pkg/kubelet/containercheckpoint/...
make test WHAT=./staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/...
make test-integration WHAT=./test/integration/checkpoint
```

Expected: all pass. Integration tests exercise the fake registry for probe, SSRF, token flow, capture orchestration (with a fake kubelet), and admission/forensic rules.

## Scenarios (map to spec stories)

1. **Capture (Story 1, SC-001)**: as a user with only `edit`, `kubectl checkpoint web-0 -c server -n demo`. Expect `Completed`, digest, size, summary, container still `Running`. Request a second one while the first is `Capturing`; expect `Pending` then proceed.
2. **Restore (Story 2)**: Pod with `restoreFrom: {name: <ckpt>}` resumes captured state (check process start time and in-memory counter), `Restored` event on the Pod. Deployment at 40 replicas: node cache shows one fetch per digest per node. Non-completed checkpoint: Pod `ContainerCreating` with `CheckpointNotReady`.
3. **Cross-namespace (Story 2.6)**: from namespace `prod`, reference `staging/ckpt` without grant → rejected with the missing-`restore` message. Grant via RoleBinding in `staging`, retry → accepted.
4. **Privilege widening (FR-016, SC-007)**: import or craft an archive recorded as privileged, restore into a `restricted` Pod → `RestoreFailed` listing each differing setting. A benign difference → `RestoreSettingsDiffer` event, container runs.
5. **Opt-out (Story 3, SC-004)**: annotate Pod `checkpoint.k8s.io/policy: Never`. Request Diagnostic, Migration and Forensic as each role → `PolicyNever`, and registry and node temp dir stay empty. Add annotation mid-`Pending`: fails at start.
6. **Stores (Story 4, SC-005, SC-010)**: bad password → `Ready=False`, `AuthFailed`, message with URLs, statuses, ≤1 KiB bodies, no credentials. Point a store at `http://127.0.0.1`, `169.254.169.254` or a redirecting registry → refused, nothing from the target appears in status.
7. **Forensic (Story 5, SC-006)**: as `checkpoint-responder` run `kubectl checkpoint POD -c C -n NS --forensic --retain 400d`. As namespace admin try delete, shorten `retainUntil`, strip finalizer → all refused. Extending works. TTL never applies. Controller releases after date (test clock or short retention in integration).
8. **Download (Story 6, SC-008)**: `kubectl checkpoint download` as `edit` → digest verified. As `view` → 403 but metadata visible. Corrupt the registry blob → client reports `digest mismatch` and no final file.
9. **Import (Story 7)**: push `crictl checkpoint` output to a team store, create import object → `Completed` with summary. Reference another namespace's default-store path → rejected. Delete → source artifact still in registry.
10. **Deletion (SC-009)**: delete a captured checkpoint → archive gone from registry. Stop the registry first → deletion retried and failure shown on the object.
11. **Gate off (SC-011)**: turn the gate off, restart components. The kubelet `/checkpoint` endpoint works as before. Existing objects inert. Pods with `restoreFrom` retained and visible via the gauge metric.
12. **Job preemption (Story 8)**: Job with `batch.kubernetes.io/checkpoint-on-preemption: "true"`, simulate termination notice, replacement restores on another node. Without the annotation, no checkpoint. `Never` Pod: evicted without checkpoint.
13. **Node access (FR-025/026)**: with a node credential, listing checkpoints for other nodes and reading unrelated store Secrets is denied.

## Success signals

All fast checks pass, scenarios 1–8 behave as stated, `make verify` is clean, and metrics in contracts/configuration.md are exposed.

## Implementation notes

- The gate is registered at version 1.38 (see contracts/configuration.md), so tests need no emulation-version override.
- Any apiserver started with `ContainerCheckpointAPI` (including `AllAlpha=true`) must also pass `--enable-admission-plugins=CheckpointPolicy`, or it refuses to start. `hack/update-openapi-spec.sh` and `test/integration/etcd` do this.
- The scenarios above were not walked on a CRIU-capable node. Integration tests cover them with a fake kubelet and the in-process fake registry (`test/integration/checkpoint`). `test/e2e_node/checkpoint_restore_test.go` covers capture and restore and skips without CRIU or a Ready default store.
- The kubelet and the apiserver only know the built-in endpoint denies. The allow/deny CIDR lists exist for kube-controller-manager only, so an in-cluster registry on a private range is reachable from the controller but not yet from the apiserver `archive` download or from kubelet pushes.
- Stable metrics list: the new metrics are ALPHA, so `hack/update-generated-stable-metrics.sh` produces no diff.

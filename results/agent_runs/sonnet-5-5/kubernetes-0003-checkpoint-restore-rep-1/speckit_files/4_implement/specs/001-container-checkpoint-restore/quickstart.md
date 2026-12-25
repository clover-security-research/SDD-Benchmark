# Quickstart: validating the feature

Prereqs: a cluster (local-up-cluster or kind-style) with containerd 2.0+/CRI-O and CRIU, an OCI registry reachable from nodes and control plane, `ContainerCheckpoint=true,ContainerCheckpointAPI=true` on apiserver, controller manager and kubelets, and `--runtime-config=checkpoint.k8s.io/v1alpha1=true`.

## Unit and integration

```bash
make test WHAT=./pkg/checkpoint/... GOFLAGS=-v
make test WHAT=./pkg/registry/checkpoint/... 
make test WHAT=./pkg/controller/checkpoint/...
make test WHAT=./pkg/kubelet/checkpoint/... && make test WHAT=./pkg/kubelet/kuberuntime
make test-integration WHAT=./test/integration/checkpoint
make update && make verify
```

## Scenarios (map to spec stories)

1. **US1 capture/download**: create a `ClusterCheckpointStore` (default) and a Pod; as an `edit` user run `kubectl checkpoint POD -c server --wait`, then `kubectl checkpoint download NAME -o out.tar`. Expect `Completed`, digest/size set, download verified, source container still running, no node-local file.
2. **US2 restore**: Pod with `restoreFrom` → resumes, `Restored` event. Craft an archive recording `privileged` → expect `RestoreFailed` naming the setting. Gate-off kubelet → visible failure, no cold start.
3. **US3 Never**: annotate Pod, try all purposes as edit/responder, controller path, and the kubelet `/checkpoint` endpoint → all refused, registry empty.
4. **US4 stores**: stores for good, bad password, SSO page, unreachable host, `127.0.0.1` and `169.254.169.254` endpoints → correct `Ready` reasons in 60 s; blocked ones return no content.
5. **US5 forensic**: responder `--forensic --retain 400d`; as namespace admin try lowering `retainUntil`, removing finalizer, deleting object and namespace → all refused or deferred; extending works; after expiry deletes normally.
6. **US6 grants**: Deployment in `match-prod` restores from `match-staging` only after a `CheckpointRestoreGrant`; revoke → new Pods fail.
7. **US7 import**: apply a `ContainerCheckpoint` manifest with `spec.source.import: {storeRef: {kind: ClusterCheckpointStore, name: default}, reference: <registry ref>}` (no kubectl flag);  delete object; archive remains.
8. **US8 preemption** (last slice): opted-in Job, simulate termination signal, replacement Pod restores.
9. **Gate off**: apiserver lacks group in discovery, field dropped, nothing runs (SC-011).

Details: [contracts/](./contracts/), [data-model.md](./data-model.md).

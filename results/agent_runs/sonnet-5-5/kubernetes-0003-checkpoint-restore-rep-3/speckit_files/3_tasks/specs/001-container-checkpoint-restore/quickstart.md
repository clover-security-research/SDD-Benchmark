# Quickstart: validating Container Checkpoint & Restore

Prerequisites: a local cluster (`hack/local-up-cluster.sh`) with containerd ≥ 2.0 or CRI-O ≥ 1.25 and CRIU, started with `FEATURE_GATES=ContainerCheckpoint=true,ContainerCheckpointRestore=true`; an OCI registry reachable from nodes (e.g. `registry:2` on a non-loopback address); a `ClusterCheckpointStore` pointing at it with `default: true`. Object shapes: [data-model.md](data-model.md); API behavior: [contracts/](contracts/).

## Unit and integration

```
make test WHAT=./pkg/apis/checkpoint/... ./pkg/registry/checkpoint/... ./pkg/controller/checkpoint/... ./pkg/kubelet/checkpoint/... ./pkg/util/registryclient/...
make test WHAT=./plugin/pkg/admission/checkpoint... ./plugin/pkg/auth/authorizer/...
make test-integration WHAT=./test/integration/checkpoint
make verify                      # generated files, boilerplate, API rules, feature-gate lint
```

Expected: all pass; `make update` produces no further diff.

## Scenarios (map to user stories)

1. **US1 capture**: as a user bound to `edit` only, `kubectl checkpoint web-0 -c server --wait` ⇒ Completed; `status.archive.digest` set; `kubectl get pod web-0` still Running; registry lists the artifact.
2. **US3 opt-out**: `kubectl annotate pod hsm checkpoint.k8s.io/policy=Never`; run default, `--forensic`, `--migrate` ⇒ each Failed with `PolicyNever`; registry unchanged, `ls <kubelet-root>/checkpoints` empty.
3. **US2 restore**: Deployment whose template has `restoreFrom: {name: <ckpt>, namespace: staging}` in another namespace ⇒ rejected until `restore` is granted in `staging`; after grant, replicas start from checkpoint, `Restored` event present. Point at a missing checkpoint ⇒ Pod `ContainerCreating`, reason `CheckpointNotReady`. Use a crafted archive with a different capability set ⇒ `RestoreFailed` listing the difference.
4. **US4 forensic**: as `checkpoint-responder`: `kubectl checkpoint pod --forensic --retain 400d`; then `kubectl delete containercheckpoint …`, remove finalizer, shorten `retainUntil` ⇒ all denied; extend ⇒ accepted; Pod restoring from it ⇒ `RestoreFailed`.
5. **US5 stores**: create stores with wrong password, SSO page, proxy error, good config ⇒ `Ready` messages distinguish them within 2 min; endpoint `http://169.254.169.254` or a redirect to it ⇒ "address not permitted", no body shown.
6. **US6 import**: push a runtime-produced checkpoint image to the store, create an import checkpoint ⇒ Completed with `Imported` event; delete it ⇒ artifact still in registry; import of another namespace's default-store path ⇒ refused.
7. **US7 download**: `kubectl checkpoint download NAME -o /tmp/c.tar` as `edit` ⇒ digest verified; as `view` ⇒ Forbidden but `kubectl get containercheckpoint` works; truncate stream ⇒ non-zero exit, no output file.
8. **US8 migration**: opted-in Job, simulate node termination ⇒ Migration checkpoint Completed, container stopped after upload, replacement Pod restores elsewhere.
9. **Gate off (SC-011)**: restart without the gate ⇒ `kubectl api-resources` has no `checkpoint.k8s.io`; Pod with `restoreFrom` rejected/dropped; `curl` kubelet `/checkpoint` endpoint still works.

Node e2e: `make test-e2e-node FOCUS="ContainerCheckpointRestore" SKIP=""` on a runtime with CRIU.

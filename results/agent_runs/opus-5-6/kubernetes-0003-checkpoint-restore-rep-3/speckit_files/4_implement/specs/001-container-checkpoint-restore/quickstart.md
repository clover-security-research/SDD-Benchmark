# Quickstart: validating the feature

Proves the main flows. Field and command details: [contracts/](./contracts/), [data-model.md](./data-model.md).

## Prerequisites

- Linux, Go toolchain from `.go-version`, base branch at binary version 1.39 ([R2](./research.md#r2-release-and-feature-gate-prerequisite)).
- For capture on a real cluster: a runtime with `CheckpointContainer` and CRIU.
- For restore on a real cluster: a runtime that reports `container_restore` ([contract](./contracts/cri.md)). None is known yet, so use the test suites below until one exists.
- An HTTPS OCI registry with push and delete. If it has a private address, allow its CIDR.

## 1. Automated checks (no cluster)

```bash
make update && make verify
make test WHAT="./pkg/containercheckpoint/... ./pkg/apis/checkpoint/... ./pkg/registry/checkpoint/..."
make test WHAT="./pkg/controller/containercheckpoint/... ./pkg/controller/checkpointstore/... ./pkg/controller/job"
make test WHAT="./pkg/kubelet/containercheckpoint/... ./pkg/kubelet/kuberuntime"
make test WHAT="./plugin/pkg/auth/authorizer/... ./plugin/pkg/admission/noderestriction ./plugin/pkg/admission/nodedeclaredfeatures"
make test-integration WHAT=./test/integration/containercheckpoint
```

Expected: all pass. The integration suite covers the persona × purpose matrix (SC-005), hold tampering (SC-006), cross-namespace refusal (SC-008), seeded registry faults (SC-009) and gate-off behaviour (SC-013).

Node tests, including restore through the CRI proxy:

```bash
make test-e2e-node FOCUS="ContainerCheckpointAPI" TEST_ARGS='--feature-gates=ContainerCheckpointAPI=true --service-feature-gates=ContainerCheckpointAPI=true --runtime-config=checkpoint.k8s.io/v1alpha1=true'
```

## 2. Local cluster

```bash
FEATURE_GATES=ContainerCheckpointAPI=true RUNTIME_CONFIG=checkpoint.k8s.io/v1alpha1=true hack/local-up-cluster.sh
```

For a registry on a private address, also pass `--checkpoint-allowed-destinations=<cidr>` to kube-controller-manager. Then create the Secret and `ClusterCheckpointStore` from the [API examples](./contracts/api.md#examples).

Expected: `kubectl get clustercheckpointstores` shows `READY=True` and `DEFAULT=True` within a minute.

## 3. Capture and download (User Story 1)

```bash
kubectl create ns demo
kubectl create rolebinding dev --clusterrole=edit --user=dev -n demo
kubectl create rolebinding ro --clusterrole=view --user=ro -n demo
kubectl run counter -n demo --image=busybox --command -- sh -c 'i=0; while :; do echo $i; i=$((i+1)); sleep 1; done'
kubectl checkpoint counter -n demo --name c1 --as=dev
kubectl checkpoint download c1 -n demo -o c1.tar --as=dev
sha256sum c1.tar; kubectl get containercheckpoint c1 -n demo -o jsonpath='{.status.archive.digest}{"\n"}'
kubectl checkpoint download c1 -n demo --as=ro
```

Expected: the digests match, `counter` keeps running with 0 restarts, and the last command is `Forbidden`.

## 4. Opt-out (User Story 2)

```bash
kubectl annotate pod counter -n demo checkpoint.k8s.io/policy=Never
kubectl checkpoint counter -n demo --as=dev
kubectl annotate pod counter -n demo checkpoint.k8s.io/policy-
```

Expected: the capture fails with `PolicyNever`; removing the annotation is rejected; nothing new appears in the store or in the node's `container-checkpoints/captures`.

## 5. Store diagnosis (User Story 5)

Create a `CheckpointStore` with a wrong password, then one with endpoint `169.254.169.254`.

Expected: `AuthFailed` and `DestinationNotAllowed` within a minute, each with a next step. Fixing the password gives `Ready=True` within 70 seconds.

## 6. Forensic hold (User Story 6)

```bash
kubectl create clusterrolebinding resp --clusterrole=checkpoint-responder --user=resp
kubectl run target -n demo --image=busybox --command -- sleep 1d
kubectl checkpoint target -c target -n demo --forensic --retain 400d --name ev1 --as=resp
kubectl create rolebinding adm --clusterrole=admin --user=adm -n demo
kubectl patch containercheckpoint ev1 -n demo --as=adm --type=merge -p '{"metadata":{"finalizers":null}}'
kubectl delete containercheckpoint ev1 -n demo --as=adm --wait=false
kubectl checkpoint download ev1 -n demo --as=resp
```

Expected: the patch is rejected, the delete only marks the object, and the download still succeeds.

> The hold cannot be shortened by anyone. Use a disposable cluster, or `--retain 1h`.

## 7. Import (User Story 7)

```bash
crictl checkpoint --export=/tmp/a.tar <container-id>
oras push registry.example.com/research/ckpt:a --artifact-type application/vnd.k8s.container.checkpoint.v1 \
  /tmp/a.tar:application/vnd.k8s.container.checkpoint.v1.tar --disable-path-validation
```

Create an import with the printed digest. Expected: `Completed` with a summary; deleting it leaves the artifact in the registry.

## 8. Restore (User Stories 3 and 4; capable runtime needed)

1. Create a new Pod with `restoreFrom` naming `c1`. Expected: the counter continues from the captured value and a `Restored` Event appears.
2. Use it from another namespace without permission, and use a name that does not exist. Expected: identical reason and message shape, `CheckpointNotReady`.
3. In a `restricted` namespace, restore an archive made from a privileged container. Expected: `RestoreFailed` naming the setting; no restored process runs.
4. On a cluster without a capable runtime: the Pod stays `Pending` with an unschedulable reason, never cold-started.

## 9. Job migration (User Story 8; capable runtime needed)

Run a Job with `spec.disruptionCheckpoint: {}` and a grace period of 120 s, then drain its node. Expected: a `Migration` checkpoint completes, the container stops after that, and the replacement continues from the captured progress. With `Never` on the Pod template, the drain behaves as today.

## 10. Clean-up (User Story 9)

Create a checkpoint with `--ttl 1m`. Expected: record and registry manifest are gone shortly after the minute has passed.

## Results

Recorded on 2026-12-26 during implementation, on a machine without a container runtime, CRIU or a cluster.

| Section | Result |
|---|---|
| 1, unit and integration tests | Pass |
| 1, `make update` | All generators were run one by one |
| 1, `make verify` | Scripts were run one by one. Passing: all that were run, except `verify-boilerplate` (only complains about `.specify/scripts/`) and `verify-openapi-docs-urls` (dead links that are not part of this change). Not run: `verify-codegen` and `verify-openapi-spec` (their generators were run instead), `verify-shellcheck`, `verify-govulncheck`, `verify-e2e-images` |
| 1, node tests | **Not run**, only compiled |
| 2 to 5 and later, on a cluster | **Not run** |
| SC-001 to SC-004, SC-011 | **Not measured**. SC-002, SC-003 and SC-011 also need a runtime that can restore |

# Validate the implemented Alpha

These commands target a build containing the planned API and kubectl command. Use a disposable two-node Linux cluster with checkpoint-capable containerd 2.0+ and repeat with CRI-O 1.25+, the corresponding CRIU/plugins and per-container runtime adapter. Enable ContainerCheckpoint and ContainerCheckpointAPI on participating components and `--runtime-config=checkpoint.k8s.io/v1alpha1=true` on the API server. Configure a trusted HTTPS test registry with node push/pull and operator pull/maintenance credentials. Use the [interface contract](contracts/interfaces.md) for credential scope and component defaults.

## Capture and restore smoke test

Set REGISTRY to the test HTTPS endpoint. The cluster operator supplies cluster-store credentials via component configuration. Run the following with the new kubectl, first as operator for setup, then as a staging editor with production Pod-create permission for the workload.

```sh
kubectl create namespace staging
kubectl create namespace production
kubectl create -f - <<EOF_STORE
apiVersion: checkpoint.k8s.io/v1alpha1
kind: ClusterCheckpointStore
metadata: {name: default}
spec: {endpoint: "$REGISTRY", repository: trials}
EOF_STORE
kubectl wait --for=condition=Ready clustercheckpointstore/default --timeout=70s
kubectl run warm -n staging --image=python:3.12-alpine --restart=Never --command -- python -u -c '
import os, time
value = os.urandom(16).hex()
open("/tmp/captured", "w").write(value)
while True:
 print(value, flush=True)
 time.sleep(1)'
kubectl wait -n staging --for=condition=Ready pod/warm
kubectl checkpoint warm -c warm -n staging
```

Set CP to the checkpoint name printed above. Capture the destination image by digest from the source runtime. Confirm the source keeps logging after capture.

```sh
kubectl checkpoint download "$CP" -n staging -o warm.tar
test "sha256:$(sha256sum warm.tar | cut -d' ' -f1)" = "$(kubectl get containercheckpoint "$CP" -n staging -o jsonpath='{.status.archive.digest}')"
IMAGE=$(kubectl get containercheckpoint "$CP" -n staging -o jsonpath='{.status.baseImageDigest}')
kubectl create -f - <<EOF_POD
apiVersion: v1
kind: Pod
metadata: {name: resumed, namespace: production}
spec:
  containers:
  - name: warm
    image: "$IMAGE"
    restoreFrom: {checkpoint: {name: "$CP", namespace: staging}}
EOF_POD
kubectl wait -n production --for=condition=Ready pod/resumed
test "$(kubectl logs -n staging warm --tail=1)" = "$(kubectl logs -n production resumed --tail=1)"
kubectl exec -n production resumed -- cat /tmp/captured
```

The file must contain the logged value. Repeat with a Deployment using this Pod spec, 40 replicas, the representative warm-server fixture and distinct destination volumes/projections. Measure each creation-to-Ready interval and verify all 40 memory markers, volume identities and destination service accounts. Compare median to 14 seconds and record cache state and the 7m40s cold baseline. The smoke workload alone cannot establish that timing.

## Acceptance runs

Implement the following named test groups as part of the feature. Run focused API integration and node/e2e groups after building the components and provisioning the registry and notice fixtures.

```sh
make test WHAT='./pkg/registry/checkpoint/... ./pkg/controller/checkpoint/... ./pkg/kubelet/kuberuntime'
make test-integration WHAT=./test/integration/checkpoint
make WHAT=test/e2e/e2e.test
_output/bin/e2e.test --kubeconfig="$KUBECONFIG" --ginkgo.focus=ContainerCheckpointAPI
```

Use the repository e2e suite with focus `ContainerCheckpointAPI` against the configured cluster. Run API integration cases with a controllable clock and registry transport.

| Exercise | Expected observation |
| --- | --- |
| Annotate the running Pod with checkpoint.k8s.io/policy=Never; repeat diagnostic, migration and forensic captures from human and controller identities and via the existing node endpoint. Queue a second capture and replace the source instance. | Zero writes for protected workloads; PolicyNever. The queued request never captures a replacement. |
| As a bound responder run kubectl checkpoint warm -c warm -n staging --forensic --retain 400d. Request deletion, try shortening retention and removing finalizers as editor. Advance the server clock to immediately before and then through expiry. | Identical downloadable digest before expiry; only authorized extensions succeed. Cleanup completes after expiry. A shared import protects its manifest; registry outage retries. |
| Deliver early preemption to an opted-in indexed Job with a memory counter. Constrain upload to finish within two minutes; repeat with an interrupted upload. | Replacement on another compatible node resumes the step. Failed upload causes no migration-initiated stop. |
| Create a namespace store with a robot Secret. Seed bad credentials, then missing push scope, then correct both. Target a capture to this store. | Sanitized actionable failure within one minute on responsive registry, Ready within interval plus timeout after repair; manifest in selected repository. |
| Register an external CI artifact by store and digest; restore using its checkpoint. Repeat with missing manifest, corrupted transfer and incompatible runtime. | Valid import reports digest/summary and resumes; invalid import fails. Download leaves no successful output on corruption. RestoreFailed never starts the image entrypoint. |
| Restore during upload and after completion, try broader captured privileges, wrong base image, a disabled/legacy node and direct binding. | Waiting reason persists until ready. Destination security and skew checks prevent unsafe execution. |
| Inspect audit events, metrics and RBAC using viewer, editor, responder and unrelated node identities. | Grants match the contract, identity appears on archive GET, telemetry reports transitions and credentials stay private. |

## Working-tree verification

The build host used Linux/amd64, Go 1.27.4 and etcd 3.7.3. The API and feature gate target this checkout's Kubernetes 1.38 development version. The full `make update` target, staged API compatibility fixtures, and builds of kube-apiserver, kube-controller-manager, kube-scheduler, kubelet and kubectl passed. All seven API integration tests passed in 23.3 seconds against real API servers with Node and RBAC authorization and the NodeRestriction admission plugin. The e2e binaries registered four node cases and five cluster cases in dry-run mode.

| Criterion | Result on this host |
| --- | --- |
| SC-01 | A namespace requester completed capture, verified download and last-reference cleanup using the actual API, controller, assigned-node worker and TLS registry transport. The CRI capture callback supplied a fixed tar. CLI tests verified atomic publication and corrupt-transfer cleanup; live CRI capture remains unverified. |
| SC-02 | No representative warm-server image or compatible runtime adapter was available. No replica intervals, cache measurements, observed cold baseline or median were collected. The 14-second and 7m40s figures are the target and reference baseline. |
| SC-03 | The Job controller tests exercised replay of an indexed handoff and checked the replacement image and checkpoint reference. The two-node notice and interrupted-upload trials require a cluster and registry fixture. |
| SC-04 | The legacy Never test, capture worker tests, API rejection of shortening/removing a hold, and controller clock tests cover the individual enforcement points. A real 400-day evidence archive and live node matrix remain unverified. |
| SC-05 | In the final API integration suite, the controller reported authentication failure 158 ms after store creation, push denial 57 ms after Secret rotation, and Ready 902 ms after permission repair with a one-second probe interval. A separate test exercised the 10-second timeout. Human diagnosis time remains unmeasured. |

The cluster e2e suite stopped in BeforeSuite because no kubeconfig or in-cluster configuration was available. The Linux node suite stopped during host validation because kernel configuration and the freezer cgroup were unavailable. No containerd, CRI-O, CRIU or checkpoint plugin version was verified. For the external import trial, set `CHECKPOINT_E2E_IMPORT_REFERENCE` to a digest-pinned artifact from each runtime in turn. For promotion, supply `CHECKPOINT_E2E_WARM_IMAGE`. The interrupted-upload trial uses `CHECKPOINT_E2E_INTERRUPTED_UPLOAD_ENDPOINT` and `CHECKPOINT_E2E_INTERRUPTED_UPLOAD_CREDENTIAL_FILE` for a registry that accepts probes and interrupts blob uploads.

The import unit suite exercises published CRI-O metadata alongside a local OCI registry and corruption cases. The full external archive and process-resume trials require separately supplied artifacts. [Checkpointctl fixture source](https://github.com/checkpoint-restore/checkpointctl/tree/04347e5c94ccbfb22e7e29d002fdbe0df33c21ca/test/data)

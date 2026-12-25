# Validation guide

Run after implementation on an isolated Linux test cluster. Use a matching kubectl, two compatible nodes, a disposable registry with deletion enabled, a configured default store, a test responder and namespace editor/viewer contexts. Enable ContainerCheckpoint and ContainerCheckpointAPI on the API server, controller manager and kubelets and enable checkpoint.k8s.io/v1alpha1 in API server runtime configuration. Use synthetic data only. See [interfaces](contracts/interfaces.md) and [state rules](data-model.md).

## Repository checks

From the repository root run the planned package and integration suites.

```sh
make test WHAT='./pkg/apis/checkpoint/... ./pkg/registry/checkpoint/... ./pkg/controller/checkpoint/... ./pkg/controller/job ./pkg/kubelet/kuberuntime ./staging/src/k8s.io/kubectl/pkg/cmd/checkpoint'
make test-integration WHAT=./test/integration/checkpoint
```

Require fake-clock coverage for 400 days, extensions, pending deletion, seven-day TTL and last-reference races. Exercise both orders of concurrent default creation, node reassignment, all role verbs, disabled gates, local opt-out, unchanged legacy endpoint, upload interruption and oversize rejection. Verify no cold starts and no temporary files after failure.

## Capture, download and exclusion (SC-01, SC-04)

Use a prepared namespace lab with contexts editor, viewer and responder. Run in a fresh scratch directory.

```sh
kubectl --context editor -n lab apply -f - <<'YAML'
apiVersion: v1
kind: Pod
metadata:
  name: sample
spec:
  containers:
  - name: warm
    image: busybox:1.36
    command: [sh, -c, 'echo warm; sleep 3600']
  - name: side
    image: busybox:1.36
    command: [sh, -c, 'echo side; sleep 3600']
YAML
kubectl --context editor -n lab wait --for=condition=Ready pod/sample
name=$(kubectl --context editor -n lab checkpoint sample -c warm)
kubectl --context viewer -n lab wait --for=jsonpath='{.status.phase}'=Completed "containercheckpoint/$name" --timeout=5m
kubectl --context viewer -n lab checkpoint download "$name" -o sample.tar
digest=$(kubectl --context viewer -n lab get containercheckpoint "$name" -o jsonpath='{.status.archive.digest}')
printf '%s  sample.tar\n' "${digest#sha256:}" | sha256sum -c -
kubectl --context viewer -n lab auth can-i update containercheckpoints
held=$(kubectl --context responder -n lab checkpoint sample -c warm --forensic --retain 400d)
kubectl --context responder -n lab wait --for=jsonpath='{.status.phase}'=Completed "containercheckpoint/$held" --timeout=5m
kubectl --context responder -n lab checkpoint download "$held" -o evidence.tar
kubectl --context editor -n lab annotate pod sample checkpoint.k8s.io/policy=Never
kubectl --context editor -n lab checkpoint sample -c warm --migrate
```

Expect a matching hash, only warm logs, both containers still running, viewer update denied and Migration failed with PolicyNever. Repeat exclusion for every purpose and queued work. Registry writes and CRI calls must remain at zero for excluded attempts. Use a disposable clock-controlled fixture for holds, since real evidence cannot be removed early.

## Partner drills

Run the planned Ginkgo scenarios against the configured cluster with the partner workload, two external fixtures and test notice provider installed.

```sh
go test ./test/e2e -run TestE2E -args -ginkgo.focus='\[Feature:ContainerCheckpointAPI\]' -kubeconfig="$KUBECONFIG"
```

- **SC-02** Capture the staging marker and file offset, then scale the restoring production Deployment to 40. Compare each marker, independent offsets, destination environment, volume and token. Measure creation to Ready for all replicas. Require 40 successes and median below 30s against the 460s cold baseline.
- **SC-03** Issue a 120s notice to the opted-in trainer. Compare saved and resumed steps across nodes and upload/stop timestamps. Repeat with rejected upload and without opt-in. Expect no checkpoint-driven stop on failure.
- **SC-05** Register a team store with rejected credentials. Observe redacted AuthFailed within one minute. Rotate the Secret, wait one probe cycle and verify Ready and a team upload.
- **SC-06** Register containerd 2.0+ and CRI-O 1.25+ samples without source Pods. Resume both. Repeat with malformed manifests, missing layers, corrupted cache and unsupported plugins. Verify specific errors and zero entrypoint invocations.
- **SC-07** Share an artifact between an import and held record. Delete one, verify identical held bytes, advance the clock through expiry and inject a transient registry delete failure. Confirm retry, eventual manifest absence and no unreferenced managed archives. Check metrics, events and audit records throughout.

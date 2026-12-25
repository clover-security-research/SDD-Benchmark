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

## Implementation rehearsal

Upgrade restore-capable nodes first. Verify CRI InspectCheckpoint and RestoreContainer support and leave-running capture on each eligible runtime. Use the 1.39 feature version, enable ContainerCheckpointAPI with ContainerCheckpoint and serve checkpoint.k8s.io/v1alpha1 before accepting requests. Provision operator registry credentials separately on participating nodes and control-plane hosts. Check that the API server can read the pull Secret and that team Secrets match their HTTPS registry. A checkpoint can contain memory, credentials and open files. Review archive read grants, cross-namespace restore references, destination privileges and registry access before enabling the feature.

For rollback, stop new submissions and migration notices, drain restoring workloads and in-flight captures, and wait for cleanup to reconcile. Preserve evidence and its store credentials through every hold. Disable the API and controllers only once dependent workloads and finalizers have drained. Downgrade nodes last.

Partner runs require a configured test cluster, a privileged node-test host with kernel checkpoint support, a compatible runtime plugin, a notice provider, and partner images with the checkpoint probe. Set CHECKPOINT_PARTNER_IMAGE, CHECKPOINT_TRAINER_IMAGE, CHECKPOINT_STAGING_NAME, CHECKPOINT_STAGING_NAMESPACE, CHECKPOINT_STAGING_NONCE and both CHECKPOINT_CONTAINERD_REFERENCE/NONCE and CHECKPOINT_CRIO_REFERENCE/NONCE pairs.

| Criterion | Local evidence and outstanding measurement |
| --- | --- |
| SC-01 | CLI download and digest checks, RBAC and synthetic archive integration tested separately. Independent live capture by both roles remains unverified. |
| SC-02 | Deployment drill compiled. No partner cluster to measure readiness or validate 40 resumed replicas. |
| SC-03 | Notice expiry and slot selection unit tests passed. No live trainer handoff measurement. |
| SC-04 | Policy checks and simulated 400-day evidence retention tested. Live runtime exclusion matrix remains unverified. |
| SC-05 | Authentication and redaction tested locally. No timed team registration drill. |
| SC-06 | Manifest validation and cache integrity tested locally. Node suite blocked by missing modprobe and freezer cgroup. Neither partner sample ran. |
| SC-07 | Shared ownership and final manifest removal tested against a TLS registry fixture with a simulated clock. No production registry inventory measured. |

The focused Go package suite and API-server integration suite passed, including disabled discovery, forced apply protection, Secret rotation, transient registry deletion, restart recovery and restore event checks. The cluster suite compiled but failed in BeforeSuite without kubeconfig or in-cluster configuration. The node suite failed host preparation before partner tests ran.

The make update run completed code generation, feature lists, compatibility data and generated documentation. The OpenAPI step stopped because this host lacks ss and netstat. The remaining update-openapi-spec, update-gofmt and update-golangci-lint-config scripts passed after supplying a temporary local TCP listener check and a disposable RSA service-account key. The default 1.38 server used by the OpenAPI generator does not advertise the 1.39 alpha group. The enabled integration suite explicitly uses 1.39.

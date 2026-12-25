# Validate the implemented alpha

Use the built binaries on a disposable Linux cluster. Enable ContainerCheckpoint and ContainerCheckpointAPI on the API server, controller manager and participating kubelets and serve checkpoint.k8s.io/v1alpha1. Provision an HTTPS OCI registry with push, pull and manifest deletion, a default ClusterCheckpointStore with operator pull Secret, and matching node registry credentials. Use a checkpoint-capable runtime and a multi-container Pod named marker with a running container named worker containing a known in-memory marker and open file. Run the following with a namespace edit identity after implementation.

```sh
kubectl api-resources --api-group=checkpoint.k8s.io
kubectl auth can-i get containercheckpoints/archive
kubectl checkpoint marker -c worker
# Set CK to the checkpoint name printed above.
kubectl wait --for=jsonpath='{.status.phase}'=Completed "containercheckpoint/$CK" --timeout=5m
kubectl checkpoint download "$CK" -o marker.tar
digest=$(kubectl get containercheckpoint "$CK" -o jsonpath='{.status.archive.digest}')
echo "${digest#sha256:}  marker.tar" | sha256sum -c -
tar -tf marker.tar
```

Verify the runtime inspection tool finds the fixture state and the source continues serving. Interrupt a download and verify the command fails without publishing a partial file.

| Scenario | Exercise and expected evidence |
| --- | --- |
| Protected capture and ordering | Annotate the Pod with checkpoint.k8s.io/policy=Never and attempt each purpose plus direct capture as an authorized node operator. Require PolicyNever, zero bytes locally and remotely, and a live source. Remove annotation, overlap two requests, restart the worker while the second is Pending and require SourceChanged for the stale ID. |
| Evidence retention | As responder run `kubectl checkpoint marker -c worker --forensic --retain 400d`. In controller integration tests request deletion and advance a fake clock to just before expiry. Download and compare original digest. Advance past expiry and reconcile. Assert wrapper removal, sibling digest readability and retry after a simulated registry outage. |
| Registry probe | Create a team store with invalid dockerconfigjson credentials. Watch `kubectl get checkpointstores -w` and inspect Ready and lastProbeTime. Expect redacted AuthFailed within one minute. Correct credentials, wait one probe interval and capture to that store. |
| CI import | Upload a runtime-produced fixture, create ContainerCheckpoint with spec.source.import.reference and spec.storeRef.name, wait for Completed and download. Compare digest with CI bytes. Repeat with a missing manifest and wrong digest, expecting Failed. Delete successful import and confirm only its managed wrapper disappears. |
| Warm service | Once the restore gate is resolved, roll out a Deployment of 40 compatible replicas using the approved checkpoint. Measure each creation-to-ready interval and require median ≤15 s on the partner fixture. Verify cached state, open file, destination volumes, environment and identity. Corrupt one cached copy or remove a required plugin and verify RestoreFailed with no entrypoint execution. |
| Training migration | Opt in a Job using the annotation in the data model. Supply a two-minute trusted notice, watch capture, upload and stop before replacement, then check resumed step on a different node. Repeat with failed upload; source continues and no partial checkpoint is selected. |
| Access and rollback | Exercise view/edit/admin/responder and two unrelated node identities against resources, status, archives and stores. Disable the new gate and verify legacy node checkpoint and old Pod update behavior. |

Run focused suites from the repository root after implementation.

```sh
make test WHAT='./pkg/kubelet/... ./pkg/controller/job ./pkg/registry/checkpoint/...'
make test-integration WHAT='./test/integration/checkpoint ./test/integration/auth'
```

The checkpoint integration package is planned. Runtime trials need separately qualified containerd and CRI-O builds and the partner workloads. Record runtime versions, archive sizes, cache hits and readiness timings with each result.

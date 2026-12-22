# Validation Quickstart

Run after implementation on an isolated test cluster. Build a matching kubectl and control-plane/node binaries with `make WHAT='cmd/kubectl cmd/kube-apiserver cmd/kube-controller-manager cmd/kubelet'`. Start a two-node Linux cluster with matching binaries, the ContainerCheckpoint and ContainerCheckpointAPI gates enabled, and a qualified CRI build on each node. Configure a TLS OCI registry with disposable write/delete access, component credentials, the default cluster store and a separate namespace store. Prepare two namespaces, a stateful test image pinned by digest, compatible external fixtures, and developer, responder and destination accounts with the [documented permissions](contracts/interfaces.md).

## Capture and download

```sh
kubectl -n staging checkpoint warm-source -c worker
kubectl -n staging get containercheckpoints -w
kubectl -n staging checkpoint download "$CHECKPOINT_NAME" -o checkpoint.tar
sha256sum checkpoint.tar
kubectl -n staging get containercheckpoint "$CHECKPOINT_NAME" -o jsonpath='{.status.archive.digest}'
```

Set CHECKPOINT_NAME from the create output. Check digest equality and verify the source stays running. Submit another capture during a throttled upload and verify Pending until the first finishes. Repeat download without archive permission and during a mid-stream outage. Both should fail and publish no output file.

## Promotion and import

Grant the production namespace UID access in the staging checkpoint. Apply the warmed workload fixture with restoreFrom.checkpoint set and place destination replicas across the compatible nodes. Use `kubectl -n production rollout status deployment/warm` and verify resumed progress, destination mounts and credentials, 40 replicas, and median readiness at most 30 seconds under matched conditions. Revoke the grant and scale again to exercise the cache. Unapproved, corrupt, incompatible and policy-denied artifacts must never start. Incomplete artifacts should show CheckpointNotReady. Integrity and compatibility failures should show RestoreFailed.

Register the valid external fixture using the import source and team store. Verify Completed with the recorded digest and summary without a source Pod, then restore it. Repeat with a corrupt and an unauthorized fixture. Verify failure and confirm deletion of the valid import preserves its externally owned manifest.

## Store and retention

Watch the team store with `kubectl -n staging get checkpointstore team -w`. Create it with invalid credentials, then update the registry Secret with a valid credential. Check actionable safe status and both transitions within 70 seconds. Run five admins through seeded failures and record whether at least four diagnose and fix them without an operator.

Run `kubectl -n staging checkpoint warm-source -c worker --forensic --retain=400d` as a responder. Attempt to shorten the hold and delete the checkpoint, then verify that download still matches the digest. Annotate the source Pod with `kubectl -n staging annotate pod warm-source checkpoint.k8s.io/policy=Never --overwrite` and repeat for all three purposes and the legacy endpoint. Verify no archive is created. Use a short ordinary TTL to exercise shared claims, then simulate registry delete failure and recovery.

## Job migration

Run an opted-in indexed Job with observable progress on one node and initiate bounded graceful node shutdown. Observe the checkpoint and replacement with `kubectl get pods,containercheckpoints -w`. Verify publication precedes source stop and replacement resumes on the other node from captured progress. Repeat with an upload outage and with insufficient notice. Ordinary Job handling should continue and neither incomplete archive should be used.

Run scoped suites with `make test WHAT='./pkg/kubelet ./pkg/controller/job'` and `make test-integration WHAT=./test/integration/checkpoint` once the feature integration suite is added. Check secret redaction in status, Events and audit output and verify metrics for each success and failure path.

The standalone checkpoint acceptance suite runs against the cluster selected by KUBECONFIG.

```sh
go test ./test/e2e/checkpoint -run TestCheckpointE2E -v
```

For each external fixture, set `KUBE_CHECKPOINT_CONTAINERD_DIGEST` and `KUBE_CHECKPOINT_CONTAINERD_IMAGE`, or `KUBE_CHECKPOINT_CRI_O_DIGEST` and `KUBE_CHECKPOINT_CRI_O_IMAGE`. Set `KUBE_CHECKPOINT_IMPORT_STORE_NAMESPACE` and `KUBE_CHECKPOINT_IMPORT_STORE_NAME` to the store that serves the fixtures. The digest identifies the immutable manifest in that repository and the image names the qualified destination base image. Record the runtime build, CRIU build, fixture digest, kernel and result after each interoperability run. This checkout has no executed interoperability results.

The five-participant trial uses the [store usability scorecard](../../test/e2e/checkpoint/store-usability.md).

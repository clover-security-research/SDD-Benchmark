# Validation Guide

Run these scenarios after implementation with a v1.39 development build, disposable Linux cluster, qualified checkpoint/restore runtime, and TLS OCI registry supporting push, pull, deletion and a qualified forensic retention repository. Enable ContainerCheckpoint and ContainerCheckpointAPI on the control plane and Linux kubelets. Enable node restore, configure a default cluster store with node credentials and separate archive-service pull credentials, and provision developer, source-owner, responder and operator kubeconfig contexts. Use a fixture workload with a memory-only progress marker, an entrypoint sentinel and compatible destination mounts. Provision an external OCI checkpoint fixture with the contract's media type.

Enable `checkpoint.k8s.io/v1alpha1` in the API server's runtime configuration with
`--runtime-config=checkpoint.k8s.io/v1alpha1=true`. Configure approved HTTPS
registry origins and destination CIDRs on the controller manager with
`--checkpoint-registry-origins` and `--checkpoint-registry-cidrs`. When a registry
uses token authentication, configure its approved endpoint with
`--checkpoint-registry-token-realms`. Replace the placeholder reference in
`test/e2e/testing-manifests/checkpoint/import.yaml` with the immutable digest of
the qualified fixture. Set `checkpoint.k8s.io/approved-cidrs` on operator-managed
ClusterCheckpointStore approvals to the comma-separated CIDRs allowed for API
server registry transfers. Use `checkpoint.k8s.io/token-realm` when the approved
registry uses a separate token endpoint. Mark an operator-qualified forensic
repository with `checkpoint.k8s.io/forensic-retention: "true"`. Provision the
default store's node and archive-pull credential bindings as separate
`kubernetes.io/dockerconfigjson` Secrets in `kube-system`.

Release qualification requires end-to-end capture and restore on both containerd
and CRI-O with implementations of the negotiated restore extension. Test the
runtime, CRIU, kernel, compatible mount layout, and base image together. The
kubelet advertises container checkpoint restore through NodeDeclaredFeatures
when its default runtime handler negotiates protocol version 1.

## Build and test

```sh
make test WHAT='./pkg/kubelet/kuberuntime ./pkg/controller/job ./plugin/pkg/auth/authorizer/node'
make test-integration WHAT='./test/integration/apiserver ./test/integration/auth ./test/integration/job'
```

Add the checkpoint packages and node E2E cases to their corresponding repository suites during implementation. Run node E2E against the qualified runtime and run feature integration tests with fake clocks and a controllable registry. See the [interface contract](contracts/checkpoint.md) for fields, scopes and permissions.

## Developer capture and verified download

With a Running Pod named `warm` in namespace `staging` and a container named `worker`:

```sh
kubectl --context developer -n staging checkpoint warm -c worker
# Set CHECKPOINT to the name printed by the command.
kubectl --context developer -n staging wait --for=jsonpath='{.status.phase}'=Completed \
  "containercheckpoint/$CHECKPOINT" --timeout=10m
kubectl --context developer -n staging checkpoint download "$CHECKPOINT" -o warm.tar
sha256sum warm.tar
kubectl --context developer -n staging get containercheckpoint "$CHECKPOINT" \
  -o jsonpath='{.status.archive.digest}'
kubectl --context developer -n staging get pod warm
```

Expect identical hashes and the original source to keep running. Delay the first upload, submit a second request, and observe Pending until the first attempt releases its claim. Set the Never annotation while the second waits and expect PolicyNever with no second archive. Repeat the download with metadata-only credentials and expect access denial. Inject mismatched tar bytes and confirm the CLI exits unsuccessfully and leaves no newly published file.

## Restore and import

Use the source-owner context to grant the production namespace and workload ServiceAccount access. Apply the prepared Deployment manifest containing the pinned base image and `restoreFrom.checkpoint` described in the contract.

```sh
kubectl -n production apply -f restore-deployment.yaml
kubectl -n production scale deployment/warm --replicas=40
kubectl -n production rollout status deployment/warm --timeout=10m
kubectl -n production get pods -l app=warm
kubectl -n staging apply -f import-checkpoint.yaml
kubectl -n staging wait --for=jsonpath='{.status.phase}'=Completed \
  containercheckpoint/imported --timeout=10m
```

The prepared manifests should name Deployment `warm` with label `app=warm` and checkpoint `imported`. Confirm all 40 replicas resume the marker, use destination volumes and identity, and never write the entrypoint sentinel. Measure median Pod readiness within 30 seconds for the warm-cache fixture. Repeat with the imported checkpoint and no source Pod. Exercise a pending checkpoint, revoked grant with warm cache, corrupted payload and disallowed effective settings. Expect waiting or the specified errors and no entrypoint execution.

## Retention, store readiness and migration

- Run `kubectl --context responder -n staging checkpoint warm -c worker --forensic --retain 9600h`. Verify early delete and shortening are rejected. Advance the controller test clock through 400 days, checking byte-identical retrieval before the deadline and release at expiry. Inject cleanup failure and confirm visible retries. Keep one reference or open transfer during cleanup and confirm the artifact survives.
- Point a test store at the TLS registry with an invalid credential, then a pull-only credential, then a valid push credential. Use `kubectl -n staging get checkpointstore team -w` to observe Ready transitions and confirm recovery within 70 seconds under defaults. Repeat with unreachable network and verify diagnostics distinguish these failures without exposing credentials. Use the same fixtures in the administrator usability exercise.
- Annotate the Job with `checkpoint.k8s.io/migrate: "true"`. Use one regular
  container, `restartPolicy: Never` and either an indexed Job or an ordinary Job
  with parallelism one. Trigger a graceful Linux shutdown notice on its source
  node with time to upload. Use `kubectl get containercheckpoints -n staging -w` and the Job fixture's progress output to confirm commit before source stop and resumption by the compatible replacement. Repeat with registry failure and insufficient notice. Expect ordinary termination, failed migration and no advertised restore source.

## Local validation record

| Criterion | Evidence | Acceptance status |
|---|---|---|
| SC-001 | API discovery and status, scoped diagnostic capture and contention, verified TLS-registry download, and atomic CLI publication tests | Developer capture and retrieval on a qualified node pending |
| SC-002 | Restore admission, UID binding, protected cache reauthorization and CRI preflight checks | Qualified runtime and 40-replica rollout pending |
| SC-003 | Bounded shutdown notice unit test and indexed Job replacement integration test | Pending |
| SC-004 | Fake-clock 400-day deletion boundary, policy recheck and CAS deletion fencing tests | Byte-identical retrieval throughout the hold pending |
| SC-005 | TLS fixtures distinguish authentication and permission failures and confirm push cancellation | Rotation timing on a running cluster and the administrator usability exercise pending |
| SC-006 | Bounded tar inspection and corrupt OCI payload rejection unit tests | External artifact import-to-restore matrix pending |

The local environment did not have a qualified containerd or CRI-O endpoint or a
provisioned checkpoint fixture registry. The warm-rollout, shutdown, forensic
registry, external import-to-restore and representative administrator exercises
remain unmeasured.

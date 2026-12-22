# Validation Quickstart

Run after implementation. Commands use the planned Alpha interfaces in [the contract](contracts/interfaces.md).

## Prerequisites

- Build the checkout with `make` and use its kubectl and control-plane/node binaries in an isolated reference cluster.
- Enable `ContainerCheckpoint=true,ContainerCheckpointAPI=true` on the relevant control-plane components and kubelets. Set apiserver `--runtime-config=checkpoint.k8s.io/v1alpha1=true`.
- Provision two compatible Linux nodes with checkpoint and per-container restore enabled in their runtimes, an operator-approved HTTPS OCI registry with digest deletion, and an operator-selected cluster default store. Use separate node and download credentials as described in the contract.
- Prepare source and destination namespaces, a stateful fixture Pod named `fixture` with running container `app`, and kubeconfig contexts `developer`, `responder`, `store-admin`, `release` and `viewer` with the intended role grants. Give the developer explicit archive access for the diagnostic journey. Use synthetic fixture data.
- Wait for the fixture Pod and default store to become Ready. Use a monotonic application counter or configured in-memory marker that distinguishes resume from startup.

## Capture and download

```sh
kubectl --context=developer -n source alpha checkpoint capture fixture --container=app --name=warm
kubectl --context=developer -n source wait containercheckpoint/warm --for=jsonpath='{.status.phase}'=Completed --timeout=120s
kubectl --context=developer -n source alpha checkpoint download warm --output=warm.tar
sha256sum warm.tar
kubectl --context=developer -n source get containercheckpoint warm -o jsonpath='{.status.archive.blobDigest}'
kubectl --context=viewer -n source get containercheckpoint warm
kubectl --context=viewer -n source alpha checkpoint download warm --output=denied.tar
```

The checksum matches the reported archive digest and the fixture continues serving. The viewer can read metadata and receives Forbidden on download. Repeat with a fixture created with the Never annotation for every purpose and the direct kubelet endpoint using its existing separately authorized test identity. Expect PolicyNever and zero bytes written. Corrupt the blob through a test registry fault and verify a nonzero download exit and no verified output.

## Restore, promotion and import

Prepare a destination Deployment manifest named `warm` with the fixture's pinned image, `restoreFrom.checkpointRef` pointing to `source/warm`, and zero initial replicas. Create it under the release context. With the source grant administrator, use the [restoregrants contract](contracts/interfaces.md) to grant that exact Deployment UID access. Then run:

```sh
kubectl --context=release -n destination scale deployment/warm --replicas=40
kubectl --context=release -n destination rollout status deployment/warm --timeout=180s
kubectl --context=release -n destination get pods -l app=warm -o json > warm-pods.json
```

Compute creation-to-Ready latency per Pod and check restored state in all 40 replicas. The median must be under 30 seconds in the reference cluster. Verify destination volume contents, mounted identity and runtime policy using fixture markers. Repeat against a Pending checkpoint, with no grant, after grant revocation with a warm cache, with corrupt data, and with a conflicting destination setting. Expect waiting for Pending and no container start for any denied, corrupted or incompatible case. Test an import by applying a checkpoint fixture with `spec.source.import.manifestDigest` and `spec.storeName`, waiting for Completed, and substituting that reference into the same restore workflow. Repeat for containerd and CRI-O producer fixtures and for missing and malformed artifacts.

## Forensic hold and store readiness

```sh
kubectl --context=responder -n source alpha checkpoint capture fixture --container=app --name=evidence --forensic --retention=400d
kubectl --context=responder -n source wait containercheckpoint/evidence --for=jsonpath='{.status.phase}'=Completed --timeout=120s
kubectl --context=responder -n source alpha checkpoint download evidence --output=evidence.tar
kubectl --context=developer -n source delete containercheckpoint evidence --wait=false
kubectl --context=store-admin -n source get checkpointstore default -o yaml
```

Expect the held archive to remain downloadable with its original digest. In fake-clock integration tests, attempt shortening the hold, delete the containing namespace and store, and advance time to just before and just after the 400-day deadline. Verify responder extension, shared-reference protection and cleanup retry during registry outage. For readiness, create a test namespace store named default with deliberately invalid credentials and verify AuthFailed with sanitized stage and destination. Apply the corrected Secret and confirm Ready within 70 seconds, then capture through that store. Measure the four-of-five administrator repair criterion in separate reference-cluster sessions.

## Job preemption

Use an opted-in progress-recording Job and a genuinely higher-priority Pod that forces scheduler preemption on the source node while leaving a compatible node available to the replacement. Set the Job source Pod's termination grace to 120 seconds and size the fixture to upload within the notice. Apply the Job, wait for recorded progress, then apply the preemptor. Observe the capture, durable publication, source stop and replacement on the spare node. Verify that it resumes the recorded progress. Repeat with injected upload failure and confirm that migration does not cause source termination. The scheduler's independent deletion can proceed at the original deadline. Exercise explicit CLI migration separately.

## Repository checks

```sh
make test WHAT="./pkg/registry/checkpoint/... ./pkg/controller/checkpoint/... ./pkg/controller/job/... ./pkg/kubelet/..."
make test-integration WHAT="./test/integration/checkpoint ./test/integration/job ./test/integration/auth"
```

Use the implemented checkpoint node and cluster e2e suites for real runtime tests. Integration coverage should also check queued captures, UID reuse, duplicate reconciliation, disabled gates, credential and destination controls, registry retries and racing claim acquisition versus cleanup.

## Validation record

The local integration fixture uses etcd 3.7.3, an apiserver emulating Kubernetes 1.39, and an authenticated TLS OCI registry fixture. It exercises assigned-node publication with synthetic archive bytes. The kubelet sends capture bytes through the assigned-node work endpoint. The apiserver resolves the selected store's push credential and uses a separate pull credential for default cluster-store downloads.

| Criterion | Local coverage | Reference result |
|---|---|---|
| SC-001 | API discovery, assigned-node capture and download, cross-namespace restore grants, credential rotation, forensic protection, and producer archive registration | Six journeys with assigned roles pending |
| SC-002 | The workload-scoped 40-replica fixture records median creation-to-Ready latency and compares restored process state | No measured result |
| SC-003 | Job opt-in API and durable handoff identity checks, plus an explicit migration e2e fixture | Multi-node preemption and publication-failure drills pending |
| SC-004 | A 400-day hold request protects the archive and store dependencies during termination. The direct kubelet test checks that Never rejects capture | Simulated expiry journey pending |
| SC-005 | The authenticated registry fixture reports AuthFailed and reports Ready after credential rotation | Default-cadence measurement and five administrator sessions pending |
| SC-006 | Archive RBAC, restore grant revocation, archive digest checking, and cached-file corruption tests | Real-runtime destination-policy cases pending |

The reference runs require a cluster with an authenticated registry, producer archives, and destination runtimes that implement the additive per-container CRI restore RPC. The producer import fixtures use `KUBE_CHECKPOINT_IMPORT_NAMESPACE`, `KUBE_CHECKPOINT_IMPORT_STORE`, `KUBE_CHECKPOINT_CONTAINERD_MANIFEST`, and `KUBE_CHECKPOINT_CRIO_MANIFEST`.

Local verification passed for the checkpoint and Job integration fixtures, the focused package suites, API compatibility fixtures, feature-gate metadata, formatting, and Go boilerplate on the changed files. The kube-apiserver, kube-controller-manager, kubelet, and kubectl packages built. The node e2e binary compiled, but the runner stopped in host validation before executing specs because this host lacks `modprobe` and the freezer cgroup. The repository-wide boilerplate check flagged pre-existing scripts under `.specify/scripts/bash`.

The quickstart package suite passed with the race detector disabled. The final run reported 9,727 tests and six skips.

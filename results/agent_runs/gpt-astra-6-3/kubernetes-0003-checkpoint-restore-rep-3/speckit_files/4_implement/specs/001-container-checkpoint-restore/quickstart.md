# Validation after implementation

Build from the repository root with Go 1.27 and the Kubernetes build prerequisites. For integration tests install the repository's etcd version. Use a disposable trusted Linux cluster with two compatible nodes, the extended runtime, a retention-capable TLS OCI registry, operator credentials and pull Secret, and one ready default ClusterCheckpointStore. Enable both gates per [contract](contracts/interfaces.md) and serve checkpoint.k8s.io/v1alpha1. Use matching kubectl. Provision a running staging Pod named counter with regular container server, a readable in-memory counter, persistent open file and a marker on each cold entry. Use compatible production volumes and a distinct service account.

```sh
make update
make test WHAT='./pkg/apis/checkpoint/... ./pkg/registry/checkpoint/... ./pkg/controller/checkpoint/... ./pkg/kubelet/kuberuntime ./pkg/controller/job ./plugin/pkg/auth/authorizer/node ./staging/src/k8s.io/kubectl/pkg/cmd/checkpoint'
make test-integration WHAT=./test/integration/checkpoint
make WHAT='cmd/kube-apiserver cmd/kube-controller-manager cmd/kubelet cmd/kubectl'
kubectl api-resources --api-group=checkpoint.k8s.io
kubectl -n staging checkpoint counter -c server
```

Expect three resources and a Completed record with node, size, location and digest. Confirm source progress. Set NAME to the printed name and run as a staging viewer.

```sh
kubectl -n staging checkpoint download "$NAME" -o file.tar
digest=$(kubectl -n staging get containercheckpoint "$NAME" -o jsonpath='{.status.archive.digest}')
test "$digest" = "sha256:$(sha256sum file.tar | cut -d' ' -f1)"
```

As a production Pod creator, use a prepared Deployment named warm with server first, matching base image and production configuration. Start scaled to zero.

```sh
kubectl -n production patch deployment warm --type=strategic -p "{\"spec\":{\"template\":{\"spec\":{\"containers\":[{\"name\":\"server\",\"restoreFrom\":{\"checkpoint\":{\"namespace\":\"staging\",\"name\":\"$NAME\"}}}]}}}}"
kubectl -n production scale deployment warm --replicas=40
kubectl -n production rollout status deployment/warm
kubectl -n production get pods -o json > warm-pods.json
```

Measure creation to first Ready transition per replica using a watch during scaling. Check all 40 counters start at the saved value and diverge independently, no new cold marker, correct open files, production env, volumes and token. Record median ≤15 s on partner hardware against 460 s cold.

As responder and then as staging editor on the disposable fixture:

```sh
kubectl -n staging checkpoint counter -c server --forensic --retain 400d
kubectl -n staging annotate pod counter checkpoint.k8s.io/policy=Never
kubectl -n staging checkpoint counter -c server --migrate
```

Expect PolicyNever, zero new bytes and continued progress. Keep evidence private. Run the planned cluster suite against the configured fixtures:

```sh
make WHAT='test/e2e/e2e.test'
_output/bin/e2e.test --kubeconfig="$KUBECONFIG" --ginkgo.focus=ContainerCheckpointAPI
```

| Coverage | Required assertions |
|---|---|
| SC-01 and SC-04 | Repeat with running init and ephemeral containers, queued Never for all callers, concurrent requests, replaced UID and stopped source. Fake clock to day 399, deny admin delete, finalizer and shortening patches, verify identical digest, extend and test exact expiry. |
| SC-02 and SC-06 | Exercise StatefulSet and direct Pod, missing then ready, disabled gates, incompatible runtime, security drift, corrupt cache and interrupted download. Verify events, no cold entry and no partial output. |
| SC-03 | Simulate 120 s notice on opted-in Job with failure policy. Check upload precedes stop, one replacement on another node and no repeated steps. Fail upload and confirm no stop or usable record. |
| SC-05 | Create team store with rejected credentials. Observe AuthFailed within 60 s and Ready on first successful recheck after correction. Exercise TLS, challenge, redirect, push denial and redaction using test servers. |
| SC-06 and operations | Import compatible containerd 2.0+ and CRI-O 1.25+ fixtures and reject unreadable manifests. Advance TTL, delete shared imports through outage and recovery, verify last-reference removal. Check size limit, scratch cleanup, RBAC matrix, node isolation, audit, metrics, events and legacy endpoint regression. |

## Local prerequisite check

Go 1.27.4 matches go.work. No etcd, protoc or kubectl on PATH and no local kubeconfig. Two compatible Linux nodes, extended runtime, trusted retention registry and disposable workload fixtures were unavailable. SC-01 through SC-06 and metric deltas remain unmeasured.

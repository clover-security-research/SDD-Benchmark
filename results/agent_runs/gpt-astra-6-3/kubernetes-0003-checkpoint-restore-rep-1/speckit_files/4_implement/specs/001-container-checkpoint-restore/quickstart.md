# Validation after implementation

Use a disposable trusted Linux cluster with two compatible nodes, matching restore-capable CRI builds, an HTTPS registry and operator-provisioned ClusterCheckpointStore/default. Enable ContainerCheckpointAPI on all three components, ContainerCheckpoint on nodes and checkpoint.k8s.io/v1alpha1 in API server runtime config. Configure approved registry/auth hosts, node push/pull identity, controller transfer TLS and operator probe, cleanup and download access per [interfaces](contracts/interfaces.md). Use the rebuilt kubectl.

From repository root run the planned suites.

```sh
make test WHAT='./pkg/controller/checkpoint ./pkg/checkpoint ./pkg/kubelet/kuberuntime ./pkg/controller/job ./staging/src/k8s.io/kubectl/pkg/cmd/checkpoint'
make test-integration WHAT=./test/integration/checkpoint
```

With etcd available require passing gate, authorization, concurrent claim, fake-clock hold, registry fault and runtime failure cases. Then create a disposable namespace as operator and bind edit to the trial developer.

```sh
kubectl create namespace capture
kubectl -n capture create rolebinding developer --clusterrole=edit --user=developer
kubectl create namespace resume
```

As developer in capture, run the following with an empty checkpoint collection.

```sh
kubectl -n capture run counter --image=busybox:1.36 --restart=Never --command -- sh -c 'exec 3>/tmp/count; i=0; while :; do i=$((i+1)); echo "$i" >&3; echo "$i"; sleep 1; done'
kubectl -n capture wait pod/counter --for=condition=Ready
sleep 10
kubectl -n capture checkpoint counter -c counter
cpname=$(kubectl -n capture get containercheckpoints -o jsonpath='{.items[0].metadata.name}')
kubectl -n capture wait "containercheckpoint/$cpname" --for=jsonpath='{.status.phase}'=Completed --timeout=120s
kubectl -n capture checkpoint download "$cpname" -o file.tar
test "sha256:$(sha256sum file.tar | cut -d' ' -f1)" = "$(kubectl -n capture get containercheckpoint "$cpname" -o jsonpath='{.status.digest}')"
kubectl -n capture logs counter --tail=3
kubectl -n capture annotate pod counter checkpoint.k8s.io/policy=Never
kubectl -n capture checkpoint counter -c counter --migrate
kubectl -n capture get containercheckpoints -o yaml
```

Expect increasing counts and PolicyNever on the second request with zero additional registry writes. Retain cpname and switch to a user with Pod create in resume only.

```sh
kubectl create -f - <<YAML
apiVersion: v1
kind: Pod
metadata: {name: resumed, namespace: resume}
spec:
  containers:
  - name: counter
    image: busybox:1.36
    restoreFrom:
      checkpoint: {namespace: capture, name: "$cpname"}
YAML
```

As operator run `kubectl -n resume exec resumed -- tail /tmp/count` twice. Verify continued sequence and file offset. Inspect events with `kubectl events -n resume`. Run the planned cluster suite against the configured cluster.

```sh
make WHAT=test/e2e/e2e.test
_output/bin/e2e.test --kubeconfig="$KUBECONFIG" --ginkgo.focus=ContainerCheckpointAPI
```

Require the suite to exercise these fixtures and record results separately from unit tests.

- Repeat capture for running init and ephemeral containers, queue duplicates, replace source and test Never for every purpose. Interrupt downloads and require no verified file.
- Restore 40 staging replicas into production on compatible alternate nodes. Compare readiness timestamps from Pod creation with the 460 s baseline, require median ≤15 s and verify destination environment, credentials and volumes.
- With simulated time request --forensic --retain 400d, delete asynchronously, extend to 401 days and compare hashes through day 400. Verify last-reference cleanup after expiry and retry registry failures.
- Reject team credentials, observe sanitized AuthFailed within 60 s, rotate Secret and require Ready within 70 s.
- Send a 120 s [Job notice](data-model.md). Verify durable upload precedes stop and resumed progress on another node. Fail upload and verify no checkpoint-driven stop.
- Import both runtime fixtures without a Pod and compare warmed model output. Try malformed, oversized, corrupt and incompatible inputs. Require visible failure and zero entrypoint invocations.

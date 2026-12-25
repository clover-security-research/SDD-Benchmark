# Quickstart: validating Just-in-Time Workload Access

How to prove the feature works once implemented. Details of objects and responses are in
[data-model.md](./data-model.md) and [contracts/](./contracts/); this guide only says what to run and what
to expect.

## Prerequisites

- This repository built at the feature branch; a container runtime for `hack/local-up-cluster.sh`; `etcd`
  on `PATH` for integration tests (`hack/install-etcd.sh`).
- Three users for the manual walk-through: `dana` (requester), `lee` (namespace admin), `root` (cluster
  admin). Client certificates or `--as` impersonation from the cluster-admin kubeconfig both work.

## 1. Automated checks

```bash
# Unit tests for the new packages
make test WHAT="./pkg/apis/access/... ./pkg/registry/access/... ./plugin/pkg/auth/authorizer/workloadaccess/... \
  ./pkg/kubeapiserver/workloadaccess/... ./pkg/controller/workloadaccess/..."
make test WHAT=./staging/src/k8s.io/kubectl/pkg/cmd/access/...

# Integration: lifecycle, refusals, concurrency across two API servers, credentials, recording bounds
make test-integration WHAT=./test/integration/workloadaccess GOFLAGS=-v

# Gate off: bootstrap roles, API discovery and etcd fixtures unchanged
make test WHAT=./plugin/pkg/auth/authorizer/rbac/bootstrappolicy/...
make test-integration WHAT=./test/integration/etcd

# Generated code and repository conventions
make update && make verify
```

Expected: all pass. The integration suite must include, by name, tests for SC-003 (no approval path
without a second human, including an unanswered `sev1`), SC-005 (limit 1, ≥100 simultaneous attempts through
two API servers, exactly one session), SC-006 (revocation refuses new sessions at once and closes open ones
within 30 s), SC-008 and SC-009.

## 2. Manual walk-through on a local cluster

Start a cluster with the feature enabled (see
[contracts/rbac-and-configuration.md](./contracts/rbac-and-configuration.md) for the four switches):

```bash
FEATURE_GATES=WorkloadAccessRequests=true \
RUNTIME_CONFIG=access.k8s.io/v1alpha1=true \
AUTHORIZATION_MODE=Node,RBAC,WorkloadAccess \
hack/local-up-cluster.sh
```

Set up a namespace:

```bash
export KUBECTL_WORKLOAD_ACCESS=true
kubectl create namespace payments
kubectl label namespace payments access.k8s.io/workload-access=enabled
kubectl -n payments create deployment api --image=registry.k8s.io/e2e-test-images/agnhost:2.68.0 -- /agnhost pause
kubectl -n payments create rolebinding dana-view --clusterrole=view --user=dana
kubectl -n payments create rolebinding dana-req --clusterrole=workload-access-requester --user=dana
kubectl -n payments create rolebinding lee-admin --clusterrole=admin --user=lee
POD=$(kubectl -n payments get pod -l app=api -o name | head -1)
```

| # | Step | Expected |
|---|---|---|
| 1 | `kubectl --as dana -n payments exec $POD -- true` | Forbidden (US1.1) |
| 2 | `kubectl --as dana -n payments alpha access request inc-1 --target deployment/api --type exec --duration 10m --reason test` | Created, `Pending` |
| 3 | `kubectl --as dana -n payments alpha access approve inc-1 -y` | Forbidden (no approver permission). To see the self-approval rule itself (US1.7), file a request as `lee` and approve it as `lee`: refused, a different person must approve |
| 4 | `kubectl --as lee -n payments alpha access approve inc-1 -y` | `Active`, approver `lee` recorded (US1.2) |
| 5 | `kubectl --as dana -n payments exec $POD -- echo hello` | `hello` (US1.3) |
| 6 | `kubectl --as dana -n payments port-forward $POD 8080` | Forbidden (US1.4) |
| 7 | `kubectl --as dana -n payments alpha access update inc-1 --add-type port-forward` | Accepted; output says port-forward awaits approval; step 5 still works, step 6 still refused (US4.1) |
| 8 | `kubectl --as lee -n payments alpha access describe inc-1` | Shows approved vs. proposed diff (US4.2) |
| 9 | `kubectl --as lee -n payments alpha access approve inc-1 -y`, then repeat step 6 | Port-forward now works (US4.3) |
| 10 | Keep `kubectl --as dana -n payments exec -it $POD -- sh` open; in another terminal `kubectl --as lee -n payments alpha access revoke inc-1` | Shell closes within 30 s with the revocation message; a new `exec` is refused (US2.1) |
| 11 | `kubectl --as dana -n payments alpha access get inc-1` | Sessions listed with times; no contents (US3.4) |
| 12 | `kubectl --as dana -n payments alpha access replay inc-1 --session 1` | Forbidden for `dana` (view + requester only) |
| 13 | `kubectl --as lee -n payments alpha access replay inc-1 --session 1` | Replays `hello` (US3.5) |
| 14 | `kubectl --as lee -n payments delete workloadaccessrequest inc-1` | Refused: recorded sessions retained until … (US3.6) |

Grant credential (US6): file and approve `inc-2`, then run the following with a kubeconfig that has **no
client certificate or other credential** for the user (a client certificate would authenticate first and
the token would be ignored):

```bash
TOKEN=$(kubectl --as dana -n payments alpha access credential inc-2)
kubectl --token "$TOKEN" -n payments exec $POD -- echo via-credential   # works, session marked GrantCredential
kubectl --token "$TOKEN" -n payments get pods                           # Forbidden
kubectl --token "$TOKEN" auth whoami                                    # Forbidden
kubectl --as lee -n payments alpha access revoke inc-2
kubectl --token "$TOKEN" -n payments exec $POD -- true                  # refused
```

Session limit (US5): file `inc-3` with `--session-limit 1`, approve, then run
`for i in $(seq 20); do kubectl --as dana -n payments exec $POD -- true & done; wait` — exactly one succeeds.

Node target (US7; needs `--workload-access-node-debug-image` on the controller manager): as `root` create a
`NodeAccessDelegation` listing `payments` and a node selector; as `dana` file a request with
`--target node/<node>`; `lee` approving with `--nodes` is refused; `root` approving with `--nodes` creates a
pod in `kube-workload-access`; `kubectl --as dana alpha access shell <request> --node <node>` opens a shell;
`kubectl --as lee -n kube-workload-access exec <pod> -- true` is Forbidden; after `revoke` the pod is gone.

Feature off (US8.1): restart without the gate and the authorization mode; `kubectl api-resources` has no
`access.k8s.io`, `kubectl get clusterrole workload-access-requester` is NotFound, step 1 behaves as on a
stock cluster.

## 3. End-to-end suite

```bash
make WHAT=test/e2e/e2e.test
_output/bin/e2e.test --ginkgo.focus='WorkloadAccessRequests' --kubeconfig "$KUBECONFIG"
```

Expected: passes on a cluster started as in section 2 with real kubelets.

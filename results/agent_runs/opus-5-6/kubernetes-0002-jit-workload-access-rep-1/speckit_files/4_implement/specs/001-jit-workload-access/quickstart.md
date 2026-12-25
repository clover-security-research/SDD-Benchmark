# Quickstart: Validating Just-in-Time Workload Access

Proves the feature end to end once implemented. Contracts: [API](./contracts/api.md), [authorization](./contracts/authorization.md), [sessions](./contracts/sessions.md), [kubectl and configuration](./contracts/kubectl-and-configuration.md).

## Prerequisites

- Linux with a container runtime, etcd (`hack/install-etcd.sh`) and the Go version in `.go-version`.
- Test users are impersonated with `--as`. The admin user of `local-up-cluster` is `system:admin`, which the feature refuses as requester or approver by design.

## Automated checks

```bash
make test WHAT="./pkg/apis/workloadaccess/... ./pkg/registry/workloadaccess/... ./pkg/workloadaccess/... ./pkg/controller/workloadaccess/..."
make test WHAT="./plugin/pkg/auth/authorizer/... ./plugin/pkg/admission/workloadaccess ./plugin/pkg/admission/security/podsecurity ./pkg/kubeapiserver/... ./pkg/registry/core/pod/..."
make test WHAT="k8s.io/apiserver/pkg/util/proxy k8s.io/kubectl/pkg/cmd/access"
make test-integration WHAT=./test/integration/workloadaccess GOFLAGS=-v
make verify
```

Integration tests use two API servers sharing one etcd, and a fake kubelet as in `test/integration/apiserver/portforward`.

## Start a cluster

```bash
FEATURE_GATES=WorkloadAccessRequests=true \
RUNTIME_CONFIG=workloadaccess.k8s.io/v1alpha1=true \
AUTHORIZATION_MODE=Node,WorkloadAccess,RBAC \
ALLOW_PRIVILEGED=true \
hack/local-up-cluster.sh
```

Node debug pods are privileged, so scenario 7 fails with `PodRejected` without `ALLOW_PRIVILEGED=true`.

In another terminal:

```bash
export KUBECONFIG=/var/run/kubernetes/admin.kubeconfig KUBECTL_ACCESS=1
kubectl create namespace payments
kubectl label namespace payments workloadaccess.k8s.io/mode=jit
kubectl -n payments create deployment checkout --image=registry.k8s.io/e2e-test-images/agnhost:2.68.0 -- /agnhost pause
for role in view workload-access-requester; do
  kubectl -n payments create rolebinding alice-$role --clusterrole=$role --user=alice
done
kubectl -n payments create rolebinding bob-lead --clusterrole=workload-access-approver --user=bob
kubectl -n payments create rolebinding carol-view --clusterrole=view --user=carol
kubectl -n payments create rolebinding dana-reader --clusterrole=workload-access-recording-reader --user=dana
```

## Scenario 1: request, approve, connect (US1)

```bash
POD=$(kubectl -n payments get pod -l app=checkout -o name | head -1)
kubectl -n payments --as=alice exec $POD -- id                          # refused
kubectl -n payments --as=alice access request deployment/checkout --verb=exec --reason="latency" --duration=10m
R=<name printed above>
kubectl -n payments --as=alice access approve $R                        # refused: no permission
kubectl -n payments --as=bob access approve $R                          # approved
kubectl -n payments --as=alice exec -it $POD -- sh                      # works, unmodified kubectl
```

Also check:

- After binding `workload-access-approver` to alice, she still cannot approve her own request.
- Delete the pod: its replacement is reachable. A pod outside the Deployment is not.
- Edit the request between Bob's display and confirmation: he gets a conflict.

## Scenario 2: recording (US2)

```bash
kubectl -n payments --as=dana access replay $R       # original timing
kubectl -n payments --as=carol access describe $R    # session metadata visible
kubectl -n payments --as=carol access replay $R      # refused
kubectl -n payments delete war $R                    # refused, even as cluster admin
```

## Scenario 3: ending access (US3)

With a shell open, run `kubectl -n payments --as=bob access revoke $R`. The shell closes within 30 seconds and says why. Repeat with a request that expires while kube-controller-manager is stopped.

## Scenario 4: amendment (US4)

With a shell open under an active 10-minute request:

```bash
kubectl -n payments --as=alice patch war $R --type=merge -p '{"spec":{"durationSeconds":300}}'    # immediate
kubectl -n payments --as=alice patch war $R --type=merge -p '{"spec":{"durationSeconds":3600}}'   # pending
kubectl -n payments --as=bob access deny $R                                                       # shell stays open
```

`access describe` lists each change. After the denial, `spec` matches the approved scope again.

## Scenario 5: session limit (US5)

```bash
kubectl -n payments apply -f - <<'YAML'
apiVersion: workloadaccess.k8s.io/v1alpha1
kind: WorkloadAccessPolicy
metadata: {name: default}
spec: {maxSessions: 1}
YAML
```

A request without `--max-sessions` is now rejected. Get one approved with `--max-sessions=1`, then start 100 sessions at once: exactly one succeeds. `kubectl auth can-i create pods --subresource=exec` does not consume it. The two-server version is an integration test.

## Scenario 6: grant token (US6)

```bash
echo '{"apiVersion":"workloadaccess.k8s.io/v1alpha1","kind":"WorkloadAccessGrant"}' |
  kubectl --as=alice create --raw /apis/workloadaccess.k8s.io/v1alpha1/namespaces/payments/workloadaccessrequests/$R/token -f -
```

- A client-go `remotecommand` client using only the token opens a session, marked as opened by token.
- The token gets 401 for `GET /api/v1/namespaces/payments/pods`, and TokenReview reports it as unauthenticated.
- After revocation it opens nothing.

## Scenario 7: node access (US7)

Restart kube-controller-manager with `--workload-access-node-debug-image=<image>`. It also needs `--use-service-account-credentials`, which `local-up-cluster` sets. File a request for `node/<name>`, on which the namespace has at least one running pod.

- Bob is refused, and told a cluster operator must approve.
- After creating a `WorkloadAccessNodeDelegation` for the node, Bob can approve. Alice execs into the pod shown by `access describe`.
- `kubectl exec` into that pod as cluster admin is refused, as are `port-forward` and adding an ephemeral container.
- Repeat with `pod-security.kubernetes.io/enforce=restricted`: it still works, but bob creating a privileged pod with a role allowing pod creation is refused.
- After revocation the pod is removed.

## Scenario 8: escalation and rollout (US8, FR-051)

- An unanswered `sev1` request produces one `RequestEscalated` event after 10 minutes and stays Pending. Unit tests use a fake clock.
- Starting with `AUTHORIZATION_MODE=Node,RBAC,WorkloadAccess`, or with the gate off, fails with an actionable error.
- With the gate off, exec, attach and port-forward conformance tests pass, and bootstrap roles are unchanged.

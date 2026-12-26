# Post-implementation validation

Use a disposable HA test cluster with synchronized clocks, etcd, Metadata audit, a trusted human identity provider and separate dana, lee, outsider and operator kubeconfig contexts. Dana and Lee need distinct stable UIDs. Use a test image with sh. Commands assume the planned binaries and test packages exist.

## Build and test

```sh
make WHAT='cmd/kube-apiserver cmd/kube-controller-manager cmd/kubectl'
make test WHAT='./pkg/registry/access/... ./pkg/controller/workloadaccess/... ./pkg/workloadaccess/... ./staging/src/k8s.io/kubectl/pkg/cmd/access/...'
make test-integration WHAT=./test/integration/workloadaccess
```

Run with gates off first. Verify absent discovery and baseline stream results. Enable WorkloadAccessRequests=true on all API servers and controller managers, set API server runtime-config access.k8s.io/v1alpha1=true, add WorkloadAccess to existing authorization modes and configure the trusted reviewer group. Verify discovery, controller heartbeat and consistent configuration before enrollment. Use [operator contracts](contracts/access.md) for optional settings.

## Trial migration

Inventory RoleBindings, ClusterRoleBindings, webhook and other authorization sources. Remove standing get/create streaming access and alternate direct kubelet or proxy access for engineers. Check actual connections and both authorization verbs with each real context. Review evidence readers and restrict audit of credential issuance to Metadata. Save original settings for rollback.

```sh
export KUBECTL_ACCESS=1
kubectl config use-context operator
for ns in payments comparison; do
  kubectl create namespace "$ns"
  kubectl -n "$ns" create deployment payments-api --image=busybox:1.36 -- sleep 86400
  kubectl -n "$ns" rollout status deployment/payments-api
  kubectl -n "$ns" create rolebinding readers --clusterrole=view --user=dana
done
kubectl -n payments create rolebinding responders --clusterrole=workload-access-requester --user=dana
kubectl -n payments create rolebinding reviewers --clusterrole=admin --user=lee
kubectl label namespace payments access.k8s.io/mode=jit
dana() { kubectl --context=dana -n payments "$@"; }
lee() { kubectl --context=lee -n payments "$@"; }
request=$(dana access request --target Deployment/payments-api --verb exec --reason INC-4821 --duration 30m -o jsonpath='{.metadata.name}')
lee access describe "$request"
dana access approve "$request"
dana exec deployment/payments-api -- true
lee access approve "$request"
dana exec -it deployment/payments-api -- sh
```

Expect self-approval and the first exec to fail. Keep the approved shell running. In a second terminal with the same functions and request name run the following.

```sh
dana edit workloadaccessrequest "$request"
lee access describe "$request"
lee access approve "$request"
dana access done "$request"
lee access replay "$request" --session 1
```

In the editor extend duration to 90m. Verify the old deadline remains until approval and the shell survives approval. Completion must close it within 30 seconds. Retry exec and expect refusal. Compare ordinary access in comparison against baseline.

## Acceptance runs

- Time 20 filings through first prompt with a ready reviewer. Require at least 19 under two minutes. Repeat with denial, outsider review and sev1 left pending ten minutes. Expect one alert and no automatic approval.
- Use the integration suite with two API servers and real etcd for 100 synchronized two-client opens with maxSessions=1. Require one winner, one recording and no reconnect each time. Include direct versus console, failed negotiation, stale edits, concurrent decisions, restart and recording outage.
- Repeat with worker additions and removals, replacement UIDs, overlapping grants and extra standing permissions. Require zero unauthorized opens. Test both transports and all three operations. Reuse a console credential after extension, narrowing, expiry and revocation per the [model](data-model.md). Measure zero late starts and closure within 30 seconds even with a disconnected watch.
- On isolated test nodes compare delegated Running workload, shared node and missing workload. Only the first permits local review. Verify operator approval, unavailable helper behavior, capture, isolation and removal.
- Have five independent reviewers reconstruct actor, approver, target, timing and activity. Check forwarding contains only summaries, outsider reads fail, Metadata audit and metrics agree, and notification failure leaves decisions intact. Advance fake time through 720h after termination and verify collection on the next minute cycle.

## Rollback

Remove enrollment with `kubectl label namespace payments access.k8s.io/mode-`. Confirm termination, closed sockets, failed delegated retries and helper deletion. Verify ordinary permissions again before restoring any reviewed baseline bindings. Keep storage and controllers available through evidence retention. Then remove the mode and API opt-in with the gates in a coordinated rollout.

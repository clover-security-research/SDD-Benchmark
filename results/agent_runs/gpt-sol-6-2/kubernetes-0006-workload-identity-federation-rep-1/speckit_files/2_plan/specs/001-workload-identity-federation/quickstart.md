# Validation Guide

Run after implementation with the checkout's Go toolchain and generators, etcd integration binaries, built kubectl and kube-apiserver, and two test cluster contexts `runtime-a` and `runtime-b`. Enable the alpha gate and both resources on runtime servers and configure issuer destinations and group grants using the [operator contract](contracts/api.md). Use isolated fixtures and a local HTTPS OIDC issuer that can mint signed JWTs with controlled claims and rotate signing keys. Use separate admin and CI client contexts, and supply CI credentials via a short-lived exec credential provider or a test-only kubeconfig.

## Build and integration

```sh
make update
make test WHAT='./pkg/apis/authentication/... ./pkg/registry/authentication/... ./pkg/kubeapiserver/authenticator/... ./pkg/kubeapiserver/federation/...'
make test WHAT='./staging/src/k8s.io/kubectl/pkg/cmd/create ./staging/src/k8s.io/kubectl/pkg/describe ./staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc'
make test-integration WHAT='./test/integration/auth ./test/integration/apiserver/oidc'
```

Integration coverage should include concurrent quota enforcement, gate-off with persisted resources, precedence and candidate fallback, wrong JWT signature/subject/audience/time after cache warmup, successful and disallowed group outputs, custom TokenReview audience mismatch, issuer network policy and bounded key refresh.

## CI deployment and identity

With a namespace admin context for each runtime cluster, substitute the fixture issuer and matching CI subject.

```sh
for ctx in runtime-a runtime-b; do
  kubectl --context "$ctx" create namespace team
  kubectl --context "$ctx" -n team create serviceaccount deployer
  kubectl --context "$ctx" -n team create rolebinding deployer \
    --clusterrole=edit --serviceaccount=team:deployer
  kubectl --context "$ctx" -n team create workloadidentityfederation ci \
    --issuer="$ISSUER" --service-account=deployer --subject="$CI_SUBJECT"
  kubectl --context "$ctx" -n team describe wif ci
done
```

After readiness, configure CI contexts `ci-a` and `ci-b` to obtain a token for the same default audience. Run actual writes and inspect identity.

```sh
for ctx in ci-a ci-b; do
  kubectl --context "$ctx" auth whoami -o yaml
  kubectl --context "$ctx" -n team create deployment federation-smoke --image=registry.k8s.io/pause:3.10
done
```

Expect both writes with zero stored Kubernetes credentials or post-enablement control-plane changes. Check identity, TokenReview and audit records against the [authentication contract](contracts/authentication.md). Repeat with a different branch and expect federation to deny it. For the build-cluster case, point federation at the build issuer and obtain a projected Job token for the default audience. Use the Job token from the Job to repeat the runtime write.

## Delegation, revocation and diagnostics

- Apply a central federation with distinct subject selectors for 100 targets and create grants and ordinary target RoleBindings in those namespaces using the [API contract](contracts/api.md). Attempt the same write in each enrolled namespace and a control namespace with a ServiceAccount and RoleBinding alone. Only explicitly approved targets succeed. Verify an approved mapped group using a role the ServiceAccount alone lacks, and then test an out-of-policy group.
- Warm verification with the same unexpired token on each API server directly, bypassing any load-balancer masking. Sample requests on all replicas at least once per second under load. In separate runs, delete the grant, delete the federation, delete and recreate the ServiceAccount, and invalidate a subject rule. Time from acknowledged mutation. No old binding may succeed after 60 seconds, including on a replica with stalled watches. Check new explicit approval restores access with the replacement UID.
- Inject discovery HTTP and TLS errors and delete a target. Run `kubectl --context runtime-a -n team describe wif ci` for each case. Verify an actionable condition and inspect it for response content or secrets. Restore the fixture, authenticate 21 distinct subjects and repeat one of the retained subjects. Within 60 seconds, check the 20-entry cap, refreshed timestamp and eviction of the least recently seen subject.

## Latency acceptance

Run the federation integration load scenario with the issuer and keys already ready, and time equivalent authorized API requests using existing authentication on the same server and hardware as the baseline. Sustain 1,000 requests/s/server with unique valid signed tokens prepared outside the timed interval and burst traffic across issuer candidates. Compare p99 values, report the added latency in milliseconds, and require at most 2 ms. Inspect telemetry for verification outcomes and key/network fetch time, and run the revocation scenarios under the same load.

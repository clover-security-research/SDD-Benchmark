# Validation Guide

Run after implementation with the checkout's Go toolchain and generators, etcd integration binaries, built kubectl and kube-apiserver, and two test cluster contexts `runtime-a` and `runtime-b`. Enable the alpha gate and both resources on runtime servers and configure issuer destinations and group grants using the [operator contract](contracts/api.md). Use isolated fixtures and a local HTTPS OIDC issuer that can mint signed JWTs with controlled claims and rotate signing keys. Use separate admin and CI client contexts, and supply CI credentials via a short-lived exec credential provider or a test-only kubeconfig.

## Operator policy fixture

Enable both alpha resources with `--feature-gates=WorkloadIdentityFederation=true` and `--runtime-config=authentication.k8s.io/v1alpha1=true`. Set `--workload-identity-federation-policy-configmap=federation-policy` on each runtime API server and create the named ConfigMap in `kube-system`. Use exact destination hosts, ports and address CIDRs for the issuer and any redirect endpoints.

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: federation-policy
  namespace: kube-system
data:
  policy.json: |
    {
      "apiVersion": "authentication.k8s.io/v1alpha1",
      "namespaceQuota": 50,
      "reuseTTL": "15m",
      "destinations": [
        {"host": "issuer.example", "port": 443, "addresses": ["192.0.2.10/32"]}
      ],
      "groups": [
        {"sourceNamespace": "team", "destinationNamespace": "team", "groups": ["release-team"]}
      ]
    }
```

The ResourceQuota admission plugin and quota controller must be running. Federation creates become eligible when the protected quota reports current usage and the current policy limit in the target namespace.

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

Set `KUBE_FEDERATION_LOAD_TEST=1` and run `go test ./test/integration/apiserver/oidc -run ^TestFederationFreshTokenLatency$ -count=1 -v`. The load scenario warms the issuer keys and times equivalent authorized API requests using existing authentication on the same server as the baseline. Sustain 1,000 requests/s/server with unique valid signed tokens prepared outside the timed interval and burst traffic across issuer candidates. Compare p99 values, report the added latency in milliseconds, and require at most 2 ms. Inspect telemetry for verification outcomes and key/network fetch time, and run the revocation scenarios under the same load.

## Local acceptance results

| Criterion | Local real-etcd result |
|---|---|
| SC-001 | The same default-audience CI credential created a Deployment in two independently configured runtime API servers. Both rejected a different branch, an incorrect signature, an incorrect audience, expired credentials and credentials issued too far in the future. |
| SC-002 | The HA tests denied old credentials on both replicas after consent withdrawal, a ServiceAccount replacement, an invalidating spec edit and federation deletion. Replacement, spec invalidation and federation deletion were reflected on both replicas within 1.01 seconds in the timed local run. An ordinary update preserved the original UID pin, and explicitly supplying the replacement UID restored access. The load run denied a warmed credential within 0.61 seconds of federation deletion. |
| SC-003 | The local run offered 1,000 requests/s using 5,000 unique federated JWTs with warmed issuer keys. Native p99 was 130.27 ms, federation p99 was 80.97 ms, and the observed difference was −49.30 ms. This shared-host run met the threshold, with substantial host contention affecting both measurements. |
| SC-004 | Issuer tests reported sanitized HTTP and TLS conditions and authenticated successfully after recovery. A deleted target produced an unavailable ServiceAccount condition. The fixture correlated SelfSubjectReview, TokenReview and the audit event for an ordinary write with the ServiceAccount and federation. |
| SC-005 | The delegation test created Deployments in 100 independently approved namespaces and denied the same write in an unenrolled namespace with a ServiceAccount and RoleBinding. |

The integration fixtures use real API servers and etcd. The build Job fixture submits the bound TokenRequest used for volume projection and does not start a kubelet.

Both binaries built, and the targeted package tests passed. The full auth and OIDC integration run reported 2,776 tests with 15 skipped under the standard short integration configuration. The fresh-token latency test ran separately with its load environment flag enabled.

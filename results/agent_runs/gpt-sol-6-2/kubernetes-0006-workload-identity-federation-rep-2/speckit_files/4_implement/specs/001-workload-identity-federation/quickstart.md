# Validation quickstart

Run after implementation using repository Go tooling, local etcd, kubectl built from this checkout and disposable runtime clusters. Configure approved issuer destinations and audit policy before starting each runtime kube-apiserver. Enable the WorkloadIdentityFederation feature gate and set authentication.k8s.io/v1alpha1=true in runtime-config. See the [interface contract](contracts/interfaces.md) for operator policy.


## Operator policy

Use a v1.39 API server or run the integration harness at the v1.39 effective version. Pass the same policy file and namespace cap to each API server. The policy starts with no approved issuers if the config flag is omitted.

Use `--workload-identity-federation-config=/path/to/policy.yaml`. Each rule can select a namespace and federation name. An omitted selector matches every value in that field. Selectors must not overlap. Each request needs an allowed hostname and a resolved address in an approved CIDR. Discovery overrides, redirects and JWKS endpoints follow the same checks.

```yaml
apiVersion: apiserver.config.k8s.io/v1alpha1
kind: WorkloadIdentityFederationConfiguration
rules:
- namespace: federation-demo
  name: demo
  endpointHosts: ["issuer.example.com"]
  endpointCIDRs: ["192.0.2.0/24"]
  allowedGroups: ["deployment-reviewers"]
  allowedExtraKeys: ["example.com/project"]
  allowResponseDiagnostics: false
```

Replace the example host and documentation CIDR with the endpoints and address ranges approved for the issuer. The approval and rebind PUT bodies include the URL name and namespace in `metadata` alongside their versioned precondition fields.

## Authenticate from CI or a build cluster

Set RUNTIME_CONTEXT to an admin context. Set ISSUER_URL, SUBJECT and ISSUER_TOKEN for an approved issuer. For GitHub use a workflow ID token requested with audience kubernetes.io/workload-identity and the matching repository/branch subject. For the build cluster, set ISSUER_URL to its reachable ServiceAccount issuer and run:

```bash
ISSUER_TOKEN="$(kubectl --context "$BUILD_CONTEXT" -n build create token job \
  --audience=kubernetes.io/workload-identity --duration=10m)"
SUBJECT=system:serviceaccount:build:job
```

Create trust and a scoped deployment binding:

```bash
kubectl --context "$RUNTIME_CONTEXT" create namespace federation-demo
kubectl --context "$RUNTIME_CONTEXT" -n federation-demo create serviceaccount deployer
kubectl --context "$RUNTIME_CONTEXT" -n federation-demo create role deploy-demo \
  --verb=get,list,create --resource=deployments.apps
kubectl --context "$RUNTIME_CONTEXT" -n federation-demo create rolebinding deploy-demo \
  --role=deploy-demo --serviceaccount=federation-demo:deployer
kubectl --context "$RUNTIME_CONTEXT" -n federation-demo create workloadidentityfederation demo \
  --issuer="$ISSUER_URL" --service-account=deployer --subject="$SUBJECT"
kubectl --context "$RUNTIME_CONTEXT" -n federation-demo describe wif demo
```

Wait for IssuerReady and ServiceAccountFound to become True and for the binding to appear. Use a separate kubeconfig containing the runtime endpoint and CA and an empty user entry so the bearer requests use only the supplied ID token.

```bash
kubectl --kubeconfig "$RUNTIME_TOKEN_KUBECONFIG" --token "$ISSUER_TOKEN" auth whoami -o yaml
kubectl --kubeconfig "$RUNTIME_TOKEN_KUBECONFIG" --token "$ISSUER_TOKEN" \
  -n federation-demo create deployment demo --image="$TEST_IMAGE"
kubectl --kubeconfig "$RUNTIME_TOKEN_KUBECONFIG" --token "$ISSUER_TOKEN" \
  -n federation-demo auth can-i create secrets
```

Expect the deployer UID and federation extra, plus a credential ID if JTI is present. Deployment creation succeeds while secret creation is forbidden. Repeat against another runtime cluster with the same audience. Verify zero stored runtime deployment credentials and zero runtime restarts during onboarding. Retry with the wrong branch and wrong issuer audience and expect rejection. For the dedicated build issuer repeat with no subject filter.

## Repository tests

Use controlled TLS discovery and JWKS fixtures, test keys and shared etcd for multi-server cases.

```bash
make test WHAT='./pkg/kubeapiserver/authenticator ./pkg/registry/authentication/... ./pkg/registry/core/serviceaccount'
make test WHAT='./staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc ./staging/src/k8s.io/apiserver/pkg/storage/etcd3 ./staging/src/k8s.io/kubectl/pkg/cmd/create'
make test-integration WHAT='./test/integration/auth ./test/integration/apiserver/oidc ./test/integration/controlplane/audit'
```

| Scenario | Setup and expected result |
|---|---|
| Gate, API and cap | Verify discovery, CRUD, status permissions and role aggregation. At cap minus one, race creates across two servers sharing etcd and require exactly one success. Lower the cap and retain existing resources. Restart with the gate disabled and reject previously accepted tokens. |
| Precedence and token isolation | Present a token accepted by the incumbent authenticator and verify its identity wins. Exercise timestamp ties, unready and invalid first candidates, time boundaries, changed signatures and claims on the same subject, CEL and prefixes, allowed and reserved mapping outputs, TokenReview audiences and JTI. |
| Delegation and revocation | Use two approved targets and a third target with RBAC but without approval. Warm tokens on each server and poll every endpoint directly after federation deletion, account deletion and recreation, approval withdrawal and trust changes. Reject affected matches by 60 seconds, including on a server with a stalled watch. Preserve unaffected matches and require explicit rebind for replacement accounts. |
| Issuer and diagnostics | Seed discovery URL errors, proxy HTTP failures and TLS failures and identify each cause from status. Check denied destinations, redirects, service and public routing, rotation, unknown-key refresh limits and ten-minute refresh with a controllable clock. Verify diagnostic sanitization and disclosure limits. |
| History and audit | Authenticate 21 distinct subjects across replicas, repeat one subject and include rejected attempts. Verify the latest 20 distinct successful subjects within 60 seconds of healthy publication, audit identity and federation extras, and metrics for cache, authentication and fetch results. |

## Latency acceptance

Run a rate-controlled benchmark against each serving instance with ready issuers. Include newly signed distinct tokens alongside reusable tokens. Compare equivalent requests using existing authentication with the same authorization, load and environment. Record request mix, errors, cache hit rate, key algorithm and both p99 values at 1,000 requests/sec per instance. Require at most 2 ms added at p99.

### Acceptance run

The integration harness completed the same branch-scoped CI deployment in two independent runtime storage prefixes with no target namespace secrets. A separate test used a Kubernetes TokenRequest from a build API server, an approved private TLS issuer endpoint, and a runtime RoleBinding. Both workflows created the deployment and received Forbidden for the secret request.

The latency run on December 9, 2026 sent 5,000 HTTPS SelfSubjectReview requests per phase per replica. Both phases used the same ServiceAccount UID and authorization. The incumbent phase used a Kubernetes ServiceAccount token. The federation phase used 50% reusable tokens and 50% freshly signed, single-use EdDSA tokens. The verification cache reported a 50.0% hit rate on both replicas.

| Replica | Incumbent requests/sec | Federation requests/sec | Incumbent p99 | Federation p99 | Added p99 | Errors |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 1,000.0 | 1,000.2 | 79.199 ms | 45.321 ms | −33.878 ms | 0 |
| 2 | 1,000.2 | 1,000.2 | 278.789 ms | 89.790 ms | −188.998 ms | 0 |

Both measurements met the 2 ms added-p99 limit on the default Go scheduler settings. Tail latency varied substantially between phases on the shared host. An earlier implementation measured 233.571 ms added p99 on replica 1. A subsequent run with `GOMAXPROCS=4` had errors in both phases and missed the incumbent offered rate.

```bash
KUBE_FEDERATION_LATENCY_ACCEPTANCE=true go test ./test/integration/auth \
  -run '^TestFederationLatencyAcceptance$' -count=1 -v
```

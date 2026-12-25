# Alpha validation guide

Run after implementation from the repository root with the checkout Go toolchain, make, etcd on PATH and matching kubectl. The following test names are planned entry points. The integration fixture starts two API servers sharing etcd, a second independent runtime cluster, TLS discovery/JWKS servers, a build issuer and a metadata-level audit sink. Use disposable clusters only.

```sh
make update
make test WHAT='./pkg/apis/authentication/... ./pkg/registry/authentication/... ./pkg/kubeapiserver/... ./staging/src/k8s.io/apiserver/pkg/storage/etcd3 ./staging/src/k8s.io/kubectl/pkg/cmd/create ./staging/src/k8s.io/kubectl/pkg/describe'
make test-integration WHAT=./test/integration/auth KUBE_TEST_ARGS='-run TestWorkloadIdentityFederation -count=1'
```

## Trusted branch (SC-001)

Use a disposable enabled cluster with public GitHub discovery access, an administrator context and a fresh GitHub Actions main job token for vantor/claims-api with audience kubernetes.io/workload-identity. Set JOB_CONFIG to a temporary kubeconfig containing only that bearer identity and the destination server and CA. Keep credentials out of logs and remove the file after testing.

```sh
kubectl create namespace claims-api
kubectl -n claims-api create serviceaccount deployer
kubectl -n claims-api create role deploy --verb=create --resource=deployments.apps
kubectl -n claims-api create rolebinding deploy --role=deploy --serviceaccount=claims-api:deployer
kubectl -n claims-api create wif main --issuer github --service-account deployer \
  --subject repo:vantor/claims-api:ref:refs/heads/main
kubectl -n claims-api wait --for=condition=IssuerReady wif/main --timeout=2m
kubectl -n claims-api describe wif main
kubectl --kubeconfig="$JOB_CONFIG" auth whoami -o yaml
kubectl --kubeconfig="$JOB_CONFIG" -n claims-api create deployment demo --image=nginx
kubectl --kubeconfig="$JOB_CONFIG" -n claims-api auth can-i get secrets
```

Expect the [contract identity](contracts/interfaces.md), successful create and final no (nonzero exit). Repeat whoami with a feature branch token and expect authentication failure. As admin patch the subject, then check that only the newly selected branch works after convergence.

```sh
kubectl -n claims-api patch wif main --type=merge -p '{"spec":{"subjects":["repo:vantor/claims-api:ref:refs/heads/feature"]}}'
kubectl delete namespace claims-api
```

## Integration assertions

- **Revocation (SC-002)** — Warm every replica with long TTL. Separately delete WIF, account and delegation, narrow rules and stall watches. Probe every second with fresh and cached credentials. Require zero successes from 60s onward. Simulate failed consistent reads. Verify immediate known absence, replacement UID and renewal per [model](data-model.md).
- **Diagnostics (SC-004)** — Serve HTML, untrusted TLS, malformed JWKS and remove the account in separate runs. Identify all four from describe alone, check redaction and recovery. Verify blocked redirect and JWKS listeners receive zero requests. Rotate keys and measure refresh limits. Check 21 subjects, repeat promotion, failed attempts and concurrent status merges.
- **Isolation (SC-005)** — Present one build token to both private-CA destinations, then require a unique audience on one. Test central approval for only one of two same-named targets. Mutate each approval dimension. Require zero unauthorized grants including forbidden mapped groups, extras, invalid signatures, wrong times and same-subject tokens carrying different attributes.
- **Attribution (SC-006)** — Compare explicit compatible and incompatible TokenReviews, omitted scope, whoami and audit events. Match every successful request to account and source. Verify distinct JTI values and missing JTI. Exercise legacy overlap, equal timestamps, earlier invalid candidates and native account tokens.
- **Operations** — Run gate off/on/off with retained storage. Check discovery, role permissions, status protection, invalid options and concurrent create/apply at limit across replicas. Verify updates and deletion at capacity, metrics label bounds and ordinary quota and Pod Security denials.

## Performance (SC-003)

Use dedicated identical servers and pre-generated unique signed tokens with repeated subjects. Run the planned opt-in integration load case with sufficient test timeout.

```sh
WIF_LOAD=1 make test-integration WHAT=./test/integration/auth KUBE_TEST_ARGS='-run ^TestWorkloadIdentityFederationLoad$ -count=1 -timeout=60m -v'
```

Run matched ordinary account and fresh federated requests against the same authorized endpoint at 1,000 requests/s per server for 15 minutes each after warmup. Record achieved throughput, errors, cache hits and per-server p99. Require 900,000 measured requests per server per arm, no unexpected failures and federated minus baseline p99 at most 2ms on every server. Check fresh tokens do not hit result cache.

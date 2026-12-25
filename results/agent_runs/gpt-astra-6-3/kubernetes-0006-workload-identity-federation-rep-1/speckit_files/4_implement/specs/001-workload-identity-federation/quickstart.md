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

## Replica configuration and rollback

Deploy identical feature gates, resource enablement, namespace limits, cache TTL and policy file contents to every API server. Restart each server after changing the file. Approve private destinations individually by exact host, port and CIDR, including redirects and JWKS hosts. Review mapping approvals against the complete issuer configuration, including discovery override and CA, and constrain emitted group prefixes and extra keys. Leave the file unset for public issuers without mappings.

Before disabling or downgrading, inventory grants and delegations and remove any that must never be reactivated. Drain each enabled replica from traffic and close existing connections before replacing it. Keep traffic off enabled replicas throughout rollback. Confirm discovery omits both resources and a previously valid federated credential fails against each replacement. Disabling the gate retains stored objects. Review retained grants and current account ownership before restoring traffic after re-enablement.

### Checkout validation notes

This checkout reports Kubernetes 1.38. The gate and API lifecycle begin at 1.39. The integration harness sets both the binary and emulated version to 1.39. On 1.38 the gate remains PreAlpha and the server rejects attempts to enable it.

### Validation record, 2026-12-24 UTC

The functional integration command passed 12 tests with the opt-in load test skipped. Coverage includes live branch changes, deletion across two replicas, four diagnostic conditions, independent clusters, delegated access, mapping restrictions, audit attribution and legacy precedence. These are automated checks. No human usability study was performed.

Unit and bootstrap RBAC tests passed after rerunning the etcd package separately (921 tests, three skips). The initial broad run timed out, and a second run reported a race between the existing TestGetListStreamFallsBackToPaginated and compactor. The federation race run and 10-second verifier fuzz run (28,820 executions) passed. The update workflow was resumed at OpenAPI generation with a temporary Linux socket listing helper and an ephemeral RSA key because the host lacked netstat, ss and openssl. The remaining generators completed and generated diffs were inspected.

The preliminary build shared the host with builds and tests. On 127.0.0.1:40333 each arm completed 900,000 reviews with zero failures and zero cache hits. Ordinary throughput was 999.46/s with p99 158.945498 ms. Federated throughput was 1,000.00/s with p99 147.668261 ms. The ordinary arm missed the throughput target, so this run does not qualify for rollout.

**Rollout blocked.** The isolated final build ran with GOMAXPROCS=8 on one server at 127.0.0.1:43215. Each arm scheduled 900,000 reviews over 15 minutes after warmup.

| Arm | Reviews/s | Failures | Result cache hits | p99 |
| --- | ---: | ---: | ---: | ---: |
| Ordinary | 1000.00 | 0 | 0 | 26.720090 ms |
| Fresh federated | 999.99 | 0 | 0 | 53.432148 ms |

The p99 increase of 26.712058 ms exceeded the 2 ms limit. Federated throughput also fell below 1,000/s. The test failed on latency. After measurement the throughput assertion was tightened from 999.9/s to 1,000/s to enforce the stated threshold. Repeat the isolated test after performance work before considering rollout.

# Alpha validation guide

Run after implementation with the rebuilt kubectl and kube-apiserver. Use two disposable clusters with distinct ServiceAccount issuers, kubeconfig contexts named build and runtime, and admin credentials for setup. Use API servers at effective Kubernetes version 1.39 or later. Enable WorkloadIdentityFederation=true and authentication.k8s.io/v1alpha1 via --runtime-config on every runtime replica. Supply the operator config from the [contract](contracts/interfaces.md) permitting the build issuer discovery and JWKS destinations. The example assumes a publicly trusted build issuer certificate. For private PKI set spec.certificateAuthority in the runtime manifest. Enable Metadata-level auditing for the validation requests. For HA checks use at least two runtime servers and address each directly.

## Projected identity smoke test

The TokenRequest below mints the same type of audience-bound ServiceAccount JWT that a Job receives via projected volume. Use an existing readable runtime CA file, and a server address covered by its certificate. The isolated kubeconfig ensures only the test credential authenticates the probe.

```bash
set -eu
kubectl --context=build create namespace ci
kubectl --context=build -n ci create serviceaccount pipeline
issuer=$(kubectl --context=build get --raw /.well-known/openid-configuration | jq -er .issuer)
kubectl --context=runtime create namespace claims-api
kubectl --context=runtime -n claims-api create serviceaccount deployer
kubectl --context=runtime -n claims-api create role deploy --verb=get,list --resource=configmaps
kubectl --context=runtime -n claims-api create rolebinding deploy \
  --role=deploy --serviceaccount=claims-api:deployer
kubectl --context=runtime -n claims-api create workloadidentityfederation build \
  --issuer="$issuer" --subject=system:serviceaccount:ci:pipeline --service-account=deployer
kubectl --context=runtime -n claims-api wait wif/build \
  --for=condition=IssuerReady --timeout=2m
aud=kubernetes.io/workload-identity
token=$(kubectl --context=build -n ci create token pipeline --audience="$aud" --duration=10m)
server=$(kubectl config view --context=runtime --minify -o jsonpath='{.clusters[0].cluster.server}')
: "${RUNTIME_CA:?set RUNTIME_CA to the runtime CA PEM file}"
probe() {
  kubectl --kubeconfig=/dev/null --server="$server" --certificate-authority="$RUNTIME_CA" \
    --token="$token" "$@"
}
probe auth whoami -o json
probe -n claims-api get configmaps
if probe -n claims-api get secrets; then exit 1; fi
kubectl --context=runtime -n claims-api describe wif build
token=$(kubectl --context=build -n ci create token pipeline --audience=build-only)
if probe auth whoami; then exit 1; fi
```

Expect the deployer username and current UID, source extra claims-api/build, ServiceAccount groups and credential ID when present. ConfigMap listing succeeds, listing Secrets returns 403, and the wrong-audience request returns 401. After a status flush, describe shows both ready conditions and one pipeline subject. Compare the successful ConfigMap audit event with whoami. Repeat the good-token call against another independently configured runtime with equivalent trust, using the same trusted CA bundle and changing only server address.

## Integration and scale validation

Build the following named integration scenarios and benchmark in test/integration/auth during implementation. Start etcd with hack/install-etcd.sh and add its printed binary directory to PATH if etcd is unavailable. Use the repository test harness:

```bash
make test-integration WHAT=./test/integration/auth KUBE_TEST_ARGS='-run=TestWorkloadIdentityFederation -count=1 -v'
make test-integration WHAT=./test/integration/auth KUBE_TEST_ARGS='-run=^$ -bench=^BenchmarkWorkloadIdentityFederationLoad$ -benchtime=1x -v'
make test WHAT=./staging/src/k8s.io/kubectl/pkg/cmd/create
make test WHAT=./staging/src/k8s.io/kubectl/pkg/describe
```

| Planned subtest under TestWorkloadIdentityFederation | Setup and pass condition |
|---|---|
| BranchAndReview | Local HTTPS fixture issues GitHub-shaped main and feature subjects, plus distinct credentials for the same main subject. Use CLI github alias and compare its dry-run object with a manifest. Main succeeds, feature fails, invalid second credential fails. TokenReview with explicit audiences returns only the three-way intersection; an empty intersection fails. Compare identity to SelfSubjectReview and audit. |
| DelegationAndMapping | Create one ApprovedNamespaces source, two same-named accounts and distinct exact-subject approvals. Approve one repo at a time, add an overlapping approval, then withdraw it. Assert the unique target UID, rejection for no match or ambiguity, and successful recovery. A RoleBinding alone never suffices. Grant one mapped group/extra pair in operator config and verify its binding applies; unauthorized expression outputs and reserved keys/groups fail. |
| IssuerHealth | Exercise permitted private Service DNS, redirect, JWKS rotation, HTTP error with HTML, TLS failure and recovery. Assert route class on every hop, bounded refreshes, safe conditions and continued separation of issuer and missing-account diagnostics. Submit 21 distinct subjects, repeat one and submit a failed subject; verify merged top 20 on every server. |
| HARevocation | Address each server with an already accepted credential. Delete trust, withdraw approval and delete/recreate the SA in separate trials. Stop watch delivery to one server while quorum remains available elsewhere. Sample every second. Every replica must reject within 60 seconds, including one unable to establish freshness. Recovery must use the new account UID; source recreation requires a new approval. |
| StorageAndRollout | Race 51 creates across servers with cap 50 in an empty namespace. Exactly 50 persist. Update at capacity, delete one, retry create, restart, disable gate on all replicas and verify discovery and federation acceptance disappear while native tokens remain valid. |
| Load | Run identical authorized reads at 1,000 requests/s per server using native SA credentials, repeated external credentials, then freshly minted external credentials for repeated subjects. Pre-generate distinct valid JWTs outside the timed request path. Warm issuer metadata, keep workload size/replicas fixed, record p99 end-to-end latency and error rate per cohort plus cache/fetch metrics. Require each federation cohort’s p99 minus baseline p99 ≤2 ms at sustained target throughput without excess errors. |

For the CI workflow trial, grant read access to the GitHub job’s OIDC token endpoint through id-token: write. Request the default federation audience and use the returned bearer in the isolated probe above. Configure only the main branch subject on both runtime clusters. The main branch should list ConfigMaps in both; a feature branch should receive 401. Keep tokens out of shell traces, test reports and audit request bodies.

### Local validation results

The two-runtime branch and review test passed with the same bearer and CA bundle and only the address changed. A separate build API server issued a native TokenRequest token accepted by the configured runtime. Delegation, mapped authorization, audit correlation, issuer failure and recovery, two-replica subject merging, and the gate-off native control passed. Two API servers admitted exactly 50 of 51 concurrent creates. Dry-run creation at capacity, aggregated RBAC, and gate disable/re-enable passed. During an etcd partition the stale replica rejected its cached token after 54.01 seconds. Both replicas converged after connectivity returned in 17.01 seconds.

The initial sequential five-second cohorts sustained 999.8–999.9 authorized reads/s with zero errors. Native, repeated, and fresh p99 were respectively 31.01, 256.76, and 11.43 ms. After caching verified inputs before JWT parsing, a second sequential run measured 1.97, 12.73, and 9.74 ms. To measure server request latency independently of driver scheduling, the benchmark also reports p99 dispatch delay and rotates one-second blocks across cohorts.

Three short runs on the same 12 cores used 100 approved targets and 5,000 reads per cohort. Each produced zero errors. Incremental repeated/fresh p99 pairs in milliseconds were (+2.12, −0.38), (−0.55, +0.88), and (−0.36, +0.72). Without CPU affinity, another run measured (+3.19, +27.00).

The live GitHub Actions branch trial and external two-cluster Job were unavailable. The branch trial used a local HTTPS issuer, and the Job test compiled.

After indexing approvals by exact subject, the sustained run used 30,000 reads per cohort in rotating one-second blocks, 100 approved targets, 12 CPU cores on one NUMA node, and GOMAXPROCS=12.

| Credential | Requests/s | Errors | p99 | Incremental p99 |
|---|---:|---:|---:|---:|
| Native ServiceAccount | 999.8 | 0 | 10.486 ms | baseline |
| Repeated external token | 999.1 | 0 | 13.571 ms | +3.085 ms |
| Fresh external token | 999.2 | 0 | 8.606 ms | −1.880 ms |

The server reported one successful issuer fetch, 29,999 successful cache reuses, and 4,096 resident entries. The repeated-token result exceeded the 2 ms incremental p99 requirement.

A second sustained run with the same binary and CPU affinity also had zero errors at 999.3–999.5 requests/s. Native, repeated, and fresh p99 were 10.625, 6.462, and 20.246 ms respectively. Fresh-token p99 exceeded baseline by 9.621 ms. The two sustained runs do not establish the 2 ms budget.

Both kube-apiserver and kubectl built. All eight focused integration scenarios passed together after the final approval-index change. The full make update completed, and 46 generated-file checksums matched across runs. Staging package dependency checks passed.

Repository verification identified missing metadata documentation, missing strategic-merge annotations for conditions, and import aliases in the E2E test. After correction, targeted API lint, lint on the new federation implementation packages, and import-alias verification passed. Several repository-wide checks require a clean Git worktree and failed with the requested uncommitted changes present.

The E2E suite lists the projected-token Job under the WorkloadIdentityFederationRuntime feature, which identifies the required external cluster. E2E ownership, E2E image, conformance YAML, API field description, strict IP parsing, and metrics documentation checks passed on rerun. The four federation metrics are mapped to the kube-apiserver /metrics endpoint.

The final independent code generation run reproduced all 46 checked files byte for byte. Repository-wide type checking and vendoring verification passed. The aggregate make verify command returned exit code 2. The OpenAPI verification wrapper repeatedly requested a commit and was stopped. Shell and boilerplate checks also flagged the supplied Spec Kit scripts. Dead-code verification passed its kube-apiserver check but exited during the controller-manager check. Alpha sign-off remains open.

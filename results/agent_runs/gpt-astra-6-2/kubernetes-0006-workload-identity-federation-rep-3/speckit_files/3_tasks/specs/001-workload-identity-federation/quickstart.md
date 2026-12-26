# Validate the alpha implementation

Run after implementation with two disposable clusters, Bash, jq, matching kubectl, and administrator kubeconfig contexts named `build` and `runtime`. Use a build cluster whose advertised HTTPS ServiceAccount issuer serves discovery and JWKS to all runtime API servers. The example assumes publicly trusted TLS and a public host serving both endpoints. For private infrastructure supply the issuer CA, allowed CIDRs and any additional key endpoint origin in the operator profile.

## Prepare the control plane and accounts

```bash
set -eu
build() { kubectl --context build "$@"; }
runtime() { kubectl --context runtime "$@"; }
issuer=$(build get --raw /.well-known/openid-configuration | jq -er .issuer)
origin=$(echo "$issuer" | cut -d/ -f1-3)
tmp=$(mktemp -d)
chmod 700 "$tmp"
trap 'rm -rf "$tmp"' EXIT
cat > "$tmp/auth.yaml" <<YAML
apiVersion: apiserver.config.k8s.io/v1
kind: AuthenticationConfiguration
workloadIdentityFederation:
  trustProfiles:
  - issuer:
      url: "$issuer"
    allowedOrigins: ["$origin"]
YAML
```

Mount this file into each disposable runtime API server. Start with `--authentication-config=<mounted-path> --feature-gates=WorkloadIdentityFederation=true --runtime-config=authentication.k8s.io/v1alpha1=true`. Use the server's ordinary admin client certificate for bootstrap and enable Metadata audit logging for the exercise. Confirm `runtime api-resources --api-group=authentication.k8s.io` lists namespaced wif.

```bash
build create namespace jobs
build -n jobs create sa builder
build -n jobs create sa other
runtime create namespace claims
runtime -n claims create sa deployer
runtime -n claims create role deploy --verb=create --resource=configmaps
runtime -n claims create rolebinding deploy --role=deploy --serviceaccount=claims:deployer
aud=kubernetes.io/workload-identity
runtime -n claims create wif ci --issuer="$issuer" --service-account=deployer \
  --subject=system:serviceaccount:jobs:builder
runtime -n claims wait --for=condition=IssuerReady wif/ci --timeout=2m
runtime -n claims wait --for=condition=ServiceAccountFound wif/ci --timeout=2m
token=$(build -n jobs create token builder --audience="$aud" --duration=10m)
# A separate kubeconfig keeps the operator's client certificate out of the probe.
runtime config view --minify --flatten --raw -o json |
  jq '.users=[] | .contexts[0].context.user="probe"' > "$tmp/probe.json"
probe() { kubectl --kubeconfig="$tmp/probe.json" --token="$token" "$@"; }
probe auth whoami -o json
probe -n claims create configmap release --from-literal=revision=main
if probe -n claims get secrets; then exit 1; fi
runtime -n claims describe wif ci
```

Expect the deployer username and live UID, the federation extra `claims/ci`, the allowed create and a Forbidden secrets read. Check a successful audit event for the same username and extra. Within one minute describe must show the build subject once.

```bash
review() {
  jq -n --arg t "$token" --arg a "$1" \
    '{apiVersion:"authentication.k8s.io/v1",kind:"TokenReview",spec:{token:$t,audiences:[$a]}}' |
    runtime create -f - -o json | jq .status
}
review "$aud"
review isolated.invalid
token=$(build -n jobs create token other --audience="$aud")
if probe auth whoami; then exit 1; fi
runtime -n claims patch wif ci --type=merge -p '{"spec":{"subjects":[]}}'
```

Expect the first review to return the same identity and accepted audience. The unrelated review fails. The other build account receives 401 before the patch and succeeds after propagation. Record its UID, delete the runtime deployer and poll each API server directly with the same credential. From 60 seconds after deletion every attempt must fail. Recreate the account and check that any successful result has its new UID. Repeat with federation deletion and consent withdrawal.

## Automated acceptance runs

Implement the following named integration scenarios in `test/integration/auth` with the feature. Use ephemeral issuers, TLS fixtures and real etcd. Run from the checkout:

```bash
make test WHAT='./pkg/registry/authentication/... ./pkg/kubeapiserver/authenticator/... ./staging/src/k8s.io/kubectl/pkg/cmd/create'
make test-integration WHAT=./test/integration/auth GOFLAGS='-run TestWorkloadIdentityFederation'
```

| Scenario | Fixture and acceptance condition |
|---|---|
| Trusted branch and portable audience | Obtain fresh GitHub-shaped main and feature branch subjects. Only main deploys. Run the same audience request across 140 independent runtime configurations. Verify explicit unique audience isolation and both create aliases via client dry-run. |
| Central policy | Set up 100 product namespaces with a same-name account, distinct subject and live UID consent per team. Add an unconsenting namespace. Assert exact destination per subject. Duplicate one consent scope across two targets and expect denial. Delete/recreate both target and source separately; copied consent stays inactive. |
| Mapping and precedence | Issue two signed credentials for the same subject with different groups. Check authorization changes on the second request. Reject malformed mappings, reserved output and unapproved groups/keys. Exercise expiry, future times, invalid signature, unsupported audience, equal timestamps and operator-authenticated identity precedence. |
| Failure diagnostics and history | Serve approved safe HTTP errors, a withheld body and an invalid TLS chain, then remove the account. Inspect namespace-visible conditions, stage and size limits, restore health and send 21 distinct successes plus repeats across replicas. Expect exactly 20 distinct newest subjects and no rejected observations. Check fetch/verification metrics independently. |
| Capacity and lifecycle | Race creates and apply creates from multiple servers for the last slot. Only one new name succeeds. Delete one and retry. Confirm scoped admin/edit/view verbs, forbidden status edits, gate-off discovery and rejected tokens after downgrade, then re-enable against retained objects. |
| HA freshness | Pause watch delivery and interrupt baseline refresh on one replica while deleting a policy, consent or account on another. Check every replica individually through and beyond the 60-second bound, with TTL longer than the bound. |
| Performance | Add BenchmarkWorkloadIdentityFederation to the integration package. Drive equal-rate open-loop direct API reads at 1,000/s/server against native auth and federation with identical RBAC, TLS and audit settings. Include cold verification, fresh tokens for repeated subjects and exact-token hits. Record token mix, hardware, errors, achieved throughput and end-to-end p99 across repeated runs. Require ≤2 ms increase including fresh tokens and background refresh/status traffic. |

Run the benchmark using `go test ./test/integration/auth -run '^$' -bench BenchmarkWorkloadIdentityFederation -benchtime=60s` with the integration etcd harness available. Keep latency histograms for the matched workloads. A benchmark average alone cannot establish the p99 criterion.

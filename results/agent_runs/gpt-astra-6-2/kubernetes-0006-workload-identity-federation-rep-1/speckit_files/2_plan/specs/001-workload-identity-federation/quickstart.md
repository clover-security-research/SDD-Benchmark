# Validate the alpha implementation

Run after implementing the feature. Use the matching kubectl and API-server binaries, etcd, and two disposable clusters. The build cluster must publish its ServiceAccount issuer discovery and keys at an HTTPS address reachable by the runtime server. Configure the operator destination rule first if that address is private. Install the issuer CA through the federation spec if system roots do not trust it. Select the build admin context via BUILD and runtime admin context via RUNTIME. Set ISSUER to the exact build issuer URL.

For a local runtime control plane start with:

```sh
FEATURE_GATES=WorkloadIdentityFederation=true \
RUNTIME_CONFIG=authentication.k8s.io/v1alpha1=true hack/local-up-cluster.sh
```

## Enroll and deploy

As fixture administrator, prepare a build identity, a second unauthorized identity, and the runtime account and its permissions:

```sh
kubectl --context="$BUILD" create namespace ci
kubectl --context="$BUILD" -n ci create serviceaccount main
kubectl --context="$BUILD" -n ci create serviceaccount feature
kubectl --context="$RUNTIME" create namespace claims-api
kubectl --context="$RUNTIME" -n claims-api create serviceaccount deployer
kubectl --context="$RUNTIME" -n claims-api create role deploy --verb=create --resource=deployments.apps
kubectl --context="$RUNTIME" -n claims-api create rolebinding deploy --role=deploy --serviceaccount=claims-api:deployer
```

Using a runtime namespace-admin context TEAM, enroll the public-root issuer below. For a private CA, use --dry-run=client -o yaml, set spec.certificateAuthority to the PEM and apply that manifest. Prepare a temporary kubeconfig with only the runtime server and its CA. Set SERVER and RUNTIME_CA to those values.

```sh
kubectl --context="$TEAM" -n claims-api create wif main --issuer="$ISSUER" \
  --service-account=deployer --subject=system:serviceaccount:ci:main
TMP_CONFIG=$(mktemp)
trap 'rm -f "$TMP_CONFIG"' EXIT
kubectl --kubeconfig="$TMP_CONFIG" config set-cluster runtime --server="$SERVER" --certificate-authority="$RUNTIME_CA" --embed-certs=true
kubectl --kubeconfig="$TMP_CONFIG" config set-context test --cluster=runtime --namespace=claims-api
kubectl --kubeconfig="$TMP_CONFIG" config use-context test
mint() { kubectl --context="$BUILD" -n ci create token "$1" --audience="$2" --duration=10m; }
run_as() { kubectl --kubeconfig="$TMP_CONFIG" --token="$TOKEN" "$@"; }
TOKEN=$(mint main kubernetes.io/workload-identity)
run_as auth whoami -o json
run_as create deployment hello --image=registry.k8s.io/pause:3.10
TOKEN=$(mint feature kubernetes.io/workload-identity)
run_as auth whoami
TOKEN=$(mint main build-api-only)
run_as auth whoami
kubectl --context="$TEAM" -n claims-api describe wif main
```

The first whoami and deployment audit event must agree on the deployer UID, username and claims-api/main provenance. Both subsequent credentials must fail authentication. Within 60 seconds describe must show both conditions true and exactly one successful subject. Repeat with a CI issuer using exact signed main and feature branch subjects to validate the branch-specific deployment story.

## Regression and acceptance runs

Use the following commands for the planned package coverage. The integration cases need a real etcd and local TLS issuer fixtures. Use fake clocks only for deterministic unit boundary checks.

```sh
make test WHAT='./pkg/apis/authentication/... ./pkg/registry/authentication/... ./pkg/kubeapiserver/authenticator/...'
make test WHAT='./staging/src/k8s.io/kubectl/pkg/cmd/create ./staging/src/k8s.io/kubectl/pkg/describe ./staging/src/k8s.io/apiserver/pkg/storage/etcd3'
make test-integration WHAT='./test/integration/apiserver/oidc ./test/integration/auth'
```

| Scenario for the integration harness | Required observation |
|---|---|
| Central source in ci-system; enroll two destination namespaces for distinct signed subjects. Try both subjects against a third namespace with an account and RoleBinding only. Broaden the source and add overlapping grants. | Each subject receives only its consented identity; no unenrolled access. Overlap with two distinct targets fails closed. |
| Warm a valid credential at two servers sharing etcd and storage prefix. Delete policy, grant and account in separate trials, partition one watch and replay on both servers each second. Recreate account and reconcile manifests. | Last success precedes withdrawal +60s; a replacement can return only its current UID under current consent. Gate-off/downgrade gives no federation identity. |
| Test explicit review audiences, overlapping policies, an existing operator authenticator and two same-subject tokens with different group/extra claims. | Review returns authorized intersection or failure. Existing operator identity wins. Earlier failing candidate permits a later passing one. Approved group affects only its presenting token. Reserved outputs fail. |
| Rotate keys; fail discovery with HTTP and TLS errors; remove the SA independently. Drive 21 successful subjects, repeats and failures on multiple servers. | Unknown kid waits for trusted keys. Describe distinguishes all three diagnoses without logs. Safe bounded messages and a correctly merged top 20 appear within 60s under load. |
| Race creates against the last slot on two servers, then update and delete at capacity. Exercise status writes as admin, edit and view. | Exactly one create succeeds. Existing objects remain manageable. Tenant status mutations are denied. |
| Deploy with two independent runtime clusters using identical default-audience policies and fresh tokens. Repeat with a runtime-specific audience. | Only the server address changes in the shared-audience workflow. A token restricted to one audience fails on the other cluster when its policy requires a different audience. |
| Drive identical authorized requests at 1,000 requests/s per server using native and federated credentials in successive steady-state windows. Pre-mint tokens outside timed requests; exercise repeated tokens and fresh tokens per step for repeated subjects separately. | Record achieved rate, errors, request latency histograms, cache entries/hits and issuer fetches per replica. For each mix require federated p99 minus native p99 ≤2 ms at the target rate, with no unexpected authentication failures. |

Use the [interface contract](contracts/interfaces.md) for flag defaults, review semantics and metric names.

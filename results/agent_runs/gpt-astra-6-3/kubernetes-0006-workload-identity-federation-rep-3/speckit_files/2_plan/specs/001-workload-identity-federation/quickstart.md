# Alpha validation guide

Run after implementation from the repository root with the checkout Go toolchain and integration etcd prerequisites.

```sh
make test WHAT='./pkg/kubeapiserver/authenticator/... ./pkg/registry/authentication/... ./pkg/apis/authentication/...'
make test-integration WHAT=./test/integration/auth
```

Use disposable clusters with the new kubectl and kube-apiserver, synchronized clocks, metadata-level audit and operator access. Set `--feature-gates=WorkloadIdentityFederation=true` on every server. Check [controls](contracts/interfaces.md) and [state](data-model.md). Use a clean namespace and a private test repository matching the example.

```sh
kubectl api-resources --api-group=authentication.k8s.io
kubectl create namespace claims-api
kubectl -n claims-api create serviceaccount deployer
kubectl -n claims-api create role release --verb=get,list,create --resource=deployments.apps
kubectl -n claims-api create rolebinding release --role=release --serviceaccount=claims-api:deployer
kubectl -n claims-api create wif github-main --issuer github --service-account deployer \
  --subject repo:vantor/claims-api:ref:refs/heads/main
kubectl -n claims-api describe wif github-main
```

Expect both conditions True. Compare the long command with --dry-run=client -o yaml to the contract manifest. Give CI only the public server URL and CA file. From main and a feature branch request fresh GitHub Actions ID tokens with audience kubernetes.io/workload-identity. With shell tracing disabled, supply each as TOKEN in an isolated runner without other credentials.

```sh
jobctl() {
  kubectl --kubeconfig=/dev/null --server="$SERVER" --certificate-authority="$CA" \
    --token="$TOKEN" -n claims-api "$@"
}
jobctl auth whoami -o json
jobctl create deployment smoke --image=registry.k8s.io/pause:3.10
jobctl get secrets
```

Main identifies claims-api/deployer with federation attribution, creates the deployment and receives 403 on secrets. The feature branch gets 401 throughout. Check the operator's describe output and audit events against whoami. Repeat on a second clean cluster changing only destination configuration.

## Acceptance matrix

- Use the integration issuer fixture to compare explicit matching and incompatible TokenReviews, native precedence, duplicate timestamps, invalid earlier candidates, changed claims, expired and incorrectly signed tokens. Check all four result counters and cache gauge at /metrics. No failed subject enters history. Exercise 21 successes and repeat an older subject.
- With a still-valid accepted token run `kubectl -n claims-api delete wif github-main` as operator. Poll jobctl auth whoami against each server every second. Require 401 everywhere within 60 seconds. Restore and establish success before repeating with account deletion, approval withdrawal and interrupted watches during sync. Recreated accounts must show a new UID. Disable and downgrade with stored grants and verify absent discovery and denied access.
- Create a grant in ci-system referencing claims-api/deployer. Confirm denial with only the binding. Read grant UID and generation and account UID using kubectl get -o yaml. Create the approval below in claims-api after substituting actual values. Repeat with distinct subjects in another namespace and leave a third unapproved.

```yaml
apiVersion: authentication.k8s.io/v1alpha1
kind: WorkloadIdentityFederationApproval
metadata:
  name: allow-release
  namespace: claims-api
spec:
  sourceRef:
    namespace: ci-system
    name: github-main
    uid: SOURCE_UID
    generation: 1
  serviceAccountRef:
    name: deployer
    uid: TARGET_UID
```

- With the integration fixture issue two build subjects against empty subjects. Both must resolve to the runtime account. Require a release claim and operator-approved oidc: group on a separate grant. Verify group access, missing-claim denial and rejection of unapproved outputs.
- Stage a 502 HTML discovery response, wrong CA and missing account separately. Diagnose each via describe alone, restore readiness and compare every sampled audit identity with the winning grant. Verify a denied redirect produces zero destination contacts.
- Race 51 unique creates across instances at the default limit. Expect 50 objects, an actionable limit error and successful edits. Verify admin, edit, view and status permissions independently.
- Raise the limit to 150 for 100 team grants. Replay each job against intended and unapproved destinations. Require zero wrong identities. Run the same main workflow across 140 equivalent clusters with only destination changes and record all results.
- Against each server drive identical deployment GET traffic for 15 minutes at 1,000 requests/s with native credentials and again with distinct freshly signed fixture tokens. Pre-generate outside the measured interval with adequate validity. Keep hardware, concurrency and audit settings fixed. Record errors, achieved throughput and client p99 per run. Require no unexpected errors and at most 2 ms added p99 per server.

Destroy disposable clusters and discard temporary credentials after testing.

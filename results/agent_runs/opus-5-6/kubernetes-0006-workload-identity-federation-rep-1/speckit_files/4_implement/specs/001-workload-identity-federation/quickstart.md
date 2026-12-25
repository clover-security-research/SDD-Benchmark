# Quickstart: validating Workload Identity Federation

Checks that the feature works end to end. Formats are in [contracts/](./contracts/).

## Automated checks

```bash
make test WHAT="./pkg/apis/authentication/... ./pkg/registry/authentication/... ./plugin/pkg/auth/authenticator/token/workloadidentity/..."
make test WHAT="./pkg/kubeapiserver/... ./plugin/pkg/auth/authorizer/rbac/bootstrappolicy"
make test WHAT="./staging/src/k8s.io/kubectl/pkg/cmd/create ./staging/src/k8s.io/kubectl/pkg/describe"
make test-integration WHAT=./test/integration/apiserver/workloadidentity
make test-integration WHAT=./test/integration/apiserver/oidc   # unchanged behaviour of the existing plugin
go test -run='^$' -bench=. ./plugin/pkg/auth/authenticator/token/workloadidentity
make verify
```

The benchmark must show a p99 of 2 ms or less at 1,000 requests per second with fresh tokens (SC-004).

## Manual check

**Prerequisites**: a cluster with the flags in [operator-config.md](./contracts/operator-config.md), `clusterAudience` set to its external URL, internet access without an HTTP proxy, and a GitHub repository.

1. As a user with only `admin` in `demo`:

   ```bash
   kubectl -n demo create serviceaccount deployer
   kubectl -n demo create rolebinding deployer --clusterrole=edit --serviceaccount=demo:deployer
   kubectl -n demo create workloadidentityfederation github-main --issuer=github \
     --service-account=deployer --subject='repo:ORG/REPO:ref:refs/heads/main'
   kubectl -n demo describe wif github-main
   ```

   Expected: `IssuerReady` and `ServiceAccountFound` are `True`, and the audience is `<clusterAudience>/demo/github-main`.

2. In a workflow on `main` with `id-token: write`, request a token for that audience, then run `kubectl auth whoami --token="$TOKEN"`.

   Expected: `system:serviceaccount:demo:deployer`, with `authentication.k8s.io/federation` set to `demo/github-main`.

3. Run the same step on another branch. Expected: `401`.
4. Delete the federation while the first token is unexpired. Expected: `401` within 60 seconds.

## Scenarios the integration tests must cover

| Story | Scenario | Expected |
|---|---|---|
| 1 | Valid token accepted, then one with the same claims and a forged signature | `401` |
| 1 | Shared issuer with `*`, `repo:*`, `repo:org*` | `422` with an example |
| 2 | Federation or ServiceAccount deleted, opt-in or operator permission removed | `401` within 60 seconds, on two API servers |
| 2 | Watch stalled, then the ServiceAccount deleted | Still `401` within 60 seconds |
| 2 | ServiceAccount recreated | Works, with the new UID |
| 2 | Cached token passes `exp` plus 60 seconds | `401` |
| 3 | Login page, wrong URL, untrusted certificate, unreachable host, host not allowed, missing ServiceAccount | Six distinguishable statuses, none containing a marker string planted in the response |
| 4 | `kube-system` ServiceAccount without opt-in | `401`; same status as a missing one |
| 5 | Redirect, key URL, or DNS change leading to a private address | No connection made |
| 5 | Allowed host resolves to loopback or a metadata address | No connection made |
| 5 | The cluster's own issuer | `422` |
| 6 | Mapping yields a permitted, an unpermitted and a `system:masters` group | Only the first is added |
| 7 | Token for cluster A sent to cluster B | `401` |
| All | Gate off | API absent, tokens refused, `test/integration/apiserver/oidc` unchanged |

Test issuers listen on loopback, which the fetcher always refuses. Tests replace the address policy through a test-only hook, as `SetServiceResolverForTests` does; there is no flag for it. The address policy itself is covered by unit tests without the hook.

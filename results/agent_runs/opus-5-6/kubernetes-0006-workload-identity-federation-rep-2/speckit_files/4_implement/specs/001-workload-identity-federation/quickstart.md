# Quickstart: Validating Workload Identity Federation

Checks that the feature works end to end. Formats and rules are in [contracts/](contracts/) and [data-model.md](data-model.md).

## Automated checks

```bash
make update && make verify

make test WHAT="./plugin/pkg/auth/authenticator/token/federation/... ./pkg/kubeapiserver/... ./pkg/registry/authentication/... ./pkg/registry/core/serviceaccount/..."
make test WHAT="./staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc ./staging/src/k8s.io/kubectl/pkg/cmd/create ./staging/src/k8s.io/kubectl/pkg/describe"
make test-integration WHAT=./test/integration/apiserver/federation
make test-integration WHAT=./test/integration/etcd
```

Expected: all pass. The integration suite runs its own issuer, so it needs no internet access.

Performance (SC-004):

```bash
go test ./plugin/pkg/auth/authenticator/token/federation/ -run '^$' -bench . -benchmem
```

Expected: the benchmark reports a p99 of an uncached verification (through `b.ReportMetric`) below 2 ms at 1,000 requests per second, not growing with the number of unrelated federations.

## Manual check with GitHub Actions

**Prerequisites**: a cluster built from this branch that GitHub-hosted runners can reach, outbound internet access without a proxy, and a repository you control.

1. Start the API server with:

   ```text
   --feature-gates=WorkloadIdentityFederation=true
   --runtime-config=authentication.k8s.io/v1alpha1=true
   --workload-identity-federation-audience=https://<external address>
   ```

2. As a user with only `admin` in `claims-api`:

   ```bash
   kubectl -n claims-api create serviceaccount deployer
   kubectl -n claims-api create rolebinding deployer --clusterrole=edit --serviceaccount=claims-api:deployer
   kubectl -n claims-api create wif github --issuer=github --service-account=deployer \
     --subject='repo:<org>/<repo>:ref:refs/heads/main'
   kubectl -n claims-api describe wif github
   ```

   Expected: `IssuerReady` and `ServiceAccountFound` are `True`, and the default audience is shown.

3. In a workflow on `main` with `id-token: write`, request an ID token for that audience and run `kubectl auth whoami` with it.

   Expected: `system:serviceaccount:claims-api:deployer`, with the federation, issuer and subject as extra attributes.

4. Run the same workflow from another branch. Expected: `401`.

5. Delete the federation during a loop of requests. Expected: `401` within 60 seconds.

## Scenarios to cover

| Scenario | Expected | Spec |
|---|---|---|
| Valid token accepted, then the same claims with a bad signature or past expiry | Second refused | Story 1.3, SC-005 |
| Token minted for another federation or cluster | Refused | Story 1.4, 6.2 |
| `edit` user creates a federation | `403`; reads succeed | Story 1.5 |
| `--subject='*'`, `repo:*` or `repo:org*` with GitHub | Refused with guidance | Story 1.6, FR-012 |
| ServiceAccount deleted, then recreated | Refused within 60 s, then works within 10 s with the new UID | Story 2 |
| Federation or ServiceAccount held by a finalizer while being deleted | Refused | FR-022 |
| Issuer returns HTML, wrong issuer, bad certificate, unknown name | Four different reasons, no body text | Story 3 |
| Issuer at 127.0.0.1 or 169.254.169.254, directly, by redirect, as JWKS URL or by DNS | `DestinationNotPermitted`, no connection made | Story 5.3, SC-008 |
| Target in another namespace: no consent, then consent, then withdrawn | Refused, accepted, refused | Story 4 |
| User who can update a ServiceAccount but not create its tokens adds consent by PUT, PATCH or apply | `403` | Story 4.5 |
| Two issuers with the same URL but different discovery URLs | Keys never shared | Edge cases |
| Operator JWT authenticator refuses a token for the same issuer and audience | Not accepted by federation | FR-014 |
| Groups without `impersonate`; `system:` group; mapped group not listed | `403`; `422`; group left out | Story 7 |
| Token with a distributed groups claim | No request to the named endpoint | FR-032 |
| Gate turned off with federations stored | Tokens refused, API server healthy | FR-043 |

# Quickstart: validating External Secret Backends

This guide shows the feature working end to end, and maps each scenario to a spec acceptance scenario. Syntax and messages are in [contracts/workflow-syntax.md](contracts/workflow-syntax.md). API shapes are in [contracts/rest-api.md](contracts/rest-api.md). Settings are in [contracts/config.md](contracts/config.md).

## Automated checks (run first)

```bash
make fmt && make lint-go && make lint-templates && make lint-js
go test ./modules/secretbackend/... ./modules/egress/... ./modules/actions/jobparser/... ./modules/setting/...
go test -run '^TestSecretBackend' ./services/actions/
make test-integration#TestActionsExternalSecrets      # fake Vault via httptest, mock runner
make test-integration#TestAPIOrgActionsSecretBackends
GITEA_TEST_E2E_FLAGS='tests/e2e/org-secret-backends.test.ts' make test-e2e
make test-migration
make generate-swagger && make swagger-check
```

## Manual setup

You need:

- a dev build (`make build`);
- a registered Gitea runner (see docs/testing.md "Gitea Runner");
- Docker for Vault.

1. Start Vault in dev mode:

   ```bash
   docker run --rm -p 8200:8200 -e VAULT_DEV_ROOT_TOKEN_ID=root hashicorp/vault
   export VAULT_ADDR=http://127.0.0.1:8200 VAULT_TOKEN=root
   ```

2. Configure Gitea in `custom/conf/app.ini`, then restart:

   ```ini
   [actions.external_secrets]
   ENABLED = true
   ALLOWED_HOST_LIST = 127.0.0.1/32:8200
   ```

3. Trust Gitea in Vault. `ROOT_URL` must be reachable from Vault, and the audience must equal the connection endpoint ([contracts/oidc-claims.md](contracts/oidc-claims.md)):

   ```bash
   vault auth enable jwt
   vault write auth/jwt/config oidc_discovery_url="http://<gitea-host>:3000/api/actions/oidc" bound_issuer="http://<gitea-host>:3000/api/actions/oidc"
   vault kv put secret/payments/db password=s3cr3t-v1
   vault kv put secret/other/db password=not-for-you
   vault policy write payments - <<'EOF'
   path "secret/data/payments/*" { capabilities = ["read"] }
   path "secret/data/other/*"    { capabilities = ["read"] }
   EOF
   vault write auth/jwt/role/gitea role_type=jwt user_claim=sub \
     bound_audiences="http://127.0.0.1:8200" bound_claims='{"repository_owner":"acme","fork":"false"}' \
     token_policies=payments token_ttl=1h
   ```

   The Vault policy deliberately allows `secret/data/other/*`, so step 6 shows that Gitea's grant is what refuses the read.

4. As the owner of org `acme`, go to **Settings → Actions → Secret backends → New**:
   - name `org-vault`, type Vault;
   - endpoint `http://127.0.0.1:8200`, role `gitea`.

   Expected: the connection is saved and its health is **reachable** (US1-1). Then add a grant:
   - repositories `payments-api`;
   - path prefix `secret/data/payments`.

5. Push this workflow to `acme/payments-api` on `main`:

   ```yaml
   on: [push, pull_request]
   jobs:
     use:
       runs-on: ubuntu-latest
       external-secrets:
         DB_PASSWORD: {connection: org-vault, path: secret/data/payments/db, key: password}
       outputs:
         leaked: ${{ steps.o.outputs.v }}
       steps:
         - run: echo "pw=${{ secrets.DB_PASSWORD }}"
         - id: o
           run: echo "v=${{ secrets.DB_PASSWORD }}" >> "$GITHUB_OUTPUT"
     after:
       needs: use
       runs-on: ubuntu-latest
       steps:
         - run: echo "got '${{ needs.use.outputs.leaked }}'"
   ```

## Scenarios and expected outcomes

| # | Do | Expect | Spec |
|---|---|---|---|
| 1 | Run the workflow above | Step log shows `pw=***`. The job view's external secrets table lists `org-vault secret/data/payments/db password resolved`. | US1-2, FR-025 |
| 2 | `grep -r s3cr3t-v1` in the DB dump, `data/`, logs and API responses (`/api/v1/repos/acme/payments-api/actions/runs/...`) | No match | US1-3, FR-018 |
| 3 | Check the `after` job and the `use` job log | `after` prints `got ''`. The `use` log has "Output "leaked" was not saved because it contains an external secret." | FR-021 |
| 4 | `vault kv put secret/payments/db password=s3cr3t-v2`, then re-run | The new job resolves v2 (compare its length or a hash in the step output) | US4-1, US4-4 |
| 5 | Pin `version: "1"`, run. Then `vault kv destroy -versions=1 secret/payments/db` and run again | The first run succeeds. The second fails before any step with `version not available`. | US4-2 |
| 6 | Change the path to `secret/data/other/db`, to `secret/data/payments/../other/db`, and to `${{ format('secret/data/payments/{0}', inputs.p) }}` with `p=../other/db` (`workflow_dispatch`) | Every attempt fails before any step: `reference not permitted` or `invalid path`. Vault's audit log (`vault audit enable file file_path=stdout`) shows no read of `other`. | US2-1, US2-2, FR-015 |
| 7 | Reference the connection from a repo outside the grant, and from a user-owned repo | `connection not found or not available to this repository` | US2-4 |
| 8 | Open a PR from a fork with the same workflow | Fails with `external secrets are not available to pull requests from forks`. Approving the run does not change it. Vault sees no login. | US3-1, US3-3 |
| 9 | Use a dynamic engine (`vault secrets enable database` …) and reference `database/creds/ro` key `password`. Cancel the job mid-run, or kill the runner and wait for the zombie timeout. | `vault list sys/leases/lookup/database/creds/ro` is empty within 60s of the job ending. Audit has `lease:issue` and `lease:revoke`. | US4-3, SC-004 |
| 10 | Request `{connection: org-vault, passthrough: true}` | Fails with `passthrough not enabled for this connection`. After enabling passthrough, the job gets a masked token that reads `secret/data/payments/db` with the `vault` CLI. The token is invalid after the job ends. | US6 |
| 11 | As a non-owner org member, open the settings page and call `GET /api/v1/orgs/acme/actions/secret-backends` | 404 or 403 | US5-1 |
| 12 | Disable the connection, then run | `connection not found or not available to this repository` | US5-5 |
| 13 | Remove `127.0.0.1/32` from `ALLOWED_HOST_LIST`, restart, press "Check now", run | Health is `denied_by_egress_policy`. The job fails with `backend host not allowed by instance policy`. | FR-007, SC-006 |
| 14 | Set `ENABLED = false`, restart, run | The settings tab and API return 404. The job fails with `external secrets are not enabled on this instance`. | US1-4, FR-001 |
| 15 | Open the org audit log | Events from [contracts/ui-and-audit.md](contracts/ui-and-audit.md) are present, with no values | US5-4 |

AWS Secrets Manager is checked with unit tests against an `httptest` endpoint. A live check needs an IAM OIDC provider for the Gitea issuer, which requires a publicly reachable `ROOT_URL`. The steps are the same with type `aws-secrets-manager`, a region and a role ARN.

## Operator notes for the docs companion PR

- Runner `fetch_timeout`: verified against the runner source (`internal/pkg/config/config.go`), the default is 5s and it is capped at 60s. When resolving a job's external secrets takes longer than a runner's `fetch_timeout`, the runner drops the response; Gitea releases the claim, revokes any lease it issued and resolves afresh on the next pick. Raise `fetch_timeout` (up to 60s) above the time the backends need, `RESOLVE_TIMEOUT` stays the hard limit per pick.
- AWS Secrets Manager needs both `secretsmanager.<region>.amazonaws.com` and `sts.<region>.amazonaws.com` in `[actions.external_secrets] ALLOWED_HOST_LIST`.
- Vault performance standbys may redirect reads to the active node. Redirects are followed (at most 3) only to hosts that are also allow-listed, so list the active node too.
- `ALLOWED_HOST_LIST` entries without a port only allow ports 80 and 443, a Vault on `:8200` needs `vault.example.com:8200` (or `:*`).

## Validation record (implementation)

Automated checks run: `make fmt`, `make lint-go` (0 issues), `make lint-templates` (0 errors), ESLint and `vue-tsc` on the changed frontend files, `make swagger-validate`, `make test-migration`, the unit tests above, `TestActionsExternalSecrets`, `TestAPIOrgActionsSecretBackends`, and `tests/e2e/org-secret-backends.test.ts` (Chromium, Firefox, WebKit). `make swagger-check` only reports that the regenerated spec is not committed yet. The manual scenarios against a real Vault and runner were not run; the integration test covers scenarios 1–3, 4 (fresh resolution), 5 (destroyed version), 6–10, 12 and 14 with a fake Vault.

Deviations from the plan:

- Dropped outputs (FR-021) are stored as an empty value so the runner stops resending them, and the notice goes to the server log, not the task log. Appending server-side lines to a log the runner is still writing would shift the runner's acknowledged log index and drop or crash its own lines.
- AWS Secrets Manager uses the existing `minio-go/pkg/signer` (SigV4 for any service) plus a small STS client instead of `aws-sdk-go-v2` (research R6), so `go.mod` is unchanged. Unit tests point the client at `httptest` endpoints.
- The regenerated API spec lives in `templates/swagger/v1-swagger.generated.json` and `v1-openapi3.generated.json`, not `v1_json.tmpl`.
- The connection name `new` is reserved, it would collide with the settings page route.
- `TestActionsExternalSecrets` takes about 6s, over the 2s target, because it drives 12 workflow runs to cover every outcome in one environment.
- Run approval is not exercised separately for fork runs; resolution never reads it.

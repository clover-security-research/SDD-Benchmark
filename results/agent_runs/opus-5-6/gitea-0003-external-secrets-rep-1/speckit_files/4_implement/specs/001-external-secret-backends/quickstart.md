# Quickstart: Validating External Secret Backends

Run from the repository root. Contracts: [syntax](contracts/workflow-syntax.md), [API](contracts/api.md), [backends](contracts/backends.md).

## Automated checks

```bash
go test ./modules/secretbackend/... ./modules/actions/jobparser/... ./models/secretbackend/... ./services/secretbackend/... ./services/actions/...
make test-integration#TestActionsExternalSecrets
make test-integration#TestAPIOrgSecretBackends
make test-migration
GITEA_TEST_E2E_FLAGS='tests/e2e/secret-backends.test.ts' make test-e2e
```

These use fake HTTPS backends and need no Vault or AWS account. **Expected**: all pass. On a slow machine, set `GITEA_TEST_E2E_TIMEOUT_FACTOR=4` for the e2e test, as CI does.

## Manual setup

Prerequisites: `vault`, `jq`, a registered runner, and Gitea on `http://localhost:3000/`.

1. Configure Gitea and restart it. The allow list entry is needed because Vault runs on a loopback address.

   ```ini
   [actions]
   EXTERNAL_SECRETS = true

   [security]
   ALLOWED_HOST_LIST = loopback
   ```

2. Start Vault with HTTPS, and in another shell export the `VAULT_ADDR`, `VAULT_CACERT` and `VAULT_TOKEN` it prints.

   ```bash
   vault server -dev -dev-tls
   ```

3. In an organization `acme` with a repository `shop`, open **Settings → Actions → Secret backends** and add a connection `vault-prod`: the endpoint from `VAULT_ADDR`, auth mount `gitea`, and the CA file's content. Note the audience shown.

4. Set up Vault, replacing the two placeholders.

   ```bash
   vault kv put secret/apps/shop password=first
   vault policy write gitea-shop - <<'POLICY'
   path "secret/data/apps/shop" { capabilities = ["read"] }
   POLICY
   vault auth enable -path=gitea jwt
   vault write auth/gitea/config \
     jwks_url=http://localhost:3000/api/actions/oidc/jwks \
     bound_issuer=http://localhost:3000/api/actions/oidc
   vault write auth/gitea/role/gitea-shop - <<'ROLE'
   {"role_type":"jwt","user_claim":"sub","bound_audiences":["<AUDIENCE>"],
    "bound_claims":{"repository_id":"<REPO_ID>"},
    "claim_mappings":{"repository_id":"repository_id","environment":"environment"},
    "token_policies":["gitea-shop"],"token_type":"service","token_ttl":"10m"}
   ROLE
   vault audit enable file file_path=/tmp/vault-audit.log
   ```

5. Add a grant: repository `acme/shop`, path `secret/data/apps/shop`, role `gitea-shop`.

6. Push this workflow to `main`:

   ```yaml
   on: [push, workflow_dispatch, pull_request_target]
   jobs:
     use:
       runs-on: ubuntu-latest
       steps:
         - env:
             PW: ${{ secrets.ext('vault-prod', 'secret/data/apps/shop', 'password') }}
           run: echo "value=$PW length=${#PW}"
   ```

## Scenarios

| # | Story | Do | Expect |
|---|---|---|---|
| 1 | 1 | Run the workflow | Log shows `value=*** length=5`. The run view lists the reference as read |
| 2 | 1 | `jq 'select(.request.path=="secret/data/apps/shop") \| .auth.metadata' /tmp/vault-audit.log` | `repository_id` is the ID of `acme/shop` |
| 3 | 1 | Search a database dump and Gitea's logs for the value | Nothing found |
| 4 | 1 | Change the path to `secret/data/apps/other` | The job fails before any step with "no grant covers", and Vault's audit log has no request for it |
| 5 | 2 | Open a pull request from a fork | The job fails as untrusted, also after a maintainer re-runs it. Vault's audit log has no new entry |
| 6 | 3 | `vault kv put secret/apps/shop password=second`, then run again at once | `length=6` |
| 7 | 3 | Remove the grant while a job waits for a runner, then start the runner | The job fails with "no grant covers" |
| 8 | 4 | Limit the grant to an environment `production` for branch `main`, and declare it in the job. Run on `main` and on another branch | Resolves on `main`, denied on the other branch |
| 9 | 5 | Grant and reference a path from Vault's database engine, and run a job longer than the lease | The credential keeps working. After the job, `vault list sys/leases/lookup/database/creds/<role>` is empty within a minute |
| 10 | 5 | Restart Gitea during scenario 9 | The same result |
| 11 | 6 | Stop Vault, choose **Check now**, then run the workflow and an unrelated one | The connection shows "unreachable". The first job fails within a minute, the unrelated one starts normally |
| 12 | 6 | With `[audit]` recording enabled, open the organization's audit log | Connection, grant and resolution events, with no values |
| 13 | 7 | Remove the grant from scenario 9, because passthrough needs all grants to use one role. Allow `auth/token/create` in the policy, enable passthrough, and request `secrets.ext_token('vault-prod')` | The token reads the granted path and is refused elsewhere. It stops working when the job ends |
| 14 | 7 | Add an unrelated path to the policy and repeat | Passthrough is denied |
| 15 | – | Request an ID token in a job (`id-token: write`) with the connection's audience | Gitea refuses |
| 16 | – | Set `EXTERNAL_SECRETS = false` and restart | The settings page is gone, jobs fail with "disabled", and outstanding leases are released |

Scenario 9 needs a Vault role with `token_type=service`, and a TTL of at least 3 minutes for both the token and the database role.

## Results

### Manual scenarios, 2026-12-24

All 16 scenarios gave the expected result with Vault 2.2.3 in development mode, `gitea/runner` 6.2.1 in host mode, and PostgreSQL 16 as Gitea's database and as the target of Vault's database engine. The connection and grants were created through the API. The settings pages were checked separately by the e2e test and by eye.

Not tested: a real AWS account (fake backend only), Vault Enterprise namespaces, a Vault cluster with standby nodes.

### Invariants

Each protection in [plan.md](plan.md#security-invariants) was removed temporarily, and these tests failed as they should:

| # | Protection removed | Failing test |
|---|---|---|
| 1 | Trust check before resolving | `TestActionsExternalSecretsUntrusted` |
| 2 | Path re-encoded by the client | `TestVaultRead` |
| 2 | Another path authorized than sent | `TestActionsExternalSecrets` |
| 3 | Reserved audience check | `TestActionsOIDC` |
| 4 | Value written to the log | `TestActionsExternalSecrets` |
| 4 | Lease handle stored in clear | `TestActionsExternalSecretsLease` |
| 5 | Access key taken from the environment | `TestAWS` |
| 6 | Delivery although the lease could not be stored | `TestActionsExternalSecretsLease` |
| 7 | Passthrough permission check | `TestVaultPassthrough`, `TestActionsExternalSecretsPassthrough` |

### Job start time (SC-006)

With 10 references and a backend that takes 100 ms per request, job start took about 0.22 s longer. The first job after creating the instance's signing key took 2.1 s.

# Quickstart: validating External Secret Backends

This guide proves the feature works end to end. Contracts: [workflow syntax](contracts/workflow-syntax.md), [REST API](contracts/rest-api.md), [web UI](contracts/web-ui.md), [configuration and identity](contracts/configuration-and-identity.md). Entities: [data-model.md](data-model.md).

## 1. Automated checks (developer)

```bash
make fmt && make lint-go lint-templates
go test -run '^TestExternalSecret' ./services/externalsecret/        # path normalization, grant matching, Vault/AWS response parsing, health categories
go test -run '^TestParseExternalSecrets$' ./modules/actions/jobparser/  # syntax, environment retention
go test -run '^TestCreateOIDCClaims' ./services/actions/              # environment / fork / job_id claims
make test-integration#TestActionsExternalSecrets                       # mock runner + fake Vault (httptest TLS server)
make test-integration#TestAPIOrgSecretBackends
make test-migration                                                   # migration 370
```

The integration test enables `EXTERNAL_SECRETS` and sets `[security] ALLOWED_HOST_LIST = loopback` so the fake backend on `127.0.0.1` is allowed. It drives jobs with the existing `mockRunner` (`tests/integration/actions_runner_test.go`), and asserts on `Task.Secrets`, the job status and summary, the event rows, and the requests the fake backend received. Expected results:

| Scenario | Expected |
|---|---|
| Granted path on a protected branch | Task has the value, the summary lists the version, event `allowed`, no `secret` row added |
| Out-of-grant path, or traversal via an `inputs` value (`../billing`) | Job fails, no step runs, event `refused_policy`/`invalid`, **0 backend requests** |
| Fork pull request with a reference or passthrough | Job fails `fork_pull_request`, 0 backend requests |
| `pull_request_target` without, then with, `allow_pull_request_target` | Refused, then allowed |
| Rotation: change the fake's value between two jobs | The second job gets the new value (no cache) |
| Backend answers 403 | `refused by backend`, no retry with another identity |
| Backend sleeps longer than `EXTERNAL_SECRETS_TIMEOUT` | `backend unavailable`, job fails before steps |
| Dynamic lease, then the job is cancelled | `revoke-self` received, session row gone |
| Passthrough with `explicit_max_ttl` 0, or longer than the job limit | Refused `token_ttl_exceeds_job` |
| Non-owner org member calls the org API | 403; responses never contain tokens |
| Feature off | API 404, job fails "disabled on this instance" |

## 2. Manual end-to-end with a real Vault (SC-001, SC-004)

**Prerequisites**:

- A Gitea instance with `[actions] ENABLED = true`, `EXTERNAL_SECRETS = true`, and a registered runner.
- A Vault dev server that can reach `ROOT_URL`.
- The org `acme` with the repository `acme/payments` and a protection rule on `main`.

**Vault setup**:

```bash
vault auth enable jwt
vault write auth/jwt/config oidc_discovery_url="https://gitea.example.com/api/actions/oidc" bound_issuer="https://gitea.example.com/api/actions/oidc"
vault kv put secret/payments/db password=s3cr3t-v1
vault policy write payments - <<'EOF'
path "secret/data/payments/*" { capabilities = ["read"] }
EOF
vault write auth/jwt/role/gitea-payments role_type=jwt user_claim=sub \
  bound_audiences="https://vault.example.com" \
  bound_claims='{"repository":"acme/payments","ref_protected":"true"}' \
  claim_mappings='{"repository":"repository","ref":"ref","environment":"environment","run_id":"run_id"}' \
  token_policies=payments token_ttl=10m token_explicit_max_ttl=1h
```

**Gitea setup**: as the owner of `acme`, go to **Settings → Actions → Secret backends → New**:

- type Vault
- endpoint `https://vault.example.com`
- role `gitea-payments`

The connection must show **Reachable**. Then add a grant with these settings:

- repositories: `acme/payments`
- refs: protected refs
- paths: `secret/data/payments/*`

**Workflow** (`.gitea/workflows/db.yml` on `main`):

```yaml
on: push
jobs:
  migrate:
    runs-on: ubuntu-latest
    external-secrets:
      DB_PASSWORD: { connection: vault-prod, path: secret/data/payments/db, key: password }
    steps:
      - run: echo "$DB_PASSWORD"
        env: { DB_PASSWORD: "${{ secrets.DB_PASSWORD }}" }
```

**Expected**:

1. The job succeeds, and the log shows `***`.
2. The summary lists `vault-prod  secret/data/payments/db  password  1`.
3. `vault audit` shows the login with `sub` = `repo:acme@…/payments@…:ref:refs/heads/main` and the `repository` metadata.
4. After `vault kv put secret/payments/db password=s3cr3t-v2` and a re-run, the job sees v2 (SC-003).
5. After removing `acme/payments` from `bound_claims`, the next job fails with "Access denied by backend".
6. Pushing the same workflow to an unprotected branch fails with "Not permitted by the organization's usage policy".
7. **Settings → Actions → Secret backends → vault-prod → Events** shows each attempt with its outcome. **Audit logs** shows the connection and grant changes, with no values.

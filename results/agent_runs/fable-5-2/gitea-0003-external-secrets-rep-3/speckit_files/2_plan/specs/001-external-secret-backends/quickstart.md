# Quickstart: Validating External Secret Backends

How to prove the feature works. Interfaces are described in [contracts/](contracts/), tables in
[data-model.md](data-model.md).

## Prerequisites

- A build of this branch (`make build`) and a registered Actions runner.
- An organization `acme` with repositories `acme/billing` and `acme/web`, and a user who owns it.
- A Vault dev server reachable over HTTPS (for example `vault server -dev-tls`).

## Automated checks

```bash
# pure logic: reference parsing, path validation, grant matching, backend clients against httptest servers
go test ./modules/actions/jobparser/ ./modules/secretbackend/...

# models and services: connections, policies, authorization order, lease bookkeeping
go test ./models/secret/ ./services/secrets/ ./services/actions/

# end to end against a fake backend: runner fetches a task and receives (or is refused) secrets
make test-integration#TestActionsExternalSecrets
make test-integration#TestAPIOrgSecretBackends

# schema
make test-migration
```

The integration tests use a TLS `httptest` server standing in for the backend, with its address
added to `[security] ALLOWED_HOST_LIST` and its certificate as the connection's CA.

Expected: all pass; lint is clean with `make lint-go`, `make lint-templates`, `make swagger-check`.

## Manual scenario with Vault

### 1. Enable

```ini
[actions]
EXTERNAL_SECRETS_ENABLED = true

[security]
ALLOWED_HOST_LIST = loopback   ; only because the dev Vault listens on 127.0.0.1
```

Before enabling, confirm `/org/acme/settings/actions/secret-backends` and
`GET /api/v1/orgs/acme/actions/secret-backends` both return 404.

### 2. Prepare Vault

```bash
vault kv put secret/acme/billing/db password=s3cr3t-one
vault kv put secret/acme/web/db password=web-secret

vault auth enable jwt
vault write auth/jwt/config \
  oidc_discovery_url="https://gitea.example.com/api/actions/oidc" \
  bound_issuer="https://gitea.example.com/api/actions/oidc"

# one policy for all repositories of the organization, scoped by the repository claim
ACCESSOR=$(vault auth list -format=json | jq -r '."jwt/".accessor')
vault policy write gitea-actions - <<EOF
path "secret/data/{{identity.entity.aliases.${ACCESSOR}.metadata.repository}}/*" {
  capabilities = ["read"]
}
EOF

vault write auth/jwt/role/gitea-actions role_type=jwt user_claim=sub \
  bound_audiences="https://vault.example.com" \
  bound_claims='{"repository_owner_id":"<acme id>"}' \
  claim_mappings='{"repository":"repository"}' \
  token_policies=gitea-actions token_ttl=5m
```

`metadata.repository` is the full name (`acme/billing`), which is why the secrets above live under
`secret/acme/<repository>/`.

### 3. Connect and grant

Create connection `vault-prod` (type Vault, the endpoint, audience `https://vault.example.com`,
role `gitea-actions`, the dev server's CA) in the organization's settings or with
`POST /api/v1/orgs/acme/actions/secret-backends`. Then set the policy: selected repositories,
`billing` → `secret/acme/billing/`.

Expected: the list shows the connection with health `ok` and a check time; no page or API response
contains a credential.

### 4. Run workflows and check outcomes

Add to `acme/billing`:

```yaml
on: [push, workflow_dispatch]
jobs:
  use:
    runs-on: ubuntu-latest
    external-secrets:
      DB_PASSWORD: { connection: vault-prod, path: secret/acme/billing/db, key: password }
    steps:
      - run: echo "$DB_PASSWORD" && test -n "$DB_PASSWORD"
        env:
          DB_PASSWORD: ${{ secrets.DB_PASSWORD }}
```

| # | Action | Expected |
|---|--------|----------|
| 1 | Push | Job succeeds; log shows `***`; job view lists `DB_PASSWORD` as resolved; Vault's audit log shows the read under an entity for `acme/billing` |
| 2 | Search Gitea's database, logs and the job view for `s3cr3t-one` | Not found |
| 3 | `vault kv put secret/acme/billing/db password=s3cr3t-two`, re-run immediately | Job receives the new value |
| 4 | `vault kv metadata delete secret/acme/billing/db`, re-run | Job fails before any step with `not_found` |
| 5 | Change `path` to `secret/acme/web/db` | Fails with `path_not_granted`; refusal appears in the organization audit log |
| 6 | Change `path` to `secret/acme/billing/../web/db`, then make it `secret/acme/${{ inputs.app }}/db` and dispatch with `app` = `billing/../web` | Both fail with `invalid_reference` |
| 7 | Same workflow in `acme/web` (not in the policy) and in a user-owned repository, and with `connection: nope` | All fail with the identical `connection_unavailable` |
| 8 | Grant `acme/web` the prefix `secret/acme/billing/` in Gitea but leave the Vault policy as is | `acme/web` fails with `backend_denied` |
| 9 | Open a pull request from a fork that adds a reference; approve the run | Job gets no value, reason `untrusted_trigger`; Vault's audit log shows no request |
| 10 | Disable the connection, re-run | Fails with `connection_unavailable`; the change is in the audit log with the acting user |
| 11 | Stop Vault, re-run | Job fails within the resolve timeout with `backend_unreachable`; jobs of other organizations start normally |
| 12 | Edit the endpoint to `https://169.254.169.254` or `http://…` | Save is refused with a category message only |

### 5. Leases and passthrough (Vault with a management AppRole)

Add an AppRole whose policy allows only `auth/token/renew-accessor`, `auth/token/revoke-accessor`
and `sys/leases/renew`; store its role ID and secret ID on the connection. Mount a dynamic engine
(for example `database`) and grant the repository `database/creds/billing-ro`.

| # | Action | Expected |
|---|--------|----------|
| 13 | Job references `database/creds/billing-ro` key `password` and sleeps for longer than the lease TTL | Credential keeps working during the job; `vault list sys/leases/lookup/database/creds/billing-ro` shows one lease |
| 14 | Let the job finish; repeat with cancel, and with the runner killed | The lease is gone from Vault within one minute in each case; a `released` record exists |
| 15 | Revoke the lease in Vault while the job runs | A `revoked` record appears; no further renewals; the next job gets a different lease |
| 16 | Request `passthrough: true` with passthrough disabled | `passthrough_unavailable` |
| 17 | Enable passthrough with a role whose policy matches the grant | Token reads a granted path, is denied elsewhere, and is rejected by Vault after the job ends |
| 18 | Point the passthrough role at a broader policy | `passthrough_scope_too_broad`; no token delivered |

### 6. AWS Secrets Manager

Register Gitea's issuer as an IAM OIDC provider, create a role trusted for
`sts:AssumeRoleWithWebIdentity` with a condition on `sub` (`repo:acme@<id>/*`), and allow
`secretsmanager:GetSecretValue` on the wanted secrets. Create an `aws` connection with the region
and role ARN, grant a prefix, and repeat rows 1–5, 7 and 9. Additionally confirm CloudTrail shows
the session name `gitea-<repository id>-<run id>-<job id>` and that passthrough cannot be enabled.

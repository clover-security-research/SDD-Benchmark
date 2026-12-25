# Quickstart: Validating External Secret Backends

How to prove the feature works end to end. Contracts are in [contracts/](contracts/), entities in [data-model.md](data-model.md).

## Prerequisites

- A development build: `make build` (see `docs/development.md`).
- For manual validation: a Vault dev server reachable over HTTPS and a registered Actions runner. Automated tests need neither; they use a fake backend and the mock runner.

## Automated checks

Run from the repository root.

| What | Command | Proves |
|------|---------|--------|
| Reference parsing and validation | `go test ./modules/actions/jobparser/` | [workflow-syntax.md](contracts/workflow-syntax.md): block shape, literal fields, reserved names |
| Path rule | `go test ./modules/secretbackend/` | Story 3 scenario 3, FR-020 |
| Grant matching | `go test ./models/secret/` | Story 3 scenarios 1 and 2, FR-013 |
| Backends against fake servers | `go test ./modules/secretbackend/...` | [backend-interface.md](contracts/backend-interface.md): reads, versions, leases, passthrough scope check, error sanitizing, no redirects |
| Resolution service | `go test ./services/secretbackend/` | Order of checks, records, lease release, fork pull requests |
| End to end with the mock runner | `make test-integration#TestActionsExternalSecrets` | Stories 2 to 4 and the feature flag |
| API | `make test-integration#TestAPIOrgSecretBackends` | [rest-api.md](contracts/rest-api.md): owner-only access, credential never returned |
| Web interface | `GITEA_TEST_E2E_FLAGS='tests/e2e/org-secret-backends.test.ts' make test-e2e` | Story 1 |
| Migration | `go test ./modelmigration/v29/` | Tables are created on all databases |

Before submitting: `make fmt`, `make lint-go`, `make lint-templates`, `make lint-js`, `make generate-swagger`, and `make tidy` for the `go.mod` change.

## Manual validation

### 1. Turn the feature on

In `custom/conf/app.ini`:

```ini
[actions]
EXTERNAL_SECRETS_ENABLED = true

[security]
; the dev Vault is on a private address
ALLOWED_HOST_LIST = vault.dev.internal

[audit]
RECORD_OUTPUT = database
```

Restart Gitea. **Expected**: organization settings show **Actions → Secret backends**. With the setting false, the page and the API return 404.

### 2. Prepare Vault

In Vault, as its administrator:

1. Enable the JWT auth method and point it at the Gitea instance's Actions OIDC issuer (`{AppURL}api/actions/oidc`).
2. Create a role of type `jwt` with `bound_audiences` set to the Vault address, `user_claim` `repository_id`, a `bound_claims` entry for the organization's `repository_owner_id`, and a policy that lets the repository read `secret/data/payments/*`.
3. Create an AppRole whose policy allows only `auth/token/renew-accessor`, `auth/token/revoke-accessor`, `auth/token/lookup-accessor` and `sys/leases/renew`.
4. Write a secret: path `secret/data/payments/db`, key `password`.

The connection's detail page in Gitea lists the exact issuer, audience and claims to use.

### 3. Connect and grant (Story 1)

1. As an organization owner, create connection `vault-prod` with the Vault address, the JWT role and the AppRole credential.
2. **Expected**: it is listed as healthy, and opening it again shows no credential.
3. Add a grant: repository `payments-api`, prefix `secret/data/payments/`.
4. Try an address outside the allow list. **Expected**: rejected with a message naming `security.ALLOWED_HOST_LIST`.
5. Sign in as a non-owner member. **Expected**: the page and the API are refused.

### 4. Use a secret (Story 2)

In `payments-api`, push a workflow:

```yaml
on: push
jobs:
  show:
    runs-on: ubuntu-latest
    external-secrets:
      DB_PASSWORD: { connection: vault-prod, path: secret/data/payments/db, key: password }
    steps:
      - run: echo "$DB_PASSWORD" | wc -c && echo "$DB_PASSWORD"
        env:
          DB_PASSWORD: ${{ secrets.DB_PASSWORD }}
```

**Expected**: the job passes, the length is printed, the value appears as `***` in the log, and the job view lists the reference as resolved. Vault's audit log shows the read under an identity for `payments-api`.

### 5. Boundaries (Story 3)

| Try | Expected |
|-----|----------|
| The same workflow in `web-frontend` (no grant) | Job fails before any step: `not granted`. An Activity record with `repo_not_granted`. No read in Vault's audit log |
| `path: secret/data/billing/db` in `payments-api` | `not granted`, whether or not the path exists |
| A `workflow_dispatch` input `payments/../billing` used in `path` | `invalid path` |
| A pull request from a fork that adds the block | Job runs with an empty value, the job view says external secrets were withheld, no login in Vault's audit log. Same after approving the run |
| The same connection name in another organization | Only that organization's own connection is used |

### 6. Rotation and revocation (Story 4)

1. Write a new version of the secret in Vault and re-run the job. **Expected**: the new value (check its length or a hash).
2. Pin `version: 1` and re-run. **Expected**: the first value.
3. Remove the repository's access in Vault's policy and re-run. **Expected**: job fails with `denied by backend`.
4. Remove the grant in Gitea and re-run. **Expected**: `not granted`.

### 7. Leases (Story 4)

1. Configure a dynamic secret engine in Vault (for example database credentials), allow the role to read it, and grant its path in Gitea.
2. Run a job that references it and sleeps for two minutes.
3. **Expected** while it runs: `vault list sys/leases/lookup/<mount>/creds/<role>` shows one lease.
4. Cancel the job. **Expected**: the lease is gone within a minute. Repeat with a job that finishes normally, and with Gitea restarted while the job runs.

### 8. Passthrough (Story 5)

1. Reference `VAULT_TOKEN: { connection: vault-prod, passthrough: true }` with passthrough off. **Expected**: job fails with `passthrough disabled`.
2. Enable passthrough on the connection, with a passthrough role whose policy matches the grant. **Expected**: the job can read `secret/data/payments/db` with the token and is refused on another path. After the job ends, the token is rejected.
3. Widen the passthrough role's policy beyond the grant. **Expected**: job fails with `passthrough scope too broad`.

### 9. Records (Story 6)

- **Organization → Settings → Actions → Secret backends → Activity** lists every attempt above with repository, job, connection, path, key, outcome and reason.
- The organization audit log lists the connection and grant changes with their author and time.
- **Expected**: searching the database dump and `log/` for the secret's value and for the AppRole secret ID finds nothing (SC-007).

### 10. Feature off

Set `EXTERNAL_SECRETS_ENABLED = false`, restart, re-run the workflow. **Expected**: the job fails before any step with `feature disabled`. A workflow using only stored secrets behaves as before.

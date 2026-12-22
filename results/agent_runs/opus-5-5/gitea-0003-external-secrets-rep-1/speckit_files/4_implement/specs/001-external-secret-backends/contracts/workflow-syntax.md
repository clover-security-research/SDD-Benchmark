# Contract: Workflow syntax `external-secrets`

This is a Gitea-specific job key, allowed only on jobs that have `runs-on`. Parsing lives in `modules/actions/jobparser`. The key is removed from the payload sent to runners.

```yaml
on:
  workflow_dispatch:
    inputs:
      service: {type: string, required: true}

jobs:
  deploy:
    runs-on: ubuntu-latest
    environment: production            # optional; narrows grants, sent as the `environment` OIDC claim
    external-secrets:
      DB_PASSWORD:                     # name in the secrets context
        connection: vault-prod
        path: ${{ format('secret/data/payments/{0}', inputs.service) }}
        key: password
      DB_CREDS_USER:                   # dynamic (leased) secret
        connection: vault-prod
        path: database/creds/payments
        key: username
      STRIPE_KEY:
        connection: aws-prod
        path: prod/payments/stripe     # AWS SecretId
        key: api_key                   # optional for AWS: picks a JSON field
      VAULT_TOKEN:
        connection: vault-prod
        passthrough: true              # job receives a Vault token for its own identity
    steps:
      - run: ./deploy --db-password "${{ secrets.DB_PASSWORD }}"
      - run: vault kv get secret/payments/extra
        env:
          VAULT_ADDR: https://vault.example.com
          VAULT_TOKEN: ${{ secrets.VAULT_TOKEN }}
```

## Rules

- **Names**: The same rules as stored secret names, uppercased. Names must not start with `GITEA_` or `GITHUB_`. Within the job, an external name overrides a stored secret with the same name.
- **Expressions**: `path` and `environment` may use `${{ }}` with the `github`/`gitea`, `inputs`, `vars`, `needs`, `matrix` and `strategy` contexts. `connection`, `key` and `passthrough` must be literals, which keeps policy review possible.
- **Validation when the workflow is parsed**: Errors make the workflow invalid, shown the same way as other invalid workflows. They include:
  - unknown fields;
  - a reference without `connection`;
  - a non-passthrough reference without `path`;
  - `passthrough: true` combined with `path` or `key`;
  - an expression in a literal-only field.
- **Validation at job start**: Evaluation, normalization and the policy check (research R6). Any failure fails the job before any step runs (FR-013).
- **Passthrough delivery**:
  - **Vault**: The reference name receives the child token.
  - **AWS**: The job receives `<NAME>_AWS_ACCESS_KEY_ID`, `<NAME>_AWS_SECRET_ACCESS_KEY` and `<NAME>_AWS_SESSION_TOKEN`.

  All of these are masked.
- **Reusable workflows**: A called workflow's job may declare `external-secrets`. The policy check and identity use the run's repository, which is the caller. The `job_workflow_ref` claim names the called file. `secrets: inherit` and `secrets:` mappings do not apply to external references, which belong only to the job that declares them.
- **Fork pull requests** (`pull_request` from a fork): The references are left out. There is no backend contact, the names are absent from `secrets`, and the job runs. For `pull_request_target`, a grant must have `allow_pull_request_target`.
- **Feature disabled, connection not found, or repository not owned by an org**: The job fails with a clear error.

## Job summary (FR-023)

This is a server-written summary for the job attempt (step index −1). For example:

| Secret | Connection | Path | Key | Result |
|---|---|---|---|---|
| DB_PASSWORD | vault-prod | secret/data/payments/billing | password | resolved |
| DB_CREDS_USER | vault-prod | database/creds/payments | username | resolved (leased) |
| VAULT_TOKEN | vault-prod | — | — | passthrough token issued |

When a reference fails, the summary instead contains a line like `External secret DB_PASSWORD (vault-prod, secret/data/b/db) not allowed by policy`. It never contains values or backend response bodies.

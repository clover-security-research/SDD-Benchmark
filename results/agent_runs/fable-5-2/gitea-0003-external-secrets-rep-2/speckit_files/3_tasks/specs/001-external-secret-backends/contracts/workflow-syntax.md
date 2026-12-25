# Contract: Workflow Syntax

How a workflow references an external secret. Background in [research.md](../research.md) D1, D9, D10, D11.

## `jobs.<job_id>.external-secrets`

Allowed on jobs that have `steps`. Not allowed on jobs that call a reusable workflow with `uses`; the called workflow declares its own.

```yaml
jobs:
  deploy:
    runs-on: ubuntu-latest
    environment: production
    external-secrets:
      DB_PASSWORD:
        connection: vault-prod
        path: secret/data/${{ inputs.service }}/db
        key: password
        version: 3
      VAULT_TOKEN:
        connection: vault-prod
        passthrough: true
    steps:
      - run: ./deploy.sh
        env:
          DB_PASSWORD: ${{ secrets.DB_PASSWORD }}
          VAULT_TOKEN: ${{ secrets.VAULT_TOKEN }}
```

The block is a mapping from secret name to reference.

| Field | Required | Expressions | Meaning |
|-------|----------|-------------|---------|
| *name* (mapping key) | yes | no | Name in the `secrets` context. Same naming rules as stored secrets. `GITHUB_TOKEN` and `GITEA_TOKEN` are rejected |
| `connection` | yes | no | Connection name in the organization that owns the repository |
| `path` | yes, unless `passthrough` | yes | Path in the backend |
| `key` | yes, unless `passthrough` | no | Field of the secret at that path |
| `version` | no | no | Pin to one version. Without it, the latest version is read |
| `passthrough` | no | no | `true` requests a short-lived backend credential instead of a value. Excludes `path`, `key` and `version` |

Rules:

- `${{` in `connection`, `key`, `version` or a name is an error.
- `path` may use the `github` / `gitea`, `inputs`, `vars`, `matrix`, `strategy` and `needs` contexts. `secrets`, `env`, `steps`, `job` and `runner` are not available.
- Substituted values are plain text. The final path must consist of non-empty segments of `A-Z a-z 0-9 _ . + = @ -` separated by `/`, with no `.` or `..` segment. Anything else is refused: `payments/../billing`, `payments%2Fbilling`, `payments/*`, a leading or trailing `/`.
- A declared name takes precedence over a stored secret of the same name in that job.
- Other jobs of the workflow do not receive the value.

## Validation time

| Problem | When it is reported | Effect |
|---------|--------------------|--------|
| Malformed block, missing or unknown field, expression where none is allowed, reserved name | Workflow parsing | Invalid workflow, as for other schema errors |
| Everything that depends on the run: unknown connection, grant, final path, backend | Job start | The job fails before any step |

## Job start behavior

| Situation | Result for the job |
|-----------|--------------------|
| All references resolved | Each name is available in `secrets` and masked in logs |
| Any reference refused or failed | Job fails before any step. The log and the job view name the reference (connection, path, key) and the reason category. No value from other references is delivered |
| Run triggered by a pull request from a fork, any event type, approved or not | No backend call. Each name is an empty string. The job view says external secrets were withheld |
| `[actions] EXTERNAL_SECRETS_ENABLED = false` | Job fails before any step with reason `feature_disabled` |
| Repository owned by an individual user | Job fails with `unknown_connection` (connections exist only in organizations) |

Reason categories shown to the job:

`feature disabled`, `unknown connection`, `invalid path`, `not granted`, `not passed to called workflow`, `passthrough disabled`, `passthrough unavailable`, `passthrough scope too broad`, `denied by backend`, `not found`, `backend unreachable`, `backend timeout`, `backend error`.

`not granted` is the same message whether the repository, the environment or the path was not covered, and whether or not the path exists.

## Reusable workflows

- References in a called workflow are authorized as the repository whose run it is.
- They are honored only when every caller up the chain passes `secrets: inherit`. Otherwise the reference is refused with `not passed to called workflow`.
- `inputs` in `path` are the called workflow's inputs.

```yaml
# caller, in payments-api
jobs:
  deploy:
    uses: acme/workflows/.gitea/workflows/deploy.yml@v1
    with:
      service: payments
    secrets: inherit
```

## Environments

`environment: production` or `environment: { name: production }` on the job supplies the environment name used for environment-limited grants. The name may use the same contexts as `path`.

## Backend-specific meaning of `path`, `key` and `version`

| Backend | `path` | `key` | `version` |
|---------|--------|-------|-----------|
| Vault | API path below `/v1/`, for example `secret/data/payments/db` for KV v2 or `database/creds/readonly` for a dynamic secret | Field of the secret's data | KV v2 version number |
| AWS Secrets Manager | Secret name | Field of the JSON object in the secret string | Version ID |

## Identity presented to the backend

Owners write their backend policy against these.

**Vault** (claims of the token used for JWT login): `iss`, `aud` (the connection's audience), `sub`, `repository`, `repository_id`, `repository_owner`, `repository_owner_id`, `environment`, `ref`, `ref_protected`, `event_name`, `run_id`, `workflow_ref`, `job_workflow_ref`, and the other Actions OIDC claims.

**AWS** (session tags on the assumed role): `repository_id`, `repository`, `repository_owner_id`, `environment`, `run_id`. Session name: `gitea-{repository_id}-{job_id}`.

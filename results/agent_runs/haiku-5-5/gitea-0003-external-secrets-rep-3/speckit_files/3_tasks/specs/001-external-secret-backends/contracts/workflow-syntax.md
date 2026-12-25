# Contract: Workflow Syntax for External Secret References

**Feature**: `001-external-secret-backends` | **Covers**: FR-008, FR-009, FR-010, FR-014, FR-016, FR-027

A job declares external references under a new job-level key `external-secrets`. The key is added to the job-level key list in `modules/actions/jobparser/validate.go` so that it is not rejected as unknown.

## Shape

```yaml
jobs:
  deploy:
    runs-on: ubuntu-latest
    environment: production
    external-secrets:
      DB_PASSWORD:
        connection: prod-vault
        path: kv/data/apps/${{ inputs.service }}
        key: db_password
      API_TOKEN:
        connection: prod-vault
        path: kv/data/apps/billing
        key: token
    steps:
      - run: ./deploy.sh
```

- The map key (`DB_PASSWORD`) is the name the job uses. It becomes a masked secret, readable as `${{ secrets.DB_PASSWORD }}`.
- `connection` names an organization connection (FR-008).
- `path` may use `${{ ... }}` expressions over workflow inputs and context (FR-009). Expressions are evaluated when the job starts, using the run's context.
- `key` names the key within the path.
- `environment` is the existing job-level key. It is used for policy checks (FR-016).

## Rules

- Each reference is resolved before the first step runs (FR-010). Any failure fails the job before any step runs (FR-014). The failure message names the reference or connection, never a value.
- A path that resolves to an empty string fails the job and the message names the reference (spec Edge Cases).
- A reference to an unknown or disabled connection fails the job, with a message naming the connection.
- A reference from a fork pull request fails the job. No backend call is made (FR-018, spec Edge Cases).
- Passthrough is requested with a separate form: `external-secrets-passthrough: [prod-vault]`. A job receives a token and no values for each listed connection (FR-026). Requesting passthrough on a connection that is not enabled for it, or that the job may not use, fails the job before any step runs (FR-027).
- When the feature is disabled instance-wide, a job with `external-secrets` fails before any step runs, with a message that names the feature (FR-007).

## Not in scope for 1.29

- Version pinning. Only the latest version is resolved (FR-022). A version field is rejected by validation so that pinned references are not silently accepted.
- Reference syntax for AWS, Azure or GCP. The `connection` type decides the backend and is only `vault` in 1.29.

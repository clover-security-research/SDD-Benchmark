# Contract: Workflow Syntax

## Reference

```yaml
jobs:
  deploy:
    runs-on: ubuntu-latest
    environment: production
    steps:
      - run: ./deploy.sh
        env:
          DB_PASSWORD: ${{ secrets.ext('vault', 'secret/data/payments/${{ inputs.service }}', 'password') }}
```

`secrets.ext('<connection>', '<path>', '<key>')`

- All three arguments are string literals. Only the path may contain placeholders. See [data-model.md](../data-model.md#reference-not-stored) for placeholders and path rules.
- It can be part of a larger expression, for example `format('postgres://app:{0}@db', secrets.ext(...))`.
- Allowed in workflow `env`, and in a job's `env`, `defaults`, `container`, `services` and `steps`.
- Elsewhere, including job `outputs`, `if`, `with` and `secrets` of a calling job, the workflow file is invalid.
- In a called workflow, every caller must use `secrets: inherit`.

| Backend | Path | Key |
|---|---|---|
| Vault | API path without `/v1/`. KV version 2 paths include `data/` | Field of the secret |
| AWS Secrets Manager | Secret name | Field of a JSON object. For a secret that is not a JSON object, `value` returns all of it |

Vault KV version 2 is recognized by a response whose `data` holds both `data` and `metadata`.

## Passthrough

| Backend | Expression |
|---|---|
| Vault | `secrets.ext_token('<connection>')` |
| AWS | `secrets.ext_token('<connection>', '<field>')` with `access_key_id`, `secret_access_key` or `session_token` |

All AWS fields used in one job come from the same session.

## Behavior at job start

1. The untrusted-run check comes first and stops everything else.
2. All references are completed and checked against grants. If any is refused, no backend is contacted for that job.
3. Each path is read once.
4. If anything fails, the job fails before its first step and the runner receives nothing.

## Errors

The job log shows one line per failed reference, using the path as written:

```text
External secret 'vault', 'secret/data/payments/${{ inputs.service }}', 'password': not permitted
```

| Reason | Shown as |
|---|---|
| Unknown, disabled or ungranted connection, path outside the grant, bad placeholder value, secrets not inherited | not permitted |
| Path or key does not exist | not found |
| Backend refused the login or read | denied by the backend |
| Backend unreachable, address not allowed, redirect, or retry limit reached | backend unavailable |
| Untrusted run | external secrets are unavailable to untrusted runs |
| Value is not text or is too large | the value cannot be used as a secret |
| Feature off | external secrets are disabled on this instance |

Backend responses are never shown.

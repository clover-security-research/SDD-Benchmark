# Contract: Workflow Syntax

## References

```yaml
env:
  DB_PASSWORD: ${{ secrets.ext('vault-prod', 'secret/data/apps/${{ inputs.service }}/db', 'password') }}
  VAULT_TOKEN: ${{ secrets.ext_token('vault-prod') }}
```

| Form | Arguments | Result |
|---|---|---|
| `secrets.ext(connection, path, key)` | Three string literals. Only `path` may contain `${{ }}` | The value of `key` at `path` |
| `secrets.ext_token(connection)` | One string literal | A short-lived Vault token for the job's granted paths |

- Names are case-insensitive like other expression names. `path` and `key` are case-sensitive.
- References work inside larger expressions, such as `format('user:{0}', secrets.ext(...))`.
- `path` is sent to the backend exactly as evaluated. For Vault it is the API path, so KV version 2 needs `data/` (`secret/data/apps/db`). For AWS it is the secret's name, never its ARN.
- `key` is a top-level field. For Vault KV version 2 this is a field of the secret itself. For AWS the secret must be a JSON object. Strings are returned as they are, other values as JSON.

## Where references are allowed

| Allowed | Rejected |
|---|---|
| `env` (workflow, job, step), `steps.*`, `container`, `services`, `defaults`, `outputs`, and `jobs.<id>.secrets.<name>` | Everything else, including `name`, `run-name`, `on`, `if` of a job, `runs-on`, `strategy`, `concurrency`, `environment`, `uses` and `with` of a caller |

Breaking a rule on form or placement makes the workflow invalid, and it is reported like other invalid workflows.

## Path rules

Contexts allowed in `${{ }}`: `github`/`gitea`, `inputs`, `vars`, `matrix`, `strategy`, `needs`. Using `secrets`, `env`, `steps`, `job` or `runner` makes the workflow invalid.

Each evaluated part must be non-empty and must not contain `/`, `\`, `%`, `*`, `?`, `#`, or control characters.

The final path must:
- have at most 512 characters
- not start or end with `/`, and have no empty, `.` or `..` segment
- contain only letters, digits and `_ . - + = @ /`

## Reusable and scoped workflows

- The repository in which the run takes place is authorized, not the one the workflow file comes from.
- A called workflow may contain references only if every caller above it uses `secrets: inherit`.
- Otherwise the caller maps a reference to a name:

  ```yaml
  jobs:
    deploy:
      uses: ./.gitea/workflows/deploy.yml
      secrets:
        DB_PASSWORD: ${{ secrets.ext('vault-prod', 'secret/data/apps/db', 'password') }}
  ```

  The path is evaluated with the caller's contexts. It is resolved when a called job that uses `secrets.DB_PASSWORD` starts, with that job's environment. If a job reads the `secrets` context in a way that cannot be determined beforehand, such as `toJSON(secrets)`, all mapped references are resolved.
- `ext_token` cannot be mapped.

## Environments

`environment: production` and `environment: { name: production }` are both accepted. The name may use the same contexts as a path. Declaring an environment grants nothing by itself. See [data-model.md](../data-model.md#secret_backend_environment-environment-rule).

## Failure

If any reference fails, the job fails before its first step. Readers of the run see:

```text
External secret at steps[2].env.DB_PASSWORD (connection "vault-prod") was denied: no grant covers this repository and path.
```

The message never contains the evaluated path, a value, or text from the backend.

## What the runner receives

An ordinary task: each reference replaced by `secrets.GITEA_EXT_<n>`, with the value under that name in the task's secrets. `environment` is removed, as it is today.

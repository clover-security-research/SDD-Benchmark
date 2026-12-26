# Contract: Workflow Syntax

## Secret reference

```yaml
jobs:
  deploy:
    runs-on: ubuntu-latest
    environment: production
    steps:
      - run: ./deploy.sh
        env:
          DB_PASSWORD: ${{ secrets.ext('vault-prod', 'secret/data/payments', 'password') }}
          API_KEY: ${{ secrets.ext('vault-prod', 'secret/data/${{ inputs.service }}', 'api_key') }}
          TOKEN: ${{ secrets.ext('vault-prod', format('secret/data/{0}', matrix.region), 'token') }}
```

| Argument | Form |
|----------|------|
| connection | string literal |
| path | string literal, optionally with embedded `${{ }}`, or an expression |
| key | string literal; a top-level field of the secret. For AWS, `SecretString` selects the whole value |

**Values allowed in a path**: `inputs.*`, `vars.*`, `matrix.*`, and from `github` or `gitea`: `repository`, `repository_id`, `repository_owner`, `ref`, `ref_name`, `ref_type`, `sha`, `environment`. Expression functions may combine them.

**Path characters**: letters, digits and `_ . + = @ ~ -`, separated by single `/`. No leading or trailing `/`, and no `.` or `..` segments.

**Where it works**: wherever the runner evaluates stored secrets: workflow, job and step `env`, step `with` and `run`, container and service settings, job `outputs`.

**Where it is rejected as invalid**: `run-name`, `on`, job `if`, `name`, `runs-on`, `strategy`, `concurrency`, `continue-on-error`, `environment`, and `with` or `secrets` of a reusable workflow call.

**Reusable workflows**: references use the grants of the repository the run belongs to. Every caller in the chain must use `secrets: inherit`.

**Versions**: always the latest. A fourth argument or a `?version=` suffix fails with "pinning a secret version is not supported".

## Backend token (passthrough)

```yaml
env:
  VAULT_TOKEN: ${{ secrets.ext_token('vault-prod') }}
```

Vault only. Requires a grant with passthrough enabled. The token can read that job's passthrough paths and nothing else, and it is revoked when the job ends.

## Limits

100 distinct references per job, 64 KiB per value. Identical references are read once.

## Failure messages

A failure ends the job before its first step. The message appears in the job log:

```text
Cannot resolve secrets.ext('vault-prod', 'secret/data/${{ inputs.service }}', 'api_key'): <reason>
```

The reference is shown as written, never expanded.

| Situation | Reason shown |
|-----------|--------------|
| Unknown or disabled connection, no grant, path outside the grant, environment or ref mismatch | this job is not permitted to use this reference |
| Untrusted run | external secrets are not available to runs triggered from forks or by users without write access |
| Run created before the feature was enabled | start a new run to use external secrets |
| Caller does not inherit secrets | the calling workflow must use `secrets: inherit` |
| Feature off | external secrets are disabled on this instance |
| Bad syntax, disallowed value in a path, bad path | names the rule that was broken |
| Limit exceeded | names the limit |
| Backend unavailable after retries | the secret backend could not be reached |
| Backend refused, or secret or key missing | the backend refused the request or the secret does not exist |
| Backend setup does not meet the requirements | the connection is not configured correctly; ask an organization owner |

The first row is deliberately identical for all its cases, so it does not reveal what exists.

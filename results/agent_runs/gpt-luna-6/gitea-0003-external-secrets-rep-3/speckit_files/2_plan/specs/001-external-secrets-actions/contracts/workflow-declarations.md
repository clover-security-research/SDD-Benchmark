# Workflow Contract: External Secret Declarations

## Job-level declaration

Use Gitea's `external-secrets` job key to declare only the values or provider access the job needs:

```yaml
jobs:
  deploy:
    runs-on: ubuntu-latest
    environment: production
    external-secrets:
      DB_PASSWORD:
        connection: production-store
        path: kv/data/payments/${{ github.ref_name }}
        key: password
```

`external-secrets` is a Gitea Actions extension. It is a mapping from Actions secret aliases to declarations with these fields:

| Field | Required | Meaning |
|---|---:|---|
| `connection` | Yes | Organization connection name. |
| `path` | For `mode: value` | Vault secret path or AWS Secrets Manager secret ID. The value may contain supported `${{ github.* }}` and `${{ inputs.* }}` string expressions. Gitea expands these using server-known job context before authorization and rejects invalid/empty results. |
| `key` | For `mode: value` | Vault response field or flat top-level AWS JSON field to return. Only the requested scalar field is delivered. |
| `mode` | No | `value` by default, or `passthrough`. |

Aliases must be valid Actions secret names, unique within the job, and must not overwrite a stored or inherited Actions secret. Gitea rejects malformed declarations and unsupported expression contexts before dispatch. Connection and key names are literal strings and do not accept expressions. Provider versions are not pinned; a value-mode request follows the provider's current value.

The job environment is part of the authorization identity. Connection policy is evaluated after path expansion and when the runner task is assembled. Gitea checks the instance feature flag, fork status, organization/repository ownership, selected repository/environment grants, and provider authorization before returning any value. A denied or failed reference fails closed and never falls back to a parent path, another connection, or stored secret.

## Resolved-value behavior

Gitea adds the selected value to the existing task secret map under its alias. Workflows can use the ordinary Actions secret context, for example:

```yaml
    steps:
      - run: ./deploy --password "$DB_PASSWORD"
        env:
          DB_PASSWORD: ${{ secrets.DB_PASSWORD }}
```

The value is not added to Gitea's stored secret collection. The task secret map uses the existing runner masking path; masking remains best effort. Gitea records connection, path, key, repository, environment, cache outcome, lease use, and result without recording the value. Job summaries show the reference metadata only.

## Passthrough behavior

For tools that must call the provider directly, declare a prefix alias and `mode: passthrough`:

```yaml
    external-secrets:
      DEPLOY_BACKEND:
        connection: production-store
        mode: passthrough
```

No `path` or `key` is supplied. The configured provider role defines the provider-side read scope; Gitea still checks the connection's repository/environment policy and issues identity for the active job. Passthrough is denied for fork pull-request jobs.

For Vault, the job receives `DEPLOY_BACKEND_TOKEN` as a short-lived token. For AWS, it receives `DEPLOY_BACKEND_ACCESS_KEY_ID`, `DEPLOY_BACKEND_SECRET_ACCESS_KEY`, and `DEPLOY_BACKEND_SESSION_TOKEN` as short-lived STS credentials. Workflows map those aliases to the conventional tool environment variables they need. Every returned credential is included in the runner's secret map for masking and expires according to the provider's lifetime.

## Failure behavior

- Feature disabled, missing connection, invalid path/key, policy mismatch, fork job, provider denial, unavailable provider, or egress-policy denial produces no value or backend credential.
- Gitea reports the failed alias and a safe error category; it never includes provider response bodies, tokens, or resolved values.
- A cache hit is used only after fresh policy checks. Cache expiration or generation change causes a provider read before another value is returned.
- If an active Vault lease is renewable, Gitea renews it while the task runs and releases it on completion/cancellation. A value already delivered to a running job cannot be recalled.

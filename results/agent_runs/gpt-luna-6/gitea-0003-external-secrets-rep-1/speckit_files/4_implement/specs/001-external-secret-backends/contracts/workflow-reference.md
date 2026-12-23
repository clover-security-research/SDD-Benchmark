# Actions External Secret Workflow Contract

Gitea adds the `external-secrets` job key for ordinary jobs with `runs-on` and `steps`. This is a Gitea workflow extension. A reusable-workflow caller continues to use the existing `secrets:` mapping and `secrets: inherit` behavior.

## Resolved-value reference

```yaml
jobs:
  deploy:
    runs-on: ubuntu-latest
    external-secrets:
      DATABASE_PASSWORD:
        connection: production
        path: secret/data/apps/${{ github.repository }}/database
        key: password
    steps:
      - name: Run migration
        run: ./migrate
        env:
          DATABASE_PASSWORD: ${{ secrets.DATABASE_PASSWORD }}
```

The mapping key is the Actions secret name. `connection`, `path`, and `key` are required strings. The path may contain workflow context and input expressions; Gitea expands it for the claimed job before applying the path grant. For Vault KV v2, include the mount and `data/` segment in the path, as shown; AWS uses the Secrets Manager secret name or ARN. The provider adapter reads the latest version by default. Invalid references, unknown connections, missing keys, denied paths, and backend errors fail job preparation before workflow steps run.

The parsed reference is not a credential. Resolved values are added only to the existing job secret context, masked by the runner's secret handling, and excluded from Gitea's stored secret table, summaries, logs, and audit records. External values are unavailable to external-contributor fork pull-request jobs.

## Passthrough request

For a connection whose owner enabled passthrough, a reference may use `mode: passthrough` and omit `key`:

```yaml
external-secrets:
  PROVIDER_CREDENTIAL:
    connection: production
    path: secret/data/apps/${{ github.repository }}/database
    mode: passthrough
```

The named Actions secret contains a provider-specific short-lived credential bundle as a string. Its provider role/token policy is scoped to the requesting job and granted path. Vault roles must be allowed to create a temporary exact-path policy and an orphan token with no inherited/default policies. In the first release, passthrough is supported only for Vault roles that can issue revocable, path-limited tokens; AWS Secrets Manager connections reject passthrough because AWS STS does not provide per-session release at job completion. If the provider cannot issue a limited short-lived credential, Gitea rejects passthrough for that connection. Passthrough is denied for external-contributor fork pull-request jobs.

## Authorization order

For each declaration, Gitea:

1. Checks the global feature setting, job eligibility, connection state, repository, and evaluated environment.
2. Expands and normalizes the path, then checks a matching repository/environment/path grant.
3. Only after authorization, checks an eligible same-job cache entry.
4. Otherwise, authenticates to the provider with a job-scoped OIDC identity and resolves the latest value or credential.
5. Adds the result to the runner secret map, registers it for masking, records only sanitized outcome metadata, and tracks any lease.

The backend identity exchange is server-side; the Gitea OIDC token used for it includes `gitea_job_id`, `gitea_task_id`, and `gitea_environment` claims and is never sent to the runner. The runner receives only the resolved secret or explicitly requested short-lived passthrough credential.

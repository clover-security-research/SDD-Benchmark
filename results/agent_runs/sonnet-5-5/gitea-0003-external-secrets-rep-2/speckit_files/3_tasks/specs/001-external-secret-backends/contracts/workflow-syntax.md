# Contract: Workflow syntax

```yaml
jobs:
  deploy:
    environment: production          # optional; policy label
    external-secrets:
      DB_PASSWORD:
        connection: prod-vault       # connection in the repo owner's org
        path: apps/${{ github.repository }}/db   # allow-listed contexts + inputs only
        key: password
      VAULT_TOKEN:
        connection: prod-vault
        passthrough: true            # needs connection opt-in; no path/key
    steps:
      - run: ./deploy.sh
        env:
          DB_PASSWORD: ${{ secrets.DB_PASSWORD }}
```

- Aliases follow stored-secret naming rules; collisions with stored secrets or `GITHUB_TOKEN`/`GITEA_TOKEN` fail the job.
- Allowed substitutions: `github.repository`, `github.repository_owner`, `github.event_name`, `inputs.*` (validated after substitution). Not allowed: branch/PR/title-derived contexts.
- A job with `external-secrets:` must not declare `outputs:`.
- Not forwarded through reusable-workflow `secrets:` mappings or `inherit`; a called workflow declares its own.
- Failures (denied, disabled, unreachable, missing, oversized) fail the job before any step; messages name the alias/reference, never data.
- Feature disabled ⇒ job fails with "external secrets are disabled".

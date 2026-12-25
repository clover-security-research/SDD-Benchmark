# Contract: Workflow syntax

```yaml
jobs:
  deploy:
    runs-on: ubuntu-latest
    environment: production            # optional; used for grant matching
    external-secrets:
      DB_PASSWORD:                     # alias, read as ${{ secrets.DB_PASSWORD }}
        connection: corp-vault
        path: kv/data/apps/${{ inputs.app }}/db
        key: password
        version: "3"                   # optional, pinned
      DB_DYNAMIC:
        connection: corp-vault
        path: database/creds/app
        key: password
        lease: true                    # per-job lease, released at job end
      VAULT_TOKEN_PT:
        connection: corp-vault
        passthrough: true              # short-lived token, requires connection opt-in
```

- `passthrough: true` entries take no `path`/`key`; the alias holds the token.
- Alias rules match stored secret names; an alias that collides with a stored secret overrides it for that job.
- `${{ }}` in `path` may use `github`, `inputs`, `vars`; the expanded, normalized path is what is authorized.
- Fork-triggered runs resolve nothing (job fails with a clear message if a reference is present).
- The key is removed from the payload before it reaches the runner.

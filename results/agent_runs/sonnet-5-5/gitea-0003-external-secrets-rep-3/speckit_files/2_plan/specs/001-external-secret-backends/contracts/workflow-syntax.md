# Contract: Workflow reference syntax

```yaml
jobs:
  deploy:
    runs-on: ubuntu-latest
    external-secrets:
      DB_PASSWORD:
        connection: corp-vault          # a connection of the repo's owning org
        path: secret/data/${{ inputs.service }}/db
        key: password
        lease: false                    # optional; true asks for a leased/dynamic credential
    steps:
      - run: ./deploy.sh
        env:
          DB_PASSWORD: ${{ secrets.DB_PASSWORD }}
```

- Aliases follow secret-name rules and must not collide with Gitea secrets (collision fails the job).
- `path` is expanded, then percent-decoded once, cleaned, and rejected if it contained `..`, an encoded separator, a wildcard, or a NUL. It must then fall under a granted prefix at a segment boundary.
- Passthrough: `external-secrets-token: { connection: corp-vault }` exposes the token as `secrets.EXT_TOKEN_<CONNECTION>`; refused unless the connection enables passthrough.
- Failure surfaces as a failed job, first log line `external secret DB_PASSWORD refused: <reason code>`; no values.

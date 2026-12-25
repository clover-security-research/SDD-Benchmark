# External secret backends

Draft of the user documentation for the `gitea.com/gitea/docs` repository: a page `usage/actions/external-secrets.md`, and a row for the config cheat sheet at the end.

Organizations can connect HashiCorp Vault or AWS Secrets Manager and use its secrets in workflows. Gitea reads a secret when a job starts and hands it to the runner. It does not store the value.

An administrator has to enable the feature with `EXTERNAL_SECRETS = true` in the `[actions]` section. A backend with a private address also needs an entry in `[security] ALLOWED_HOST_LIST`. Only HTTPS addresses with a trusted certificate are accepted.

## Connect a backend

Organization owners manage backends under **Settings → Actions → Secret backends**, or with the API under `/orgs/{org}/actions/secret-backends`.

1. Add a secret backend with a name, its type and its address. Workflows use the name.
2. Choose how Gitea logs in:
   - **Job identity** (recommended): each job logs in with its own signed token, which is valid for a few minutes and names the repository, branch and environment. No credential is stored.
   - **Stored credential**: each grant has its own Vault AppRole or AWS access key. Gitea encrypts it and never shows it again.
3. Add grants. Without a grant, nothing can be read.

A grant names a repository or all repositories, and the paths it may read: either an exact path, or a subtree ending in `/*`.

A grant can also be limited to an [environment](#environments).

If several grants match a job, an environment grant wins over a repository grant, which wins over a grant for all repositories. Their paths are not combined.

## Use a secret

```yaml
jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - run: ./deploy.sh
        env:
          DB_PASSWORD: ${{ secrets.ext('vault', 'secret/data/payments/db', 'password') }}
```

The arguments are the name of the secret backend, the path and the key. All three must be plain strings in single quotes.

| Backend | Path | Key |
| --- | --- | --- |
| Vault | The API path without `/v1/`. For the KV version 2 engine, it contains `data/` | A field of the secret |
| AWS Secrets Manager | The name of the secret | A field of the JSON object, or `value` for a secret that is not a JSON object |

The path can contain placeholders, for example `'secret/data/${{ inputs.service }}/db'`. Supported are `inputs.<name>`, `vars.<name>`, `matrix.<name>`, `gitea.event.repository.name`, `gitea.repository_owner` and `gitea.environment`. Their values may only contain letters, digits, `_`, `.` and `-`.

References work in the workflow's `env`, and in a job's `env`, `defaults`, `container`, `services` and `steps`. In a reusable workflow, every caller has to use `secrets: inherit`, and the grants of the calling repository apply.

If a reference fails, the job fails before its first step. The log names the reference and the reason.

## Environments

A grant with an environment applies only to jobs that declare it:

```yaml
jobs:
  deploy:
    environment: production
```

Such a grant also names the branches or tags it applies to, like `refs/heads/main` or `refs/tags/v*`. The branch or tag must be protected when the job starts. Jobs of pull requests never get an environment grant.

## Set up Vault

Gitea shows the issuer and audience on the page of the secret backend, and the subject on each grant.

```shell
vault auth enable jwt

vault write auth/jwt/config \
  oidc_discovery_url="https://gitea.example.com/api/actions/external-secrets" \
  bound_issuer="https://gitea.example.com/api/actions/external-secrets"

vault policy write payments-production - <<'EOF'
path "secret/data/payments/*" {
  capabilities = ["read"]
}
EOF

vault write auth/jwt/role/payments-production - <<'EOF'
{
  "role_type": "jwt",
  "user_claim": "sub",
  "bound_audiences": ["<audience shown by Gitea>"],
  "bound_claims": {"repository_id": "42", "environment": "production", "purpose": "resolve"},
  "claim_mappings": {"repository": "repository", "environment": "environment", "run_id": "run_id"},
  "token_policies": ["payments-production"],
  "token_type": "service",
  "token_ttl": "15m"
}
EOF
```

- Bind roles to `repository_id`. It stays the same when a repository is renamed.
- Map or bind `environment` only in roles for environment grants, because other jobs have no such claim.
- Keep Vault's `default` policy on the role. Gitea needs it to renew and revoke its session.
- An auth mount trusts one issuer. If several Gitea instances use the same Vault, enable the JWT auth method once for each of them at its own path, and enter that path in the secret backend.

## Set up AWS

Create an IAM OIDC identity provider for the issuer, with the audience shown by Gitea. AWS must be able to reach the issuer over public HTTPS. Then create a role with a trust policy like this:

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": {"Federated": "arn:aws:iam::123456789012:oidc-provider/gitea.example.com/api/actions/external-secrets"},
    "Action": "sts:AssumeRoleWithWebIdentity",
    "Condition": {
      "StringEquals": {
        "gitea.example.com/api/actions/external-secrets:aud": "<audience shown by Gitea>",
        "gitea.example.com/api/actions/external-secrets:sub": "repository_owner_id:5:repository_id:42:environment:production"
      }
    }
  }]
}
```

For a grant without an environment, use `StringLike` with a subject ending in `:repository_id:42:ref:*`.

Permit only what the grant needs:

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Action": "secretsmanager:GetSecretValue",
    "Resource": "arn:aws:secretsmanager:eu-central-1:123456789012:secret:payments/*"
  }]
}
```

Secrets encrypted with your own KMS key also need `kms:Decrypt` for that key.

## Short-lived credentials

If Vault creates a credential for the job, such as a database user, each job gets its own. Gitea renews it while the job runs and revokes it when the job ends. If it cannot be renewed, the run page shows a warning and the job goes on.

Lease periods under one minute are not supported.

## Hand a token to a job

Some tools have to talk to the backend themselves. An owner can enter a role for tokens in a repository's grant, and the workflow asks for the token:

```yaml
env:
  VAULT_TOKEN: ${{ secrets.ext_token('vault') }}
```

For AWS, use `secrets.ext_token('aws', 'access_key_id')`, and likewise `secret_access_key` and `session_token`.

The job can read everything this role permits, not only the paths of the grant. Use a separate role with a minimal policy. In Vault, bind it to `"purpose": "passthrough"`.

The token of a Vault job is revoked when the job ends. AWS sessions cannot be revoked, they expire after 15 minutes.

## Limits

- Runs for pull requests from forks, and runs triggered by them, never get external secrets, even if they are approved.
- References are resolved when a job starts, even if their step is skipped later.
- A job uses the value it got at its start until it ends. After a rotation, the next job gets the new value.
- If one reference fails, the job gets none of them.
- Gitea does not follow redirects of a backend.
- A value must be text and no larger than a secret stored in Gitea.
- Repositories of users cannot use external secrets, only those of organizations.
- When a repository is deleted or transferred to another owner, its grants are removed. When it is renamed, they are kept.
- When a secret backend is disabled or deleted, or a grant is changed, short-lived credentials issued through it are revoked, also for running jobs.
- Values are masked in logs by the runner. Use a current runner version, older ones do not mask the single lines of a multi-line value.

## See what was read

Owners find every read, refusal and failure on the **Activity** page of a secret backend. Users who can write to a repository's Actions see the references of a run and their outcomes on the run page.

## Config cheat sheet

Section `[actions]`:

- `EXTERNAL_SECRETS`: **false**: Let organizations connect external secret backends (HashiCorp Vault, AWS Secrets Manager) and use their secrets in workflows. Backends with a private address also need an entry in [security] ALLOWED_HOST_LIST.

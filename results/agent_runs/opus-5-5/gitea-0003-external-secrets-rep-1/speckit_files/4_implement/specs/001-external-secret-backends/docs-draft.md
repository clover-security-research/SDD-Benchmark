# External secret backends (docs draft)

Draft for the Gitea docs repository. It moves there in a separate PR.

## Enable the feature

External secrets are off by default. An administrator enables them in `app.ini`:

```ini
[actions]
;; Allow organizations to connect external secret backends (HashiCorp Vault, AWS Secrets Manager)
;; and let workflows resolve secrets from them at job start.
EXTERNAL_SECRETS_ENABLED = false
```

Config cheat sheet entry, `[actions]` section:

- `EXTERNAL_SECRETS_ENABLED`: **false**: Allow organizations to connect external secret backends (HashiCorp Vault, AWS Secrets Manager) and let workflows resolve secrets from them at job start.

Two cron tasks run while the feature is on, and each can be configured under `[cron.<name>]`:

- `actions_external_secret_leases` (`@every 30s`) renews leases while jobs run and revokes them when jobs end.
- `actions_secret_backend_health` (`@every 10m`) checks that each backend is reachable.

Gitea calls backends under the `[security]` network policy (`EGRESS_MODE`, `ALLOWED_HOST_LIST`). In the default lax mode, private, loopback and link-local addresses are blocked unless an IP or CIDR entry allows them. For example, add `10.0.0.0/8` for a Vault on a private network.

## How it works

No backend credential is stored in Gitea. When a job that references external secrets starts, Gitea:

1. checks every reference against the organization's grants;
2. signs the job's Actions OIDC token for the backend's audience; the token never reaches the job;
3. exchanges it at the backend (Vault JWT login, or AWS `AssumeRoleWithWebIdentity`) for a credential that only this job's repository can get;
4. reads the values and hands them to the runner like stored secrets, so the runner masks them in logs.

Values are never cached or stored. Each job reads the backend's current state, so rotated or revoked secrets take effect for the next job. A job that is already running keeps the values it received at start.

Resolution has a 3-second budget. If any reference fails, the job fails before any step runs, and its summary names the reference and the reason.

## Connect a backend

Organization owners open **Settings → Actions → Secret Backends**, or use the API at `/api/v1/orgs/{org}/actions/secret-backends`.

### HashiCorp Vault

| Field | Value |
|---|---|
| Endpoint | The `https://` URL of Vault. Plain `http` is refused |
| Role | The JWT auth role jobs log in with |
| JWT auth mount | Defaults to `jwt` |
| Audience | The `aud` of the job token, defaults to the endpoint URL |
| Namespace | Optional, sent as `X-Vault-Namespace` |
| CA certificate | Optional PEM bundle for a private CA |

Configure Vault to trust Gitea's issuer:

```sh
vault auth enable jwt
vault write auth/jwt/config \
  oidc_discovery_url=https://gitea.example.com/api/actions/oidc \
  bound_issuer=https://gitea.example.com/api/actions/oidc
```

Create one role per repository, bound to the stable `repository_id` claim rather than to the repository name:

```sh
vault write auth/jwt/role/payments-api \
  role_type=jwt user_claim=sub bound_audiences=https://vault.example.com \
  bound_claims='{"repository_id":"42","ref_protected":"true"}' \
  token_policies=payments-api token_ttl=1h token_max_ttl=3h
```

The login token TTL must not be longer than `[actions] ENDLESS_TASK_TIMEOUT` (3 hours by default), otherwise jobs fail with "backend misconfigured".

Recommended policy:

```hcl
path "secret/data/payments/*"    { capabilities = ["read"] }
path "database/creds/payments"   { capabilities = ["read"] }
path "sys/leases/revoke"         { capabilities = ["update"] } # optional: revoke leases after a Gitea restart
path "auth/token/create"         { capabilities = ["update"] } # only if passthrough is granted
```

### AWS Secrets Manager

| Field | Value |
|---|---|
| Region | For example `eu-central-1` |
| Role | The IAM role ARN jobs assume |
| Audience | Defaults to `sts.amazonaws.com` |
| Endpoint | Optional override, for example a VPC endpoint |

Create an IAM OIDC identity provider with the URL `https://gitea.example.com/api/actions/oidc`. AWS fetches the issuer's discovery document and keys itself, so Gitea must be reachable from AWS over public HTTPS. In the role's trust policy, add conditions on `gitea.example.com/api/actions/oidc:aud` and `:sub`. The `sub` claim has the form `repo:<owner>@<ownerID>/<repo>@<repoID>:ref:<ref>`. Each job's session is named `gitea-<repoID>-<runID>-<jobID>`, so CloudTrail shows which job read what.

## Grant repositories access

A connection allows nothing until it has a grant. A grant lists:

- **Repositories**: selected repositories of the organization, or all of them. A repository transferred to another owner loses access.
- **Path patterns**: `*` matches within one path segment, and `**` matches across segments. For example, `secret/data/payments/*` allows `secret/data/payments/db` but not `secret/data/payments/a/b`.
- **Environments**: if set, the job must declare one of these environments. Environments narrow a grant but are **not a security boundary**: anyone who can push a workflow can declare any environment name. Use protected refs and backend-side role bindings for real isolation.
- **Protected branches and tags only**: the job must run on a protected ref.
- **Allow pull_request_target**: required for `pull_request_target` workflows to read secrets.
- **Allow passthrough**: required for passthrough references, see below.
- **Role**: optionally overrides the connection's role.

The connection's policy is the union of its grants.

## Reference secrets in a workflow

```yaml
on:
  workflow_dispatch:
    inputs:
      service: {type: string, required: true}

jobs:
  deploy:
    runs-on: ubuntu-latest
    environment: production
    external-secrets:
      DB_PASSWORD:
        connection: vault-prod
        path: ${{ format('secret/data/payments/{0}', inputs.service) }}
        key: password
      STRIPE_KEY:
        connection: aws-prod
        path: prod/payments/stripe
        key: api_key # optional for AWS: picks a field of a JSON secret
    steps:
      - run: ./deploy --db-password "${{ secrets.DB_PASSWORD }}"
```

- Values are available as `${{ secrets.NAME }}`. Within the job, an external name overrides a stored secret of the same name.
- Names follow the rules for stored secret names and are upper-cased.
- `path` may use expressions with the `github`, `inputs`, `vars`, `needs`, `matrix` and `strategy` contexts. `connection`, `key` and `passthrough` must be literals.
- Paths may only contain letters, digits and `. _ - / + = @`. Empty, `.` and `..` segments are refused.
- For Vault, `key` is required and picks a string field; KV v1 and v2 are both supported. A leased secret, such as database credentials, is renewed while the job runs and revoked within a minute after the job ends.
- `external-secrets` belongs to the job that declares it. `secrets: inherit` does not pass external secrets to called workflows; a called workflow's job declares its own, checked against the calling repository's grants.

Each job's summary lists what it resolved, without values:

| Secret | Connection | Path | Key | Result |
|---|---|---|---|---|
| DB_PASSWORD | vault-prod | secret/data/payments/billing | password | resolved |

## Passthrough

Some tools talk to the backend themselves. With a passthrough reference the job receives a credential for its own identity:

```yaml
external-secrets:
  VAULT_TOKEN:
    connection: vault-prod
    passthrough: true
```

- **Vault**: the job receives a child token of Gitea's login token. It expires at the job's maximum run time and is revoked when the job ends.
- **AWS**: the job receives `VAULT_TOKEN_AWS_ACCESS_KEY_ID`, `VAULT_TOKEN_AWS_SECRET_ACCESS_KEY` and `VAULT_TOKEN_AWS_SESSION_TOKEN` (prefixed with the reference name). STS credentials cannot be revoked, so they expire at the job's maximum run time, at most 12 hours. Passthrough is refused if `ENDLESS_TASK_TIMEOUT` is under 15 minutes.

Passthrough needs a grant with **Allow passthrough**.

## Fork pull requests

Pull requests from forks never receive external secrets, the same as stored secrets. Gitea contacts no backend, the names are absent from `secrets`, and the job still runs. Its summary lists the references as "skipped: fork pull request". `pull_request_target` workflows need a grant with **Allow pull_request_target**.

## Limits

- Masking works on exact values. A value that a step transforms (for example base64-encodes) is not masked.
- Rotating a secret does not change it in jobs that are already running.
- There is no version pinning: every job reads the latest version.

## Audit log

Connection and grant changes, and every resolution, denial, failure, skip, lease and passthrough are recorded in the audit log. Events never contain values or tokens.

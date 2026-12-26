# Contract: Backend Identity

What a backend administrator configures, and what Gitea guarantees. This is also the source for the setup chapters of the user documentation (FR-045).

## Token

Issuer: `<ROOT_URL>api/actions/secrets-oidc`, RS256, valid for 5 minutes. Jobs cannot obtain a token from this issuer. Tokens that jobs request for themselves use `<ROOT_URL>api/actions/oidc` and another key.

| Claim | Content |
|-------|---------|
| `sub` | `repo:<owner>@<owner id>/<repo>@<repo id>:environment:<name>` for a verified environment, otherwise `…:no-environment` |
| `aud` | the connection's audience; default is the endpoint for Vault and `sts.amazonaws.com` for AWS |
| `repository`, `repository_id`, `repository_owner`, `repository_owner_id` | the repository the run belongs to |
| `environment` | only if a grant verified it against a protected ref; otherwise absent |
| `run_id`, `run_attempt`, `job_id` | the job attempt |
| `ref`, `sha`, `event_name` | from the run |
| `connection` | connection name |
| `purpose` | `resolve`, or `test` for a connection test, where the run, attempt and job IDs are `0` |
| `https://aws.amazon.com/tags` | AWS only: `repository_id`, `run_id` and, if verified, `environment` |

Bind policies to IDs. Names can be reused after a rename. All claim values are strings, except the AWS tags object.

## Vault with JWT

```shell
vault auth enable jwt
vault write auth/jwt/config \
  oidc_discovery_url="https://gitea.example.com/api/actions/secrets-oidc" \
  bound_issuer="https://gitea.example.com/api/actions/secrets-oidc"

vault policy write payments - <<'HCL'
path "secret/data/payments" { capabilities = ["read"] }
HCL

vault write auth/jwt/role/payments - <<'JSON'
{
  "role_type": "jwt",
  "user_claim": "sub",
  "bound_audiences": ["https://vault.example.com"],
  "bound_claims": {"repository_id": "42"},
  "claim_mappings": {"repository_id": "repository_id", "run_id": "run_id", "environment": "environment"},
  "token_type": "service",
  "token_policies": ["payments"],
  "token_ttl": "15m",
  "token_max_ttl": "4h"
}
JSON
```

Gitea requires:
- `claim_mappings` for `repository_id`, `run_id` and, if environments are used, `environment`. Without them reads could not be attributed, so the connection is rejected. If Vault rejects a login because `environment` is absent, use a separate role without that mapping for unrestricted grants.
- An initial token lifetime of at most 1 hour. `token_max_ttl` should cover the longest job that uses leases.
- Policies that allow only `read` or `list`, only on paths covered by the Gitea grant. Vault's unmodified `default` policy may stay attached; Gitea needs it to inspect, renew and revoke its own token.

## Vault with AppRole

The AppRole needs only `update` on `auth/token/create/<token role>`, plus the `default` policy. The connection's `role` names the token role:

```shell
vault write auth/token/roles/gitea-jobs \
  allowed_policies="default" allowed_entity_aliases="gitea-repo-*" \
  orphan=true renewable=true token_type=service token_explicit_max_ttl=4h
```

Gitea requests a 15 minute lifetime and renews only while a lease is needed. For passthrough, add the passthrough policy to `allowed_policies`.

For each repository, create an entity with the read policy and an alias on the token auth mount:

- `gitea-repo-<repository id>`
- `gitea-repo-<repository id>-env-<environment>` for a verified environment

A repository without a prepared entity gets no access.

## AWS

- `web_identity`: register the issuer as an IAM OIDC provider and allow `sts:AssumeRoleWithWebIdentity` and `sts:TagSession`, with a condition on `sub`. AWS must be able to reach the issuer.
- `access_key`: give the user only `sts:AssumeRole` and `sts:TagSession` on the role. In the role's trust policy, require `aws:RequestTag/repository_id`.
- The role allows `secretsmanager:GetSecretValue`, and `kms:Decrypt` if the secrets use a customer-managed key.

Gitea adds a session policy limited to the secrets the job references, including decryption through Secrets Manager only. CloudTrail shows the session name `gitea-repo-<id>-run-<id>-<attempt>` on every read.

## Passthrough (Vault only)

Name a policy on the grant that allows only `read` or `list` on the grant's paths. The job role must include that policy, and additionally allow `update` on `auth/token/create` and `auth/token/renew-accessor`. Gitea creates a child token with only the named policy, without `default`. Policies inherited from the entity also apply and must stay within the passthrough paths.

## Permission check

| Token | Allowed permissions |
|-------|---------------------|
| Job identity | `read`, `list` on granted paths; the rules of Vault's built-in `default` policy; `update` on the two passthrough management paths |
| Passthrough | `read`, `list` on passthrough paths only |

`deny` rules are always accepted. Any other rule, a root token, or an unreadable permission list makes Gitea revoke the token and refuse. A Vault rule is covered if every path it can match is matched by a grant pattern: `+` corresponds to `*`, and a trailing `/*` to `/**`. A Vault prefix rule that does not end at a segment boundary, such as `secret/data/pay*`, is never covered.

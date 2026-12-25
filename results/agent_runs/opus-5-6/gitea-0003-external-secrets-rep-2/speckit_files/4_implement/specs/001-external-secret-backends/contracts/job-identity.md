# Contract: Job Identity

A signed JWT that Gitea presents to a backend when resolving a job's references. Jobs never receive it.

## Endpoints

Public, and available while `[actions] EXTERNAL_SECRETS` is on:

| Path | Content |
|---|---|
| `/api/actions/external-secrets/.well-known/openid-configuration` | Discovery document |
| `/api/actions/external-secrets/jwks` | Public key |

There is no token endpoint. The signing key is separate from the one for `/api/actions/oidc`, stored as `jwt/actions_external_secrets.pem` in the application data path. As with the existing key, several instances must share that directory. Backends that cannot reach Gitea can be given the public key.

## Token

Signed with RS256 and valid for 5 minutes. A new one is made for each login.

| Claim | Value |
|---|---|
| `iss` | `<AppURL>api/actions/external-secrets` |
| `aud` | `<iss>/<connection UUID>` |
| `sub` | Below |
| `purpose` | `resolve` or `passthrough` |
| `environment` | Only when an environment grant applied. The name as entered in the grant |
| `job`, `job_id` | Job name in the workflow, and its ID |
| All others | Same names and meaning as `/api/actions/oidc`: `repository`, `repository_id`, `repository_owner`, `repository_owner_id`, `ref`, `ref_type`, `ref_protected`, `event_name`, `run_id`, `run_attempt`, `actor`, `sha`, `workflow_ref`, ... |

**Subject**

| Grant | `sub` |
|---|---|
| Environment | `repository_owner_id:<id>:repository_id:<id>:environment:<name>` |
| Repository or all repositories | `repository_owner_id:<id>:repository_id:<id>:ref:<ref>` |

IDs keep the subject stable when a repository is renamed, and different when one is recreated.

## Separation from job tokens

- `/api/actions/oidc/token` refuses (401) an audience that starts with `<AppURL>api/actions/external-secrets`, compared case-insensitively.
- Issuer and signing key differ, so a backend set up for one cannot verify the other.

## Vault

```shell
vault write auth/jwt/config \
  oidc_discovery_url="https://gitea.example.com/api/actions/external-secrets" \
  bound_issuer="https://gitea.example.com/api/actions/external-secrets"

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

`claim_mappings` fails the login if a mapped claim is missing, so map `environment` only in roles for environment grants. Roles need Vault's `default` policy, which lets Gitea renew and revoke its own session.

## AWS

Create an IAM OIDC provider for the issuer with the audience shown by Gitea, then a role with this trust condition. AWS must be able to reach the issuer over public HTTPS.

```json
{
  "StringEquals": {
    "gitea.example.com/api/actions/external-secrets:aud": "<audience shown by Gitea>",
    "gitea.example.com/api/actions/external-secrets:sub": "repository_owner_id:5:repository_id:42:environment:production"
  }
}
```

For a repository grant, use `StringLike` with `...:repository_id:42:ref:*`. The role session name is `gitea-<repository id>-<run id>-<job id>`.

`purpose` cannot be checked by AWS, so passthrough must use its own role, which Gitea enforces per connection.

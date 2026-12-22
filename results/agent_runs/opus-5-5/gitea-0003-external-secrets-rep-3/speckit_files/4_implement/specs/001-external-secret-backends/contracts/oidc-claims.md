# Contract: Per-job identity token and backend exchange

## Token

The token is signed by the existing Actions OIDC key, `services/actions.OIDCSigningKey`, with RS256. Issuer: `{ROOT_URL}api/actions/oidc`. JWKS: `{issuer}/jwks`.

| Claim | Value |
|---|---|
| `aud` | The connection's normalized endpoint, for example `https://vault.example.com:8200` or `https://secretsmanager.eu-west-1.amazonaws.com` |
| `exp` | `iat` + 5 min, the existing value, always shorter than the job time limit |
| `sub` | Unchanged existing format: `repo:{owner}@{ownerID}/{repo}@{repoID}:ref:{ref}`, or `:pull_request` |
| existing claims | `repository`, `repository_id`, `repository_owner`, `repository_owner_id`, `ref`, `ref_type`, `ref_protected`, `event_name`, `workflow`, `workflow_ref`, `job_workflow_ref`, `run_id`, `run_attempt`, `actor`, … |
| **`environment`** (new) | The evaluated job `environment` name. Omitted when the job has none. |
| **`fork`** (new) | `"true"` when `run.IsForkPullRequest`, otherwise `"false"` |

The two new claims are added to `oidcClaims` and so also appear in tokens from the existing `id-token` endpoint. That change is backward compatible: it adds claims and changes no existing values. `OIDCClaimsSupported()` lists them automatically.

The token is never sent to job steps. The only path from a backend credential to a job is passthrough.

## Vault exchange

The examples show the backend calls Gitea makes. Every call goes through the egress policy client.

```text
POST {endpoint}/v1/auth/{auth_mount}/login     {"role": "<role>", "jwt": "<token>"}  [X-Vault-Namespace]
GET  {endpoint}/v1/{path}[?version=N]          X-Vault-Token
PUT  {endpoint}/v1/sys/leases/renew            {"lease_id": "...", "increment": <s>}
POST {endpoint}/v1/auth/token/renew-self       {"increment": "<s>"}
POST {endpoint}/v1/auth/token/revoke-self
GET  {endpoint}/v1/sys/health                  (health check, no token)
```

Gitea reads the key as follows:

- If `data.data` and `data.metadata` are present, the response is KV v2 and the key is read from `data.data[key]`.
- Otherwise the key is read from `data[key]`.
- A non-empty `lease_id` marks a dynamic lease.

Gitea maps errors as follows:

- 403 → `denied_by_backend`
- 404 → `not_found`, or `version_unavailable` when a version is pinned. A KV v2 response with `metadata.destroyed` or `deletion_time` set also means `version_unavailable`.
- A missing key → `key_not_found`

Recommended Vault role, documented in quickstart and user docs:

```hcl
bound_audiences   = ["https://vault.example.com:8200"]
user_claim        = "sub"
bound_claims_type = "glob"
bound_claims      = { repository = "acme/payments-api", fork = "false" }
token_ttl         = "1h"   # at or below the job time limit; required for passthrough
token_policies    = ["payments-read"]
```

## AWS exchange

```text
sts:AssumeRoleWithWebIdentity  RoleArn=<role_arn> WebIdentityToken=<token> RoleSessionName=gitea-<runID>-<jobID> DurationSeconds=min(remaining,3600)
secretsmanager:GetSecretValue  SecretId=<path> [VersionId=<version>]
```

When a key is given, Gitea parses `SecretString` as a JSON object and returns the key's value. With no key, it returns the whole `SecretString`.

Gitea maps errors as follows:

- `AccessDenied*` → `denied_by_backend`
- `ResourceNotFoundException` → `not_found`, or `version_unavailable` when a version is pinned
- A missing key → `key_not_found`

For passthrough, the value is `{"AccessKeyId":…,"SecretAccessKey":…,"SessionToken":…,"Expiration":…}`. It is refused when the remaining job time is under 15 minutes.

IAM trust policy: the OIDC provider's URL is the Gitea issuer and its audience is the connection endpoint. Conditions on `{issuer-host}:sub`, and on `:aud` with the endpoint, restrict which repository can assume the role.

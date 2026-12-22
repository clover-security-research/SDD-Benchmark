# Contract: Job identity and outbound backend calls

## OIDC token minted for each job

The token is produced by the existing `createOIDCClaims` in `services/actions/oidc.go`. The issuer is `<ROOT_URL>api/actions/oidc`, the signing algorithm is RS256, and the JWKS is at `<issuer>/jwks`. Gitea mints it on the server for each job and connection. It is valid for 5 minutes and is only sent to the backend's login endpoint.

These claims are added and also advertised in `claims_supported`:

| Claim | Value |
|---|---|
| `environment` | Evaluated job `environment` name. Omitted if the job declares none |
| `job_id` | Gitea run-job ID |

Existing claims that backends should bind to:

- `repository_id`, the stable identity;
- `repository_owner_id`;
- `ref`, `ref_protected` and `event_name`;
- `workflow_ref` and `job_workflow_ref`;
- `sub`, which has the form `repo:<owner>@<ownerID>/<repo>@<repoID>:ref:<ref>`.

`aud` is set to the connection's `audience`.

## Vault (`type: vault`)

| Purpose | Call | Notes |
|---|---|---|
| Login | `POST {endpoint}/v1/auth/{auth_mount}/login` `{"role", "jwt"}` | The role comes from the grant, or else the connection. Fails if `auth.lease_duration` exceeds the job's maximum run time |
| Extend to deadline | `POST /v1/auth/token/renew-self` `{"increment": "<deadline-now>s"}` | Only when the job has leases or passthrough |
| Read | `GET /v1/{path}` | KV v2 is detected by `data.data` together with `data.metadata`. A `lease_id` in the response means the secret is leased |
| Renew lease | `PUT /v1/sys/leases/renew` `{"lease_id", "increment"}` | Called by the sweep. Allowed by Vault's default policy |
| Passthrough | `POST /v1/auth/token/create` `{"ttl", "explicit_max_ttl", "no_parent": false}` | The token is a child of the login token. Needs the `auth/token/create` capability |
| Revoke at job end | `POST /v1/auth/token/revoke-self` | Also revokes the child leases and the passthrough token |
| Revoke after restart | `PUT /v1/sys/leases/revoke` `{"lease_id"}` | Optional capability; without it the lease expires at the job deadline |
| Health | `GET /v1/sys/health` | Any HTTP response means reachable |

Headers are `X-Vault-Token` and, when a namespace is set, `X-Vault-Namespace`.

Recommended role, which the docs will cover:

```hcl
# vault write auth/jwt/role/payments-api
#   role_type=jwt user_claim=sub bound_audiences=https://vault.example.com
#   bound_claims='{"repository_id":"42","ref_protected":"true"}'
#   token_policies=payments-api token_ttl=1h token_max_ttl=3h
path "secret/data/payments/*"          { capabilities = ["read"] }
path "database/creds/payments"         { capabilities = ["read"] }
path "sys/leases/revoke"               { capabilities = ["update"] }  # optional: revoke after Gitea restart
path "auth/token/create"               { capabilities = ["update"] }  # only if passthrough is granted
```

## AWS Secrets Manager (`type: aws-secrets-manager`)

| Purpose | Call | Notes |
|---|---|---|
| Login | STS `AssumeRoleWithWebIdentity` (`RoleArn`, `WebIdentityToken`, `RoleSessionName=gitea-<repoID>-<runID>-<jobID>`, `DurationSeconds=900`) | Unsigned call. The session name lets CloudTrail attribute each job |
| Read | `secretsmanager:GetSecretValue` (`SecretId=path`) | Always the latest version (FR-016). `key` picks a field from a JSON `SecretString` |
| Passthrough | STS as above with `DurationSeconds=min(ENDLESS_TASK_TIMEOUT, 12h)` | Cannot be revoked and expires at the job deadline. Refused if the job maximum is under 15 minutes |
| Health | HTTPS request to `secretsmanager.<region>.amazonaws.com`, or to the endpoint override | Any HTTP response means reachable |

The IAM role trusts an IAM OIDC identity provider whose URL is Gitea's issuer (`<ROOT_URL>api/actions/oidc`). The trust policy has conditions on `<issuer-host>/api/actions/oidc:aud` and `:sub`. AWS fetches the issuer's discovery document and JWKS itself, so the issuer must be reachable from AWS over public HTTPS.

## Network policy (applies to every call above)

- The transport is `egress.NewSecretBackendPolicy().NewHTTPTransport()`. It reuses the `[security]` `EGRESS_MODE` and `ALLOWED_HOST_LIST` settings and checks every dial against them.
- Gitea does not follow redirects to another host, and it re-checks every redirect target against the policy.
- A blocked call shows up as `blocked` in health, or as `backend unreachable (blocked by network policy)` in job errors.
- Gitea caps each response body at `64 * 1024` bytes and never logs or shows response bodies.
- All calls for one job share a 3-second budget.

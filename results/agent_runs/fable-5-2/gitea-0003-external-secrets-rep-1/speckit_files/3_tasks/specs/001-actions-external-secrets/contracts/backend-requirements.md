# Contract: What Gitea Requires From and Sends To a Backend

What the backend owner configures, and every call Gitea makes. Gitea makes no other call. All calls go through the instance's outbound network policy, follow no redirect, and never use the connection credential to read a secret.

## HashiCorp Vault

### Backend owner sets up

1. A JWT auth mount that trusts Gitea's Actions issuer `<gitea-url>/api/actions/oidc`, by discovery URL or by its public key.
2. A role on that mount with:
   - `role_type` `jwt`
   - `user_claim` `repository_id` (or `repository`, or `sub`)
   - `bound_audiences` containing the connection's audience
   - `bound_claims` with `repository_owner_id` set to the organization's ID
   - a service token type, and a token TTL or period of at most 300 seconds
   - policies that decide, per repository, which paths may be read
3. An AppRole for Gitea whose policy allows only: read on the JWT role, update on `auth/token/renew-accessor`, `auth/token/revoke-accessor` and `sys/leases/renew`.

Gitea refuses to save a connection whose role does not meet item 2.

### Calls

| When | Call | Authenticated as |
|---|---|---|
| save, health check | `GET sys/health` | nobody |
| save, health check, before the calls below marked AppRole | `POST auth/<approle_mount>/login` | AppRole credential |
| save | `GET auth/<jwt_mount>/role/<jwt_role>` | AppRole |
| job start | `POST auth/<jwt_mount>/login` with a Gitea-signed identity token for the job | the token itself |
| job start, once per distinct path | `GET <path>` | the job's Vault token |
| job start, when no value was leased | `POST auth/token/revoke-self` | the job's Vault token |
| every minute while a job with leases runs | `POST auth/token/renew-accessor`, `POST sys/leases/renew` | AppRole |
| job end, grant removed, connection deleted | `POST auth/token/revoke-accessor` | AppRole |

### Identity the backend sees

The identity token carries the claims of Gitea's Actions ID tokens, among them `repository`, `repository_id`, `repository_owner`, `repository_owner_id`, `run_id`, `ref`, `event_name` and `job_workflow_ref`. Vault's audit log records the entity alias chosen by `user_claim`.

## AWS Secrets Manager

### Backend owner sets up

1. An IAM role whose permission policy allows `secretsmanager:GetSecretValue`, with conditions on `aws:PrincipalTag/gitea-repository-id` (or `gitea-repository`) to decide per repository.
2. A trust policy on that role allowing Gitea's IAM user `sts:AssumeRole` and `sts:TagSession`.
3. An IAM user for Gitea with an access key and no permission other than assuming that role. It must have no Secrets Manager permission.

### Calls

| When | Call | Authenticated as |
|---|---|---|
| save, health check | `sts:GetCallerIdentity` | connection access key |
| save | `sts:AssumeRole` with session tags, as a probe; the result is discarded | connection access key |
| job start | `sts:AssumeRole` with the tags and session name below, 900 seconds, and a session policy allowing only `secretsmanager:GetSecretValue` | connection access key |
| job start, once per distinct path | `secretsmanager:GetSecretValue` for the current version | the job's session |

### Identity the backend sees

| Attribute | Value |
|---|---|
| session tag `gitea-repository-id` | repository ID |
| session tag `gitea-repository` | `owner/name` |
| session tag `gitea-run-id` | run ID |
| role session name | `gitea-repo-<repository id>-run-<run id>`, visible in the CloudTrail principal ARN |

Session credentials stay in Gitea and are dropped when the job's values have been read.

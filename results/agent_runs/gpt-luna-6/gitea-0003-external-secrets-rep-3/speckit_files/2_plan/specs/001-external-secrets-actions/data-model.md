# Data Model: External Secrets for Actions

## Backend connection

Organization-owned provider configuration; never a Gitea workflow secret.

| Field | Type | Rules |
|---|---|---|
| `id` | int64 | Primary key. |
| `owner_id` | int64 | Required organization ID; must reference an organization. |
| `name` | string | Required, unique within the organization, normalized for lookups. |
| `provider` | enum | `vault` or `aws_secrets_manager` in the initial release. |
| `endpoint` | string | Required HTTPS Vault URL; AWS uses region and its provider endpoint. Reject unsupported schemes and credentials embedded in URLs. |
| `region` | string | Required for AWS; unused for Vault. |
| `auth_config` | provider config | Vault: JWT auth mount, role and optional namespace. AWS: IAM role ARN and audience. Configuration contains no reusable provider credential. |
| `policy_mode` | enum | `all_repositories`, `selected_repositories`, or `selected_environments`. |
| `status` | enum | `active` or `revoked`; only active connections may be resolved. |
| `health_status` | enum | `unknown`, `reachable`, or `unreachable`; does not claim secret-path authorization. |
| `health_checked_at` | timestamp | Most recent connection reachability check, if any. |
| `health_error_code` | enum/string | Sanitized category only; never raw response body, token, or credential. |
| `generation` | int64 | Incremented transactionally when config/policy changes or a known provider invalidation is received; separates cache generations across Gitea processes. |
| `revoked_at` | timestamp | Set when the connection is removed; empty while active. |
| timestamps | created/updated | XORM managed timestamps. |

**Relationships**: One organization owns many connections. A connection has one policy mode and zero or more `ExternalSecretGrant` rows. Deleting a connection marks it revoked and timestamps the change so it cannot be used by new resolutions while preserving resolution history and lease cleanup references.

**Validation**: Only organization owners may create or update it. Names are unique per organization. Endpoint validation checks HTTPS, provider-specific URL/region rules, and the instance egress policy before save. Role/audience configuration is required for federated auth. `EXTERNAL_SECRETS_ENABLED=false` rejects management and resolution operations.

## External secret grant

Normalized connection usage policy; avoid serializing repository lists into a database text field.

| Field | Type | Rules |
|---|---|---|
| `id` | int64 | Primary key. |
| `connection_id` | int64 | Required connection reference. |
| `repository_id` | int64 | Required for repository and environment grants; zero only for whole-organization grants if represented explicitly. |
| `environment` | string | Required for `selected_environments`; compared to the resolved job environment using the Actions environment identity rules. |
| `grant_type` | enum | `repository` or `environment`; connection policy mode determines valid rows. |

**Validation**: `all_repositories` has no grant rows. `selected_repositories` contains one or more repositories owned by the connection's organization. `selected_environments` contains repository/environment pairs; jobs without a matching environment are denied. Policy changes and connection generation increment occur in one transaction.

## Workflow external-secret declaration

Request parsed from job workflow YAML; retained with the job workflow payload and materialized as a resolution record when the job starts.

| Field | Type | Rules |
|---|---|---|
| `alias` | string | Valid Actions secret name; unique per job and must not collide with stored or inherited secret names. |
| `connection` | string | Resolves only within the workflow repository's organization. |
| `path` | string | Required for `mode: value`; may contain supported `${{ github.* }}` and `${{ inputs.* }}` expressions. Expanded path is validated and never falls back to a broader read. |
| `key` | string | Required for `mode: value`; selects one scalar value from the provider response. |
| `mode` | enum | `value` by default or `passthrough`. Passthrough is limited to the connection's provider role policy and job identity; provider-specific output names are defined in the workflow contract. |

The job parser rejects malformed mappings, unsupported expressions, duplicate aliases, missing value-mode keys, and invalid names before dispatch. An unknown connection or denied policy fails the affected job closed before provider access.

## Resolution event

Persisted per declared reference to support auditing and the server-generated job summary. This record contains metadata only.

| Field | Type | Rules |
|---|---|---|
| `id` | int64 | Primary key. |
| `connection_id` / `connection_name` | int64/string | Identify the connection even if later renamed/revoked. |
| `repository_id` / `repository_name` | int64/string | Acting repository identity. |
| `environment` | string | Acting job environment, empty if the job has none. |
| `run_id`, `job_id`, `task_id` | int64 | Actions run and attempt context. |
| `alias`, `path`, `key` | string | Requested reference metadata; never a value. Passthrough records the connection and mode instead of a secret key. |
| `outcome` | enum | `resolved`, `denied`, or `failed`. |
| `cache_result` | enum | `hit`, `miss`, or `not_applicable`. |
| `lease_used` | bool | Whether the provider returned a lease for the request. |
| `error_code` | enum/string | Sanitized failure reason; no provider response body or authentication details. |
| `created_unix` | timestamp | Resolution time. |

Write a corresponding structured event through `services/audit` for reviewer visibility. A successful value is held only in request memory/cache and `Task.Secrets`; it is not included in either record.

## Lease

Persisted provider lease state for an active Actions task. AWS Secrets Manager reads normally produce no lease; AWS passthrough is tracked by credential expiry instead.

| Field | Type | Rules |
|---|---|---|
| `id` | int64 | Primary key. |
| `connection_id`, `run_id`, `job_id`, `task_id` | int64 | Bind lease lifecycle to the connection and active job. |
| `provider_auth_handle_ciphertext` | string | Authenticated-encrypted short-lived Vault token if required to renew or release the lease. Never returned to the runner or API. |
| `provider_lease_id_ciphertext` | string | Authenticated-encrypted lease identifier using the configured Gitea secret key; do not use the legacy unauthenticated CFB helper. Never returned to the runner or API. |
| `expires_at` | timestamp | Provider expiry used to schedule renewal or release. |
| `renewable` | bool | Mirrors provider lease capability. |
| `state` | enum | `active`, `release_pending`, `released`, `expired`, or `revoked`. |

**State transitions**: `active` renews before expiry while the task is active. Job completion/cancellation moves it to `release_pending`, then `released` after provider confirmation. Failed cleanup remains retryable. A revoked/expired lease is never reused. On task abandonment, the existing Actions cleanup flow requests release; after restart the persisted lease row lets the worker resume cleanup.

## Runtime cache entry

Process-local and bounded; not a database model.

| Field | Type | Rules |
|---|---|---|
| `connection_id`, `generation` | int64 | Cache namespace and invalidation generation. |
| `path`, `key` | string | Exact normalized reference; no prefix or broader-path lookup. |
| `value` | bytes/string | Memory only; never logged or serialized. |
| `expires_at` | timestamp | At most 60 seconds after resolution. |

Authorization and fork-job checks run before every cache lookup. Cache hits return a value only to the authorized requesting task and create a new resolution/audit event.

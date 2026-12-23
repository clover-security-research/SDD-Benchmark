# Data Model: Actions External Secrets

## Backend connection

An organization-owned provider connection with a stable ID and unique name within its organization.

| Field | Description | Validation |
|---|---|---|
| `ID` | Primary identifier | Database generated |
| `OwnerID` | Organization owner ID | Must reference an organization |
| `Name` | Workflow-facing connection name | Required; unique per organization; normalized for lookup |
| `Provider` | `vault` or `aws_secrets_manager` | Must be supported and enabled by the instance |
| `Endpoint` | Vault URL or AWS service endpoint/region configuration | HTTPS only outside explicitly allowed local test setups; must pass egress policy |
| `AuthMethod` | Provider authentication mode | Vault token auth or AWS assume-role auth in the initial release; AWS role trust must allow session tagging |
| `AuthDataEncrypted` | Encrypted provider auth material | Vault token or optional AWS source credentials; AWS role ARN/region are non-secret connection settings. Never returned in API/UI or logged; encrypt with the existing Gitea secret key |
| `PassthroughEnabled` | Whether a job may request a scoped provider credential | Defaults to `false`; only organization owners can change it |
| `HealthStatus` | `unknown`, `healthy`, or `unhealthy` | Updated by save-time validation and periodic health checks |
| `HealthCheckedAt` | Last provider connectivity/auth check time | Nullable until first check |
| `CreatedUnix`, `UpdatedUnix` | Audit timestamps | Managed by XORM |

The connection belongs to one organization. Deleting it disables future reads and starts lease cleanup for associated active jobs; already-delivered values cannot be retracted.

## Usage policy

Policy is attached to a connection and is evaluated before provider access and before secret delivery.

| Field | Description | Validation |
|---|---|---|
| `ConnectionID` | Parent connection | Required foreign key |
| `RepositoryMode` | `all` organization repositories or `selected` repositories | Required; selected mode must include at least one repository |
| `RepositoryIDs` | Selected organization repository IDs | Every repository must belong to the connection's organization; deleted/transferred repositories cease to qualify |
| `EnvironmentMode` | `all` environments or `selected` environments | Required; selected mode must include at least one environment |
| `EnvironmentNames` | Selected Actions environment names | Exact, case-insensitive comparison after normalization; a job without a matching environment is denied when restricted |
| `UpdatedUnix` | Policy update time | Used for audit and cache invalidation |

Provider-side permissions continue to govern which paths and keys the connection identity may read. Gitea does not broaden those permissions.

## Workflow secret reference

A job-level declaration parsed from `jobs.<job_id>.external-secrets`.

| Field | Description | Validation |
|---|---|---|
| `Alias` | Name exposed under the job's `secrets` context | Must be a valid secret identifier; case-normalized; must not collide with a supplied secret or generated token |
| `ConnectionName` | Organization connection to use | Must resolve to a connection owned by the repository organization |
| `Path` | Provider path or AWS SecretId | Required after evaluating supported dispatch-time expressions; reject empty paths and unsupported expression contexts |
| `Key` | Field within the provider response | Required; must be present in provider response; for AWS, select a field from a JSON `SecretString` |
| `Version` | Explicit provider version selector | Not supported in this release; any attempt is a validation error |

References are workflow inputs, not persistent secret values. The workflow definition remains in its normal repository revision and job payload records.

## Passthrough request

Optional job-level `external-secrets.passthrough` connection request. It is valid only when the connection's `PassthroughEnabled` flag is true and the same repository/environment/fork/instance checks pass as for value resolution. A job may request one passthrough connection in this release. The resulting Vault child token or AWS STS credential tuple is scoped to that job and kept only in its secret payload; encrypted lease/session metadata supports lifecycle management.

## Resolved secret

A transient `{alias, value}` pair included only in the runner task payload for the authorized job. The implementation must register each value with the runner's log masker as it does for other Actions secrets. It is not saved in the Gitea-managed secret table, task/job rows, logs, audit metadata, or cache for leased values. A static value may be kept in process memory up to the configured cache TTL, keyed by connection ID, evaluated path, and key; policy is re-checked before each delivery.

## Job lease

Durable control metadata for a provider-issued lease or passthrough credential. It is associated with exactly one Actions job and connection.

| Field | Description | Validation |
|---|---|---|
| `ID` | Primary identifier | Database generated |
| `RunJobID` | Requesting Actions job | Required and indexed; multiple distinct leases may belong to one job, but no lease may be shared across jobs |
| `ConnectionID` | Provider connection used | Required foreign key |
| `ProviderLeaseIDEncrypted` | Encrypted opaque provider lease/token handle needed for lifecycle calls | Encrypted at rest; never delivered in audit metadata |
| `ExpiresUnix` | Provider lease/session expiry | Required for leased credentials |
| `Renewable` | Whether provider permits renewal | Set from provider response |
| `State` | `active`, `released`, `revoked`, `expired`, or `failed` | Terminal states cannot return to active |
| `UpdatedUnix` | Last successful lifecycle update | Used by renewal and cleanup workers |

State flow: `active` → `released` on job completion, `revoked` on known invalidation/cancellation when supported, `expired` at provider expiry, or `failed` when renewal fails. Renewal is attempted only while the job remains active; failure is surfaced to the job and never causes a stale-value fallback.

Passthrough grants use the same per-job lease/session record and standard provider credential secret names. AWS credentials are a short-lived STS tuple; Vault passthrough is a short-lived child token. They are never reused across jobs.

## Resolution event

Use the existing audit event model rather than creating a second event table. Record organization, connection, repository, environment, job, reference path/key, provider, cache result, lease action, and outcome. Do not include resolved values, provider credentials, child tokens, AWS session credentials, or raw lease handles. Connection/policy changes and denied management attempts are recorded with the acting user and a redacted result.

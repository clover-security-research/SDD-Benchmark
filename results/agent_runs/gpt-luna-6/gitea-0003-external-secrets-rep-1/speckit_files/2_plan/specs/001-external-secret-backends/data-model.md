# Data Model: External Secret Backends for Actions

This design adds relational records using Gitea's XORM models and the repository's versioned migration process. Names and identifiers are metadata; secret values are never stored in these records.

## Backend connection

An organization-owned provider configuration.

| Field | Type | Rules |
|---|---|---|
| ID | integer | Primary key. |
| OwnerID | integer | Organization user ID; indexed. |
| Name | string | Required and unique within the organization; used by workflow references. |
| Provider | enum | `vault` or `aws-secrets-manager`. |
| Endpoint | URL string | Required for Vault; HTTPS by default. AWS uses its regional service endpoint derived from configured region unless an approved custom endpoint is configured. |
| AuthConfig | encrypted JSON | Provider role, audience, Vault auth mount/namespace or AWS region/role ARN. Any sensitive fields are encrypted with Gitea's existing secret key and never returned after save. |
| PassthroughAllowed | boolean | Defaults false; validation permits true only for Vault connections with revocable, path-limited token roles. |
| Enabled | boolean | Defaults true after save; disabled connections cannot resolve references. |
| HealthStatus | enum | `unknown`, `healthy`, or `unavailable`; reports endpoint/auth reachability, not path authorization. |
| HealthCheckedAt | timestamp | Last completed health check. |
| CreatedByID / UpdatedByID | integer | Organization actors for audit traceability. |
| Created / Updated | timestamp | Standard model timestamps. |
| Deleted | timestamp or nullable marker | Tombstones a removed connection while active lease cleanup completes. |

## Usage policy grant

One allowed repository/environment/path combination for a connection. A request is allowed when at least one active grant matches all three dimensions; multiple grants are a union. `RepoID=0` means every organization repository, and an empty environment means any environment. A grant's path prefix matches only at a path segment boundary.

| Field | Type | Rules |
|---|---|---|
| ID | integer | Primary key. |
| ConnectionID | integer | Foreign identifier; indexed and owned by the same organization. |
| RepoID | integer | `0` for all repositories or a repository owned by the connection's organization. |
| Environment | string | Empty for all environments or an exact evaluated environment name. |
| PathPrefix | string | Required, normalized, and matched after workflow expression expansion. No `..`, wildcard, or prefix-overlap ambiguity. |
| CreatedByID / Created / Updated | actor and timestamps | Support policy change audit and review. |

## Secret reference

A declarative workflow object parsed from a normal job's `external-secrets` map. It is not copied into a separate persistent table. It contains:

- Secret name exposed through the standard Actions `secrets` context.
- Connection name.
- Backend path, with permitted job context or input expressions.
- Backend key/field.
- Optional request mode: resolved value (default) or passthrough credential bundle.

The parser validates identifier shape and required fields. Resolution expands expressions for the claimed job, rejects an empty/invalid result, normalizes the backend path, then verifies the grant before consulting a cache or contacting the backend.

## Job resolution record

A value-free record for job summary and access history. Do not store provider response bodies, errors containing provider data, authentication tokens, secret values, or resolved-value hashes.

| Field | Type | Rules |
|---|---|---|
| ID | integer | Primary key. |
| ConnectionID | integer | Connection identifier at resolution time. |
| RunID / JobID / TaskID | integer | Job/run identity for history and cancellation. |
| RepoID | integer | Requesting repository. |
| Environment | string | Evaluated environment name; empty if the job has none. |
| PathIdentifier | string | Expanded backend path for owner review. Never a value returned by the backend. |
| KeyIdentifier | string | Requested backend key/field. |
| Outcome | enum | `resolved`, `denied`, or `failed`. |
| ResolutionSource | enum | `backend`, `cache`, or `lease`. |
| FailureCategory | enum | Sanitized class such as `policy_denied`, `not_found`, `provider_unavailable`, or `invalid_reference`. No raw provider error text. |
| Created | timestamp | Resolution time. |

Denied and failed requests produce records without contacting an unauthorized backend. Job summaries use this record to list requested references and outcomes, never values.

## Lease / passthrough grant

Tracks a temporary provider credential or leased secret associated with one job. The encrypted handle may be used only for provider renewal/revocation and is not sent back in audit metadata.

| Field | Type | Rules |
|---|---|---|
| ID | integer | Primary key. |
| ConnectionID | integer | Parent connection. |
| RunID / JobID / TaskID | integer | Owning job identity. |
| RepoID / Environment | integer and string | Scope used during authorization. |
| PathPrefix | string | Effective path restriction for this lease/credential. |
| EncryptedHandle | encrypted string | Vault lease ID or provider revocation handle, encrypted at rest. |
| ExpiresAt / RenewAt | timestamps | Provider-returned lifetime; renewal time chosen before expiry. |
| Renewable | boolean | Provider capability. |
| State | enum | `active`, `renewal_failed`, `revoked`, `released`, or `expired`. |
| Created / Updated | timestamps | Lifecycle tracking. |

## State transitions

## Relationships

- One organization owns many backend connections.
- One connection has many usage-policy grants and zero or more job resolution records.
- One job resolution belongs to one connection and one Actions job; it may identify a lease created for that job.
- One lease belongs to one connection and one Actions job and is revoked/released when the job completes or its connection policy is invalidated.
- A workflow secret reference is stored in the repository workflow file and resolves to a connection by organization-scoped name; it is not copied into a separate database row.

```text
Connection: enabled -> disabled -> deleted/tombstoned
Health:     unknown -> healthy <-> unavailable
Resolution: requested -> resolved | denied | failed
Lease:      active -> renewed -> active
Lease:      active -> released | revoked | expired | renewal_failed
```

Policy changes apply to the next resolution, including already queued jobs. Every task performs fresh authorization before cache lookup. Disabling/deleting a connection or narrowing grants invalidates applicable cached entries and asks the provider to revoke active leases where supported. Active jobs with a failed renewal or an observed revocation are cancelled. Ordinary static value rotation is observed on the next backend read after cache expiry; values already delivered to a running process cannot be recalled.

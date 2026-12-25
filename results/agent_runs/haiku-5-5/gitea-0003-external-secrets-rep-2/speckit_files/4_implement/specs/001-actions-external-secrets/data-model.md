# Data Model: Actions External Secret Backends

**Date**: 2026-12-24 | **Plan**: [plan.md](plan.md) | **Research**: [research.md](research.md)

Persistence for this feature is five relational tables plus the existing audit table. Reference rows are keyed by run (see research.md, implementation decision 1). No table holds a resolved value or a plaintext credential. Table and column names are the proposed XORM mapping; the migration is the next after 369 (`modelmigration/migrations.go`).

## Entities

### SecretBackend (`secret_backend`)

An organization-level connection to an external secret store (spec "Secret backend connection").

| Field | Type | Rules |
|---|---|---|
| `ID` | int64 | Primary key |
| `OwnerID` | int64 | Organization that owns the connection; indexed; required |
| `Name` | string | Unique per owner; 1 to 64 characters; `[a-z0-9-]` |
| `Type` | enum | `vault` or `aws_secrets_manager` (FR-002) |
| `Endpoint` | string | HTTPS URL, well-formed, permitted by egress policy at save time (FR-004) |
| `AuthMethod` | enum | `approle` for Vault; `aws_iam_role` for AWS (FR-003); must match `Type` |
| `Region` | string | AWS only; required for `aws_secrets_manager` |
| `CredentialsEncrypted` | text | AppRole `role_id` and `secret_id`, or AWS role ARN and external ID; encrypted with `setting.SecretKey`; never returned (FR-005) |
| `PathRules` | JSON array of strings | Canonical path patterns; at least one rule required; `*` matches within one segment, `**` matches across segments (FR-007) |
| `UsagePolicy` | enum | `all_repos`, `selected_repos` or `environment_restricted` (FR-008) |
| `PassthroughEnabled` | bool | Default false; set only by an organization owner (FR-030); must be false for AWS in 1.29 (research R14) |
| `Generation` | int64 | Incremented on delete, policy change, path-rule change, passthrough change and revocation (research R6) |
| `HealthReachable` | bool | Result of the last health check (FR-006) |
| `HealthCheckedAt` | timestamp | Time of the last check |
| `HealthLastReachableAt` | timestamp, nullable | Time of the last successful check (spec "last reachable") |
| `HealthError` | string | Short, sanitized reason; no credential content; at most 256 characters |
| `Created`, `Updated` | timestamp | Standard XORM fields |

Indexes: unique `(OwnerID, Name)`.

Validation (at save, FR-004): endpoint scheme is `https`; host is non-empty; the egress policy check passes; `PathRules` entries are canonical (research R9).

Deletion removes the row's grants, leases and resolution rows as part of the same transaction (see State transitions).

### SecretBackendGrant (`secret_backend_grant`)

A repository, or a repository and environment, that the connection's usage policy permits (FR-008).

| Field | Type | Rules |
|---|---|---|
| `ID` | int64 | Primary key |
| `BackendID` | int64 | FK to `secret_backend.ID`; indexed |
| `RepoID` | int64 | Repository permitted; required |
| `EnvironmentName` | string | Empty for `selected_repos`; required for `environment_restricted`; the environment name the policy refers to (spec assumption) |

Indexes: unique `(BackendID, RepoID, EnvironmentName)`.

Rules: For `all_repos`, there are no grant rows. For `selected_repos`, one row per repository with an empty environment. For `environment_restricted`, one row per `(repository, environment)` pair. Only organization owners may write these rows (FR-009).

### SecretBackendLease (`secret_backend_lease`)

A time-limited credential issued by a backend for one job (spec "Lease"). Exists only while the job runs (plus a short window for release).

| Field | Type | Rules |
|---|---|---|
| `ID` | int64 | Primary key |
| `BackendID` | int64 | FK; indexed |
| `RunJobID` | int64 | The job the lease belongs to; indexed |
| `Kind` | enum | `read` (dynamic read) or `passthrough` (child token) |
| `ExternalLeaseID` | string | Backend's lease or token identifier; never the credential value |
| `ExpiresAt` | timestamp | Expiry as last reported by the backend |
| `RenewAfter` | timestamp | Next time the renewal pass should claim the row (a third of remaining TTL) |
| `State` | enum | `active`, `renewing`, `released`, `failed` |
| `Updated` | timestamp | Used by the claim |

Transitions: `active` → `renewing` (claim by conditional update, cron) → `active` (renewed) or `failed` (renewal refused; the job is cancelled). Any state → `released` on job completion, cancellation or cleanup. `released` rows are deleted by the cleanup task after one day.

### SecretBackendResolution (`secret_backend_resolution`)

One row per distinct reference of a job, for the job summary (FR-038). Holds no values.

| Field | Type | Rules |
|---|---|---|
| `ID` | int64 | Primary key |
| `RunJobID` | int64 | Indexed |
| `RunID` | int64 | Indexed, for listing a run's summary |
| `BackendID` | int64 | Connection name is shown from this row; the row keeps the name too |
| `ConnectionName` | string | Name at resolution time |
| `Path` | string | Canonical path; required |
| `Key` | string | Key within the path; required for JSON or KV secrets |
| `Outcome` | enum | `served`, `cached`, `refused`, `failed`, `passthrough` (FR-037) |
| `Source` | enum | `backend`, `cache`, `passthrough`, `none` (refused or failed before any read) |
| `Reason` | string | Short message, e.g. "connection is not available to this repository"; never a value |
| `Created` | timestamp | |

### SecretBackendReference (`secret_backend_reference`)

One row per distinct `secrets.ext(...)` call of a workflow run, from run creation until the jobs start. Keyed by run, not by job, because matrix and reusable-workflow expansion copy payloads into new job rows. Holds no values.

| Field | Type | Rules |
|---|---|---|
| `ID` | int64 | Primary key |
| `RunID` | int64 | The run; unique with `OpaqueName` |
| `OpaqueName` | string | `GITEA_EXT_<hex>`, a hash of the call; the name the workflow references |
| `ConnectionName` | string | Connection name from the call; required |
| `PathExpression` | string | Path expression as written; may include context or inputs; evaluated at job start (FR-013) |
| `Key` | string | Key within the secret; required (contracts/workflow-and-config.md) |
| `Passthrough` | bool | True for the four-argument form with `'passthrough'` |

Indexes: unique `(RunID, OpaqueName)`.

## Existing entities used

- **Run job and task**: `ActionRunJob`, `ActionTask` in `models/actions`. Used for the job's repository, environment name, trigger (`IsForkPullRequest`, `TriggerEvent`), and the job timeout that bounds passthrough TTL.
- **Organization**: `user_model.User` with organization type; owner check uses existing org-owner helpers.
- **Audit**: `audit_model.Action` and `Event` in `models/audit`. New actions are listed in contracts/audit-events.md.
- **Encryption**: `modules/secret` `EncryptSecret` and `DecryptSecret` with `setting.SecretKey`.

## Relationships

```text
Organization 1 ── * SecretBackend 1 ── * SecretBackendGrant
                         │ 1
                         ├── * SecretBackendLease ── * (ActionRunJob)
                         └── * SecretBackendResolution ── * (ActionRunJob)
```

Cascade on connection delete: grants, leases in `active` or `renewing` state are released (backend revocation attempted, best effort, outcome audited), and resolution rows are kept for the audit trail but detached from the connection with `BackendID = 0`.

## State transitions

**Connection**
- `created` (health pending) → `reachable` or `unreachable` after each health check (FR-006, SC-010).
- `unreachable` → `reachable` on a successful check; `reachable` remains usable when unreachable (spec edge case: health alone does not disable the connection).
- Any state → deleted: `Generation` increments; grants and leases are removed as described above; cache entries become unreachable immediately (FR-028).

**Policy or path change**: `Generation` increments in the same transaction as the change, so cached values that the new policy would refuse are not served (FR-028).

**Revocation observed** (backend refusal or revoked lease): `Generation` increments; the job is failed with a message naming the reference (FR-027, FR-025).

**Job lease**: see SecretBackendLease transitions above.

## Validation rules from requirements

| Rule | Source | Enforced in |
|---|---|---|
| Endpoint is HTTPS, well-formed, egress-permitted | FR-004 | Save path in `services/secrets/backend.go` |
| Credentials never returned after save | FR-005 | API response DTO omits the field |
| Path must match a path rule before any read | FR-007, FR-013 | `services/secrets/backend_policy.go` |
| Policy check before any cache or backend call | FR-010, FR-011 | `services/secrets/backend_resolve.go` |
| Owner-only management | FR-009, FR-040 | API and web handlers |
| Passthrough off by default; AWS refused in 1.29 | FR-030, R14 | Save path |
| Fork PR: no external values, no passthrough | FR-033, FR-034 | `services/actions/task.go` before resolution |
| No value in any row above | FR-016, FR-037, SC-008 | Schema has no value column; tests assert |

## Migration

One migration appended after 369, creating the five tables and their indexes with `SyncWithOptions` as `docs/guidelines-backend.md` requires for partial table migrations. The package follows the existing migration layout in `modelmigration/`. No existing table is altered.

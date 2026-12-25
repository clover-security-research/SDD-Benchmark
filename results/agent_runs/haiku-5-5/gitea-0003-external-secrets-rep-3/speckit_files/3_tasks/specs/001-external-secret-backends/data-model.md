# Data Model: External Secret Backends & Rotation for Actions

**Feature**: `001-external-secret-backends` | **Date**: 2026-12-24

Entities come from the spec's Key Entities. Storage is xorm models in `models/secret`, following `models/secret/secret.go` conventions. Resolved values are never stored in any table (FR-012).

## SecretBackendConnection

Table `secret_backend_connection`. Owned by an organization.

| Field | Type | Notes |
|-------|------|-------|
| `id` | int64 pk | Also the cache-key namespace |
| `owner_id` | int64, indexed, not null | Organization ID; connections are org-scoped only (spec Key Entities) |
| `name` | string, not null, unique per owner | Referenced by workflows |
| `type` | string, not null | `vault` in 1.29; `aws`, `azure`, `gcp` reserved for 1.30 (FR-002) |
| `address` | string, not null | Validated against the secret-backend egress policy on save (FR-004) |
| `credentials` | text | Encrypted with `secret_module.EncryptSecret`; never returned (FR-005) |
| `enabled` | bool, default true | Disabling a connection fails referencing jobs (spec Edge Cases) |
| `passthrough_enabled` | bool, default false | Off by default (FR-025) |
| `policy_type` | string, not null | `all_repos`, `selected_repos`, `environments` (FR-015) |
| `policy_repo_ids` | text (JSON array of int64) | Used when `policy_type = selected_repos` |
| `policy_environments` | text (JSON array of string) | Used when `policy_type = environments` |
| `health_status` | string | `unknown`, `reachable`, `unreachable` (FR-006) |
| `last_healthy_unix` | timestamp, nullable | Time of last successful check (FR-006) |
| `created_unix`, `updated_unix` | timestamp | Standard |

**Validation rules**

- `name` matches the same rules as Actions secret names (existing secret name validation in `models/secret`). Unique per owner.
- `type` is one of the enumerated values. Unknown values are rejected on save.
- `address` must parse as an absolute `https` URL, or `http` only where the egress policy allows it. Rejected addresses are not stored (FR-004).
- `policy_repo_ids` must reference repositories in the same organization. Otherwise rejected on save.
- `policy_environments` must be non-empty when `policy_type = environments`. Environment names are trimmed and compared exactly.

**State transitions**

- `enabled: true -> false` (disable): cache keys for the connection are deleted; new resolutions fail before any step runs (FR-021).
- Delete: cache keys deleted; referencing jobs fail with a message naming the connection; workflows are not edited (spec Edge Cases).
- Update of address, credentials or policy: cache keys deleted; takes effect for jobs starting after the save (FR-017, FR-021).
- `health_status` transitions on each periodic check (FR-006). It does not block resolution by itself; the next resolution determines the outcome.

## SecretBackendResolution

Table `secret_backend_resolution`. One row per reference resolved for one task. Contains no value.

| Field | Type | Notes |
|-------|------|-------|
| `id` | int64 pk | |
| `task_id` | int64, indexed | `ActionTask` ID |
| `job_id` | int64, indexed | Job summary read key |
| `connection_id` | int64, indexed | Connection that served the reference |
| `reference_name` | string | Name the job gives the value (FR-008) |
| `path` | string | Resolved path after context and input substitution. Path is not a secret; it is shown in the summary (FR-030) |
| `key` | string | Key within the path |
| `cache_outcome` | string | `hit` or `miss` (FR-030) |
| `lease_id` | string, nullable | Set when the backend issued a lease (FR-023). Used for release; not shown in UI |
| `lease_state` | string | `none`, `active`, `released`, `renew_failed` (FR-024) |
| `failed_reason` | string, nullable | Short message naming the reference or connection, no value (FR-014, SC-009) |
| `created_unix`, `updated_unix` | timestamp | |

**Validation rules**

- `failed_reason` must never contain a resolved value. It names the reference or connection only (SC-009).
- `path` is stored as resolved text. It must be checked to contain no value before write; this is a design rule, not a runtime check, because values are never inputs to path resolution (path templates use context and inputs only).

## Passthrough token

Not stored. Minted per job for a passthrough-enabled connection. Given to the job as one masked secret, named `EXTERNAL_SECRET_TOKEN_<CONNECTION>` (`plan.md`, Key Decisions). Its lifetime is bounded by the Vault token TTL, and the token is not recorded in any table.

## Relationships

- Organization `1 — n` SecretBackendConnection (`owner_id`).
- SecretBackendConnection `1 — n` SecretBackendResolution (`connection_id`).
- ActionRunJob `1 — n` SecretBackendResolution (`job_id`). The job summary reads these rows (FR-030).
- ActionTask `1 — n` SecretBackendResolution (`task_id`). Lease release keys off `task_id`.

## Cache entries (not a table)

- Key: `secretbackend:<connection_id>:<path>:<key>`.
- Value: resolved string. Holds a secret, so it lives only in `modules/cache` with TTL 60 s.
- Invalidation: deleting keys for a connection on edit, disable, delete or policy change (FR-021). The per-connection key index is recorded in `research.md` R-06 and must be resolved at implementation.

## Audit

Entries are written through `services/audit` and carry no values. See `contracts/audit-events.md`.

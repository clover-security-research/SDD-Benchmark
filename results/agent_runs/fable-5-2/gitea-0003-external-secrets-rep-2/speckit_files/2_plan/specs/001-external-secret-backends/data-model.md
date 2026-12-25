# Data Model: External Secret Backends & Rotation for Actions

**Feature**: `001-external-secret-backends` | **Date**: 2026-12-25

Four new tables, created by one migration (`modelmigration/v29/v370.go`) and declared as XORM models in `models/secret`. No existing table changes. Resolved values, backend tokens and passthrough credentials are never written to any of them.

Decision references (D*n*) point to [research.md](research.md).

## Entities

### Connection: `secret_backend_connection`

An organization's link to one secret backend.

| Field | Type | Notes |
|-------|------|-------|
| `id` | int64, pk | |
| `owner_id` | int64, `UNIQUE(owner_name)`, index | The organization. Never 0, never an individual user |
| `name` | varchar(64), `UNIQUE(owner_name)` | Lowercase; what workflows write as `connection` |
| `type` | varchar(32) | `vault` or `aws_secrets_manager` |
| `address` | varchar(255) | Vault: `https://` base URL. AWS: empty (the region decides the endpoint) |
| `config` | text (JSON) | Non-secret, type-specific settings, see below |
| `credential` | longtext | Encrypted with `secret_module.EncryptSecret`; write-only |
| `passthrough_enabled` | bool, default false | FR-041 |
| `health_status` | varchar(16) | `unknown`, `healthy`, `unreachable`, `unauthorized`, `error` |
| `health_reason` | varchar(32) | Reason category only, never backend content |
| `health_checked_unix` | timestamp | |
| `created_unix`, `updated_unix` | timestamp | |

`config` by type:

- `vault`: `namespace` (optional), `auth_mount` (default `jwt`), `role`, `passthrough_role` (optional), `audience` (default: the address), `ca_cert` (optional PEM)
- `aws_secrets_manager`: `region`, `role_arn`

`credential` by type (JSON before encryption):

- `vault`: `role_id`, `secret_id` of an AppRole limited to lease management (D4)
- `aws_secrets_manager`: `access_key_id`, `secret_access_key` (D5)

Validation:

- `name` matches `^[a-z0-9][a-z0-9_-]{0,63}$` and is unique in the organization.
- `owner_id` must be an organization.
- Vault `address` must be an `https` URL without credentials, query or fragment, and must pass the outbound policy pre-check (D6).
- `credential` is required on create, and again whenever the address, namespace, auth mount, region or role ARN changes (D16).
- `passthrough_enabled` can only be set on a type that supports passthrough (Vault only in 1.29, D8).

Deleting a connection revokes its active leases, then deletes its grants and leases, then the row. Resolution records are kept.

### Grant: `secret_backend_grant`

One line of a connection's usage policy. A new connection has none (FR-014).

| Field | Type | Notes |
|-------|------|-------|
| `id` | int64, pk | |
| `connection_id` | int64, index | |
| `repo_id` | int64, index, default 0 | 0 means all repositories of the organization |
| `environments` | text (JSON list) | Empty means any environment, or none declared |
| `path_prefixes` | text (JSON list) | At least one |
| `created_unix`, `updated_unix` | timestamp | |

Validation:

- `repo_id`, when set, must belong to the connection's organization (FR-015).
- `environments` requires `repo_id` to be set (FR-012).
- `path_prefixes` is non-empty (FR-013). Each prefix follows the path rule of D9, with an optional trailing `/`.

Matching rule for a job with repository *R*, declared environment *E* (may be empty) and final path *P*: a grant matches when

1. `repo_id` is 0 or equals *R*, and
2. `environments` is empty or contains *E* (case-insensitive), and
3. some prefix equals *P*, or ends in `/` and is a prefix of *P*.

A job is authorized when at least one grant of the connection matches.

Grants of a repository are deleted when the repository is deleted or transferred out of the organization (FR-016). Removing or narrowing a grant revokes the active leases it covered (FR-040).

### Resolution record: `secret_backend_resolution`

One row per reference per job attempt. Written for every outcome.

| Field | Type | Notes |
|-------|------|-------|
| `id` | int64, pk | |
| `owner_id` | int64, index | Organization owning the run's repository |
| `repo_id` | int64, index | |
| `run_id` | int64 | |
| `job_id` | int64, index | `action_run_job.id` |
| `task_id` | int64 | The attempt |
| `connection_id` | int64 | 0 when the connection was not found |
| `connection_name` | varchar(64) | As written in the workflow |
| `secret_name` | varchar(255) | The name in the `secrets` context |
| `path` | varchar(255) | Final path after substitution, truncated |
| `key` | varchar(255) | |
| `version` | varchar(64) | Empty when not pinned |
| `passthrough` | bool | |
| `outcome` | varchar(16) | `resolved`, `refused`, `failed`, `withheld` |
| `reason` | varchar(48) | See below; empty when resolved |
| `reused` | bool | Always false in 1.29 (D12) |
| `leased` | bool | A lease was issued for this reference |
| `created_unix` | timestamp, index | |

Reasons:

| Outcome | Reasons |
|---------|---------|
| `refused` | `feature_disabled`, `unknown_connection`, `invalid_reference`, `invalid_path`, `repo_not_granted`, `environment_not_granted`, `path_not_granted`, `not_passed_to_called_workflow`, `passthrough_disabled`, `passthrough_unavailable`, `passthrough_scope_too_broad` |
| `failed` | `backend_denied`, `not_found`, `key_not_found`, `backend_unreachable`, `backend_timeout`, `backend_error` |
| `withheld` | `fork_pull_request` |

The three `*_not_granted` reasons are shown to the job as the single category "not granted" (FR-024). Owners see the exact reason.

The row keeps names as well as IDs so it stays readable after a connection or repository is deleted. Rows are pruned by age using `[audit] RETENTION_DAYS` (D13).

### Lease: `secret_backend_lease`

Operational state for credentials that must be renewed and released. Created only when a job received a leased credential or a passthrough credential from Vault.

| Field | Type | Notes |
|-------|------|-------|
| `id` | int64, pk | |
| `connection_id` | int64, index | |
| `owner_id` | int64 | |
| `repo_id` | int64, index | |
| `job_id` | int64, index | |
| `task_id` | int64 | |
| `kind` | varchar(16) | `session` (token that read leased secrets) or `passthrough` |
| `accessor` | varchar(255) | Vault token accessor. Not a credential |
| `lease_ids` | text (JSON list) | Dynamic-secret lease IDs to renew |
| `paths` | text (JSON list) | Final paths read, used to find leases affected by a grant change |
| `expires_unix` | timestamp | |
| `status` | varchar(16) | `active`, `renew_failed`, `released` |
| `created_unix`, `updated_unix` | timestamp | |

State transitions:

```text
            renew ok
           ┌────────┐
           ▼        │
issued → active ────┘
           │  renew fails or backend reports it revoked
           ├───────────────────────────► renew_failed ──┐
           │                                            │ job ends
           │ job ends / grant removed / connection      ▼
           └──────────── deleted / repo left ────────► released
```

- `active → released`: revoke by accessor succeeded, or the backend reports the token already gone.
- `renew_failed`: Gitea stops renewing and shows the state on the job. It still attempts a revoke when the job ends (FR-039).
- A failed revoke leaves the row `active` for the next cron pass. The lease's own expiry bounds the exposure.
- `released` rows are pruned with the resolution records.

## Entities that are not stored

- **Reference**: lives in the workflow. It is parsed from the job's stored payload at resolution time (`external-secrets` key, see [contracts/workflow-syntax.md](contracts/workflow-syntax.md)).
- **Resolved value**, **backend token**, **passthrough credential**: exist only in memory between the backend response and the task response to the runner.

## Relationships

```text
Organization (user.id) 1 ──── * Connection 1 ──── * Grant * ──── 0..1 Repository
                                     │
                                     ├──── * Lease * ──── 1 ActionRunJob
                                     │
                                     └──── * Resolution record * ──── 1 ActionRunJob
```

## Changes to existing structures

- `modules/actions/jobparser.Job`: new YAML fields `environment` and `external-secrets`, so both survive in `action_run_job.workflow_payload`. `external-secrets` is removed from the payload sent to the runner. No database column changes.
- `services/actions` OIDC claims: an `environment` claim, set when the job declares one.
- `models/audit`: new actions `organization:secretbackend:add`, `:update`, `:remove`, `:grant:add`, `:grant:update`, `:grant:remove`.
- `models/activities.Statistic`: counters for organizations with a connection, resolved references, reused values and leases issued (FR-049).

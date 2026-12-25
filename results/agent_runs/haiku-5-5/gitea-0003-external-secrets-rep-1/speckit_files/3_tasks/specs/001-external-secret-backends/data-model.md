# Data Model: External Secret Backends & Rotation for Actions

**Feature**: `001-external-secret-backends` | **Spec**: [spec.md](spec.md) | **Research**: [research.md](research.md)

Persistence follows the XORM models in `models/actions/`. Migration id 370 (next after 369) creates the tables. Entity names follow the spec's Key Entities.

## Entities

### ActionSecretBackend (table `action_secret_backend`)

One connection from an organization to one backend.

| Field | Type | Notes |
| :--- | :--- | :--- |
| `id` | int64 | primary key |
| `owner_id` | int64, index | organization id (connections are org-scoped; FR-001, Assumptions) |
| `name` | string, unique per owner | used in workflow references (`${{ secrets.ext('<name>', ... ) }}`) |
| `type` | enum: `vault`, `aws` | FR-002 |
| `address` | string | validated at save (FR-004); must pass egress policy (FR-005) |
| `auth_method` | enum: `approle`, `iam_role` | FR-003 (Vault → `approle`, AWS → `iam_role`) |
| `auth_material` | text, encrypted | sealed with `setting.SecretKey` via `modules/secret`; never returned (FR-007) |
| `enabled` | bool | disabled connections resolve nothing (US5, SC-003) |
| `policy_kind` | enum: `none`, `all_repos`, `selected_repos`, `environments` | default `none` (FR-014, deny by default) |
| `policy_environments` | text (JSON array of strings) | used when `policy_kind = environments` (repos are also gated by the environment rule; see Usage Policy) |
| `passthrough_enabled` | bool, default false | FR-029; Vault only in 1.29 (research Decision 5) |
| `reachable` | enum: `unknown`, `reachable`, `unreachable` | FR-006 |
| `last_checked` | timestamp | FR-006 |
| `generation` | int64 | incremented on every save that changes address, auth material, policy, or enabled state; part of cache keys (research Decision 3) |
| `created`, `updated` | timestamps | `updated` drives audit context |

Validation rules:
- `name`: non-empty, unique per owner, uses the same character rules as stored secret names (confirm in `services/secrets/validation.go`).
- `address`: parsed as a URL with scheme `https` (or `http` only when the egress policy allows it); rejected with a reason otherwise (FR-004).
- `policy_kind = selected_repos` requires at least one repository in `action_secret_backend_repo`.
- `policy_kind = environments` requires at least one environment name.
- `passthrough_enabled = true` requires `type = vault` in 1.29.
- A new connection starts with `policy_kind = none` (no repository permitted; FR-014).

State transitions:
- `enabled`: `true` → `false` (disable) and back (enable). Disabling takes effect on the next resolution (FR-024, SC-003).
- `reachable`: `unknown` → `reachable` | `unreachable` by the health check. Never changes `enabled` (FR-006).
- Deletion removes the connection, its repository links, and its leases' records after release.

### ActionSecretBackendRepo (table `action_secret_backend_repo`)

| Field | Type | Notes |
| :--- | :--- | :--- |
| `id` | int64 | primary key |
| `backend_id` | int64, index | → `action_secret_backend.id` |
| `repo_id` | int64, index | permitted repository (`selected_repos` policy) |

Unique index on `(backend_id, repo_id)`.

### Usage Policy (value, not a table)

Derived from `policy_kind`, `policy_environments`, and `action_secret_backend_repo`. Evaluated for each reference, before any backend call (FR-015):

| `policy_kind` | Allowed when |
| :--- | :--- |
| `none` | never |
| `all_repos` | the job's repository belongs to the connection's owner |
| `selected_repos` | the job's repository is listed |
| `environments` | the job's repository belongs to the owner and the job declares an environment that is listed |

Repository identity comes from the job's own repository, never from the path (edge case in the spec).

### External Secret Reference (value, not stored)

Parsed from a workflow expression `${{ secrets.ext('<connection>', '<path>', '<key>') }}` (see [contracts/workflow-reference.md](contracts/workflow-reference.md)). Fields: connection name, path expression, key expression. Resolved once per job (FR-013) by the rewrite step in `buildRunnerTask`.

### Resolved Value (memory only)

Exists only in the task being built and in the process-local cache. Never written to a table or disk (FR-023). Carried to the runner in `Task.Secrets` under a generated name.

### Resolution Event (audit record, no value)

Written through `services/audit` (see [contracts/audit-events.md](contracts/audit-events.md)). Fields: connection name, path, key, outcome (`resolved`, `cache_hit`, `denied`, `not_found`, `unreachable`, `lease_issued`, `lease_failed`), repository, environment, job, actor, time. No value (FR-032).

### Lease (table `action_secret_backend_lease`)

A time-limited grant from a backend, held by one task (FR-027).

| Field | Type | Notes |
| :--- | :--- | :--- |
| `id` | int64 | primary key |
| `backend_id` | int64, index | connection |
| `task_id` | int64, unique with `lease_ref`, index | the job's task; one job, one lease per reference (US6) |
| `lease_ref` | string | backend-side lease reference, encrypted at rest (research Decision 6) |
| `expires` | timestamp, index | next renewal deadline |
| `released` | bool, index | set when the task ends or the lease is revoked |
| `created`, `updated` | timestamps | |

The sweep releases rows where the task is in a final state or `expires` has passed for abandoned tasks.

### Passthrough Grant (value, not stored)

A short-lived Vault client token issued for a task (FR-030). The token value is masked in logs by being added to `Task.Secrets`. Its lifetime is bounded by the job. Gitea revokes it at task end. Not stored in a table; its lease reference, if any, follows the Lease rules.

## Relationships

- `ActionSecretBackend` 1 → 0..1 `Usage Policy` (derived from its own columns).
- `ActionSecretBackend` 1 → N `ActionSecretBackendRepo`.
- `ActionSecretBackend` 1 → N `Lease`; each `Lease` belongs to one `ActionTask` (existing table `action_task`).
- `Resolution Event` refers to `ActionSecretBackend` by name and to `ActionRunJob`, `ActionRun`, repository, and environment by id.

## Indexes and constraints

- `action_secret_backend (owner_id, name)` unique.
- `action_secret_backend_repo (backend_id, repo_id)` unique.
- `action_secret_backend_lease (task_id, lease_ref)` unique; `(expires)` and `(released)` indexed.

Per `docs/guidelines-backend.md`, indexes declared in models are kept by `SyncAllTables`, so they belong in the model tags, not only in the migration.

## Migration

- New migration id 370 in `modelmigration/migrations.go`, creating the three tables and their indexes.
- No existing table changes. Existing stored secrets are untouched (spec Assumptions).
- Migration tests run with `make test-migration`.

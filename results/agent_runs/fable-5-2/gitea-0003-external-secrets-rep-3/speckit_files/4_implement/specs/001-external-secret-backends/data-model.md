# Data Model: External Secret Backends & Rotation for Actions

Four new tables, created by migration 370 (`modelmigration/v29`). Models live in `models/secret`.
No table ever holds a resolved value, a job's backend token or a passthrough token.

Decisions referenced as D*n* are in [research.md](research.md).

## Backend connection — `action_secret_backend`

An organization's link to one external backend.

| Field | Type | Notes |
|-------|------|-------|
| `id` | int64 PK | |
| `owner_id` | int64, index | Organization ID. Unique with `lower_name` |
| `name` | string | 1–64 chars, `[A-Za-z0-9_-]`, shown as typed |
| `lower_name` | string | Lookup key; references match case-insensitively |
| `type` | string | `vault` or `aws` |
| `endpoint` | string | `https` URL. For `aws`, derived from the region when empty |
| `audience` | string | `aud` of the job identity token presented to this backend |
| `config` | JSON text | Non-secret, type-specific settings (below) |
| `credential` | long text | Management credential, encrypted with `SECRET_KEY`. Empty when none. Never returned |
| `is_disabled` | bool | |
| `passthrough_enabled` | bool | Can be true only when the type supports it and its prerequisites are set (D10) |
| `repo_access` | int | `0` none (default for a new connection), `1` all repositories, `2` selected |
| `health_status` | string | `unknown`, `ok`, `unreachable`, `denied`, `blocked` |
| `health_reason` | string | Reason category only |
| `health_checked_unix` | timestamp | |
| `created_unix`, `updated_unix` | timestamp | |

`config` for `vault`: `namespace`, `jwt_mount` (default `jwt`), `jwt_role`, `kv2_mounts` (default
`["secret"]`), `passthrough_role`, `approle_mount` (default `approle`), `approle_role_id`, `ca_cert`.

`config` for `aws`: `region`, `role_arn`, `sts_endpoint` (derived when empty), `ca_cert`.

**Validation**

- `endpoint` must parse, use `https`, carry no user info, and pass the outbound policy check at save.
- `credential` is write-only: omitted on edit means unchanged.
- `passthrough_enabled` requires `type = vault`, a stored credential and `passthrough_role`.
- Renaming is allowed; references use the name, so workflows must be updated (jobs referencing the
  old name are refused).

**Relationships**: belongs to one organization; has many path grants; has many leases; referenced by
resolution records (by ID and by name copy, so records survive deletion).

## Path grant — `action_secret_backend_grant`

The usage policy's "selected repositories" list and the path grants are one table: a repository is
selected exactly when it has at least one grant row.

| Field | Type | Notes |
|-------|------|-------|
| `id` | int64 PK | |
| `backend_id` | int64, index | Unique with `repo_id`, `path_prefix` |
| `repo_id` | int64, index | `0` = applies to every repository of the organization (used when `repo_access = 1`) |
| `path_prefix` | string | Validated like a path (D3); ends in `/` for a subtree, otherwise one exact path |
| `created_unix` | timestamp | |

**Rules**

- `repo_access = 0`: nothing resolves.
- `repo_access = 1`: rows with `repo_id = 0` apply to all repositories of the owner.
- `repo_access = 2`: only rows with the job's `repo_id` apply.
- `repo_id` must belong to the connection's organization when a grant is written.
- Rows are deleted with their connection, and for a repository when it is transferred or deleted.

Environment restrictions are not modelled in this release (D14).

## Lease — `action_secret_lease`

One row per backend token Gitea keeps alive for a job: the job's session token when it produced
leased credentials, or a passthrough token.

| Field | Type | Notes |
|-------|------|-------|
| `id` | int64 PK | |
| `backend_id` | int64, index | |
| `owner_id`, `repo_id`, `run_id`, `job_id` | int64 | For records and cleanup |
| `task_id` | int64, index | The one task this row belongs to; never reassigned |
| `kind` | string | `session` or `passthrough` |
| `accessor` | string | Vault token accessor (identifier, not a credential) |
| `lease_ids` | JSON text | Lease IDs created by the token |
| `expires_unix` | timestamp, index | Next expiry reported by the backend |
| `status` | string | `active`, `revoked` (backend refused renewal), `release_failed` |
| `created_unix`, `updated_unix` | timestamp | |

**State transitions**

```text
(issued) → active ──renew ok──→ active
              │
              ├─ renewal rejected ─→ revoked ─→ (row deleted when the task is done)
              │
              └─ task done / connection disabled or deleted
                     ├─ revoke ok ─────→ (row deleted, "released" recorded)
                     └─ revoke fails ──→ release_failed ─→ retried by cron until ok or expired
```

A row in `revoked` or `release_failed` is never renewed. No transition ever attaches a row to
another task.

## Resolution record — `action_secret_resolution`

One row per attempt to resolve a reference, issue a passthrough token, or release a lease.

| Field | Type | Notes |
|-------|------|-------|
| `id` | int64 PK | |
| `owner_id` | int64, index | Repository owner at the time |
| `repo_id`, `run_id` | int64, index (`repo_id`, `run_id`) | |
| `job_id` | int64, index | |
| `task_id` | int64 | |
| `backend_id` | int64 | `0` when no connection matched |
| `connection_name` | string | As written in the workflow |
| `secret_name` | string | Name under which the job receives it |
| `path` | string | Final path after substitution; empty when it could not be evaluated |
| `key_name` | string | |
| `version_requested` | string | Empty = latest |
| `version_resolved` | string | As reported by the backend |
| `kind` | string | `value`, `lease`, `passthrough` |
| `outcome` | string | `resolved`, `refused`, `failed`, `released`, `revoked` |
| `reason` | string | Public category (list in [contracts/workflow-syntax.md](contracts/workflow-syntax.md)) |
| `detail` | string | Owner-only; Gitea's own classification text, never backend response content |
| `created_unix` | timestamp, index | |

Rows are deleted together with their run. The "reused" flag required by FR-031 has no column
because values are never reused (D8); it is reported as `false`.

## Secret reference (not stored)

Parsed from the job's `external-secrets` key in `modules/actions/jobparser`.

| Field | Notes |
|-------|-------|
| name | Map key; stored-secret name rules; not `GITHUB_TOKEN`/`GITEA_TOKEN` |
| `connection` | Literal, required |
| `path` | Required unless `passthrough`; may contain `${{ }}` (D2) |
| `key` | Literal; required for `vault`, optional for `aws` |
| `version` | Literal, optional |
| `passthrough` | Bool; excludes `path`, `key`, `version` |

## Audit actions (existing `audit_event` table)

`organization:secretbackend:add`, `:update`, `:enable`, `:disable`, `:remove`,
`organization:secretbackend:policy:update`, `organization:secretbackend:resolve:refuse`.

Metadata carries connection name, changed field names, repository names and path prefixes — never
the credential, CA private material or any secret value.

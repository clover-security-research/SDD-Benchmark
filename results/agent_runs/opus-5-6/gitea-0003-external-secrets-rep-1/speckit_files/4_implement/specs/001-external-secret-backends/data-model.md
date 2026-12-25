# Data Model: External Secret Backends

**Plan**: [plan.md](plan.md) | **Decisions**: [research.md](research.md)

New tables live in `models/secretbackend`. Migration `370` (`modelmigration/v29/v370.go`) creates them and adds the `action_run` column using `SyncWithOptions` with the `IgnoreDrop...` options. All timestamps are `timeutil.TimeStamp`. Lists are stored as JSON in `TEXT` columns.

```text
org (user) 1──* secret_backend 1──* secret_backend_environment
                      │ 1                        │ 0..1
                      └──* secret_backend_grant *┘
                                 └──* secret_backend_grant_repo *──1 repository
action_task 1──* secret_backend_lease
action_run  1──* secret_backend_resolution
```

## `secret_backend` (Connection)

| Field | Type | Notes |
|---|---|---|
| `id` | int64 | |
| `uid` | varchar(36) | Random UUID, unique. Part of the token audience, never reused |
| `owner_id` | int64 | Organization. `UNIQUE(owner_id, lower_name)` |
| `name`, `lower_name` | varchar(64) | `^[A-Za-z0-9][A-Za-z0-9_-]*$`, unique ignoring case |
| `type` | varchar(32) | `vault`, `aws_secrets_manager` |
| `endpoint` | text | See validation |
| `auth_method` | varchar(32) | Vault: `jwt`. AWS: `web_identity`, `access_key` |
| `config` | text (JSON) | Non-secret. Vault: `auth_mount` (default `jwt`), `namespace`. AWS: `region`, `sts_endpoint`. Both: `ca_certificate` |
| `credential` | text | Encrypted with `SECRET_KEY`. Only for `access_key` |
| `is_enabled` | bool | |
| `allow_passthrough` | bool | Default false. Vault only |
| `health_status` | varchar(32) | `unknown`, `healthy`, or a reason from [Reasons](#reasons) |
| `health_checked_unix` | timestamp | |
| `created_unix`, `updated_unix` | timestamp | |

**Validation**
- The owner must be an organization.
- `endpoint` and `sts_endpoint` are `https`, with no user info, query or fragment, and pass the egress policy.
- Changing `type`, `endpoint`, `sts_endpoint`, `region` or `auth_method` clears `credential`. It must be sent in the same request if the method needs one.
- `credential` is never returned. Responses carry only `has_credential`.
- `ca_certificate` must parse as PEM certificates.

**States**: enabled ⇄ disabled → deleted. Leaving "enabled" queues release of the connection's leases. Deleting removes environments and grants in the same transaction, while lease rows stay until released.

## `secret_backend_environment` (Environment rule)

| Field | Type | Notes |
|---|---|---|
| `id`, `backend_id` | int64 | `UNIQUE(backend_id, name)` |
| `name` | varchar(32) | `^[A-Za-z0-9_.-]+$`. The length keeps AWS session names valid |
| `branches`, `tags` | JSON | Glob patterns, matched with `modules/glob` |
| `require_protected` | bool | |

**Validation**: at least one branch or tag pattern. A rule used by a grant cannot be deleted.

## `secret_backend_grant` (Grant)

| Field | Type | Notes |
|---|---|---|
| `id`, `backend_id` | int64 | Indexed by `backend_id` |
| `environment_id` | int64 | `0` means not limited |
| `all_repos` | bool | Includes repositories created later |
| `paths` | JSON | `a/b` is exact, `a/b/*` is everything below `a/b/` |
| `role` | text | Vault role name or AWS role ARN |

`secret_backend_grant_repo`: `id`, `grant_id`, `repo_id`, `UNIQUE(grant_id, repo_id)`, indexed by `repo_id`.

**Validation**
- At least one path and a role. Either `all_repos` or at least one repository, not both.
- Every repository belongs to the connection's organization.
- `*` is allowed only as a final `/*` after at least one segment.
- Paths follow the [path rules](contracts/workflow-syntax.md#path-rules). For Vault, paths under `sys/`, `auth/`, `identity/` and `cubbyhole/` are rejected.

**Lifecycle**: `grant_repo` rows are removed when the repository is deleted (`services/repository/delete.go`) or changes owner (`transferOwnership`). Authorization also requires `repo.owner_id == backend.owner_id`, so a missed cleanup fails closed. A grant left with no repositories grants nothing.

**Choosing between matching grants**: limited to an environment first, then an exact path, then the longest prefix, then the lowest ID.

## `secret_backend_lease` (Lease)

| Field | Type | Notes |
|---|---|---|
| `id` | int64 | |
| `backend_id`, `grant_id` | int64 | Indexed. May refer to deleted rows |
| `task_id`, `repo_id` | int64 | `task_id` indexed |
| `paths` | JSON | Used to check the grants again at renewal |
| `kind` | varchar(16) | `dynamic`, `passthrough` |
| `target` | text (JSON) | Endpoint, namespace and CA at creation |
| `handle` | text | Encrypted: session token and lease IDs. Never the secret or a passthrough token |
| `state` | varchar(16) | `active`, `releasing` |
| `expires_unix` | timestamp | |
| `next_action_unix` | timestamp | Indexed. When to renew or retry |
| `attempts` | int | Failed releases |

**States**

```text
(insert before delivery) → active ──renewed──→ active
active → releasing   job finished or missing, connection disabled or deleted,
                     grant no longer covers the job, or feature turned off
releasing → deleted  released, or expires_unix has passed
releasing → releasing  release failed: attempts+1, retry later (10s, doubling, at most 5m)
```

Workers claim a row with a conditional `UPDATE` on `next_action_unix`, so several Gitea instances do not act on the same lease. Repository, run and organization deletion must not delete these rows.

## `secret_backend_resolution` (Resolution record)

| Field | Type | Notes |
|---|---|---|
| `id` | int64 | |
| `repo_id`, `run_id`, `job_id`, `task_id` | int64 | `INDEX(repo_id, run_id)` |
| `backend_name` | varchar(64) | Copied, so it survives deletion of the connection |
| `path` | text | Final path. As written if it could not be evaluated, empty for passthrough |
| `secret_key` | varchar(255) | Empty for passthrough |
| `outcome` | varchar(16) | `read`, `leased`, `passthrough`, `denied`, `failed` |
| `reason` | varchar(32) | See below. Empty on success |
| `created_unix` | timestamp | |

Deleted with the run (`DeleteRun`) and with the repository.

`failed` separates backend trouble from a refusal. It extends the outcome list in FR-039.

## `action_run` (changed)

`external_secret_trust` (int, `NOT NULL DEFAULT 0`): `0` unknown, `1` trusted, `2` untrusted. Set at insert and never updated. Rules: [research R5](research.md#r5-identifying-untrusted-runs).

## Not stored

- **Reference**: `connection`, `path template`, `key`, `kind` and `location`, parsed from the job payload by `modules/actions/jobparser`.
- **Mapped reference**: in a caller's `secrets:` mapping, `action_run_job.call_secrets` holds the reference text in place of a secret name. The parenthesis distinguishes them, so no column is needed.

## Reasons

A closed set, used for resolution records, health, audit and messages. Outcome in parentheses.

| Reason | Meaning |
|---|---|
| `feature_disabled` (denied) | `EXTERNAL_SECRETS` is off |
| `untrusted_run` (denied) | See R5 |
| `not_inherited` (denied) | A caller does not pass `secrets: inherit` |
| `invalid_reference` (denied) | The evaluated path breaks a path rule |
| `unknown_connection` (denied) | No such connection in the organization |
| `connection_disabled` (denied) | |
| `not_granted` (denied) | No grant covers the repository and path |
| `environment_not_allowed` (denied) | Only environment-limited grants match, and no rule is satisfied |
| `passthrough_unavailable` (denied) | Not enabled, unsupported type, several roles, or permissions too broad |
| `backend_denied` (denied) | The backend refused sign-in or the read |
| `not_found` (failed) | The path or key does not exist |
| `too_large` (failed) | Above `SecretDataMaxLength` |
| `lease_unsupported` (failed) | Lease too short, or not renewable |
| `unreachable`, `timeout` (failed) | Network, TLS, egress policy, or deadline |
| `credential_unreadable` (failed) | Stored credential cannot be decrypted |
| `backend_error` (failed) | Any other backend response |

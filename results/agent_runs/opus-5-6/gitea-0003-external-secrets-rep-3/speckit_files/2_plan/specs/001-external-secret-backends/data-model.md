# Data Model: External Secret Backends

Migration 370 (`modelmigration/v29/v370.go`) creates the tables and adds the columns. Nothing is backfilled. IDs are `int64`, times are `timeutil.TimeStamp`. "Encrypted" means `secret_module.EncryptSecret` with `SECRET_KEY`.

## secret_backend (connection)

| Field | Type | Notes |
|-------|------|-------|
| id | pk | |
| owner_id | int64 | organization; unique with `name` |
| name | varchar(64) | `^[a-z0-9][a-z0-9_-]{0,62}$`, cannot be changed |
| type | varchar(32) | `vault`, `aws_secrets_manager` |
| endpoint | text | HTTPS URL |
| auth_method | varchar(32) | Vault: `jwt`, `approle`. AWS: `web_identity`, `access_key` |
| config | JSON text | non-secret settings, below |
| credential | text | encrypted JSON; empty for `jwt` and `web_identity` |
| ca_cert | text | optional PEM |
| is_enabled | bool | |
| health_status | varchar(32) | `unknown`, `reachable`, `unreachable`, `credential_unreadable` |
| health_checked_unix | timestamp | |
| created_unix, updated_unix | timestamp | |

`config` for Vault: `namespace`, `auth_mount`, `role`, `audience`. For AWS: `region`, `role_arn`, `sts_endpoint`, `audience`.

**Rules**
- Changing `type`, `endpoint`, `sts_endpoint`, `auth_method`, `auth_mount` or `namespace` requires the credential again when the method uses one. `auth_mount` and `namespace` also decide who receives it.
- The stored credential is never returned. The API reports only whether one is set.
- Deleting removes the connection and its grants at once and marks its leases for release. A new connection with the same name has a new ID and no grants.

## secret_backend_grant

| Field | Type | Notes |
|-------|------|-------|
| id | pk | |
| backend_id | int64, indexed | |
| all_repos | bool | includes repositories created later |
| paths | JSON text | 1 to 100 patterns |
| environments | JSON text | list of `{name, branches[], tags[]}`; empty means unrestricted |
| role | varchar(2048) | optional Vault role or AWS role ARN, overrides the connection's |
| passthrough | bool | default false, Vault only |
| passthrough_policy | varchar(255) | Vault policy, required with passthrough |
| created_unix, updated_unix | timestamp | |

**Rules**
- At least one path. A pattern is exact, uses `*` for one segment, or ends in `**`. The first segment is literal.
- Selected scope needs at least one repository owned by the organization when saved.
- An environment rule needs a name and at least one branch or tag pattern.

## secret_backend_grant_repo

`grant_id` and `repo_id`, unique together, `repo_id` indexed. Rows are deleted when a repository is transferred out or deleted. A selected grant with no rows left matches nothing.

## secret_backend_lease

| Field | Type | Notes |
|-------|------|-------|
| id | pk | |
| backend_id, owner_id, repo_id, run_id, job_id | int64 | kept for records after deletion; `backend_id` indexed |
| task_id | int64, indexed | the job attempt |
| state | int, indexed with `next_action_unix` | below |
| handle | text | encrypted; never holds a secret value or passthrough token |
| references | JSON text | connection, expanded path and environment, for policy rechecks |
| needs_recheck | bool | |
| next_action_unix, claimed_until_unix, expires_unix | timestamp | |
| failure_count | int | drives back-off |
| created_unix, updated_unix | timestamp | |

```text
active ──(task finished or gone, policy lost, release requested)──▶ release_pending
active ──(expired in backend)──▶ expired
release_pending ──(revoked, or backend no longer knows it)──▶ released
release_pending ──(expires_unix passed)──▶ expired
```

- `released` and `expired` are final. The handle is erased in the same update.
- The row is inserted directly after login and before the first read.
- Renewal checks that the task is still active immediately before calling the backend.
- Final rows are pruned together with resolution records.

## secret_backend_record

| Field | Type | Notes |
|-------|------|-------|
| id | pk | |
| owner_id | int64 | indexed with `created_unix` |
| repo_id, run_id, job_id, task_id, attempt | int64 | `job_id` indexed |
| repo_name, backend_name | varchar(255) | as they were at the time |
| backend_id | int64 | 0 if the name does not exist |
| environment | varchar(255) | verified environment only |
| path | text | expanded path; as written if expansion failed |
| secret_key | varchar(255) | |
| event | varchar(32) | `resolve`, `passthrough`, `lease_renew`, `lease_release` |
| outcome | varchar(32) | `success`, `refused`, `failed`, `not_renewable` |
| reason | varchar(64) | category, below |
| version | varchar(255) | when the backend reports one |
| duration_ms | int64 | |
| created_unix | timestamp | |

- Reasons: `feature_disabled`, `untrusted_run`, `not_permitted`, `invalid_reference`, `invalid_path`, `limit_exceeded`, `backend_unavailable`, `backend_refused`, `secret_not_found`, `value_too_large`, `identity_too_broad`, `identity_unattributed`, `credential_unreadable`, `passthrough_unavailable`.
- Owners see the full record. A run shows only the general text in [contracts/workflow-syntax.md](contracts/workflow-syntax.md).
- A job that is retried gets one record for the final result, not one per try.
- Routine successful renewals are not recorded. The first failure and the end of renewability are.
- Records outlive their run and repository. They are pruned after `[audit] RETENTION_DAYS`, or kept if that is 0.

## Changed tables

| Table | Column | Meaning |
|-------|--------|---------|
| action_run | `secrets_trust` int, default 0 | 0 unknown, 1 trusted, 2 untrusted. Set at insertion, never updated |
| action_run_job | `secrets_deadline` timestamp, default 0 | end of the retry window, set by the first try |
| action_run_job | `secrets_not_before` timestamp, default 0 | skip this job while picking until then |

Re-runs and cloned jobs start with both job columns at 0. The stored job payload additionally keeps `environment`.

## Not stored

| Data | Lifetime |
|------|----------|
| Secret reference and its value | memory, during one fetch request |
| Job identity (JWT, AWS session) | memory, during one fetch request |
| Passthrough token | memory, during one fetch request; only its accessor is kept |

## Lifecycle effects

| Event | Effect |
|-------|--------|
| Connection disabled | New resolutions refused, leases marked for release |
| Grant changed or removed | Leases of the connection marked for recheck, in the same transaction |
| Repository renamed | None; grants use IDs |
| Repository transferred out or deleted | Its `grant_repo` rows deleted, leases marked for recheck |
| Organization deleted | Connections, grants and records deleted, leases marked for release |

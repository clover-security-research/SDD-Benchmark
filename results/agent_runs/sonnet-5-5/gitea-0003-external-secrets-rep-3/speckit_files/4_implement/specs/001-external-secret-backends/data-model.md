# Data Model

## `secret_backend` (Connection)

| Field | Type | Notes |
|-------|------|-------|
| id | pk | |
| owner_id | int64, indexed | The org. Unique with `name`. |
| name | varchar(255) | Referenced by workflows; resolved within the owning org only (FR-010) |
| type | varchar(32) | `vault`, `aws-secrets-manager`; extensible |
| endpoint | varchar(2048) | Validated against the egress policy on save |
| config | text (JSON) | Non-secret settings: Vault namespace, mount, role; AWS region, role ARN |
| credential | text | AES-encrypted with `setting.SecretKey` via `modules/secret`; never returned or logged |
| passthrough_enabled | bool, default false | FR-026 |
| cache_ttl_seconds | int, default from setting | 0 disables caching |
| generation | int64 | Bumped on any policy/credential/delete change for cache invalidation |
| status | varchar(16) | `unknown`, `reachable`, `unreachable` |
| status_reason | varchar(64) | Fixed reason codes only |
| last_checked_unix, next_check_unix, fail_count | ints | Health backoff |
| created_unix, updated_unix | timestamps | |

Validation: name matches the secret-name pattern used by `services/secrets/validation.go` (case-insensitive unique per org); endpoint is `https` (or `http` only when the egress policy allows it); `type` known.

## `secret_backend_grant` (Usage policy entry)

| Field | Type | Notes |
|-------|------|-------|
| id | pk | |
| backend_id | int64, indexed | Cascade delete with the connection |
| repo_id | int64, 0 = all repos in org | |
| environment | varchar(255), '' = any | If set, also requires a protected ref (research R4) |
| path_prefixes | text (JSON list) | Required, non-empty; each normalized, must end at a segment boundary |
| created_unix | timestamp | |

A new connection has no grants, so it denies everything (FR-011). Deleting a repo or org removes its grants and bumps `generation`.

## In-memory only (not persisted)

- **Cache entry**: key (backend ID, generation, repo ID, environment, normalized path, key) → value, expiry. Never written anywhere.
- **Lease**: (task ID, backend ID, lease/token ID, expiry, renew timer). Released on task end.
- **Resolution event**: not a table; recorded as an audit event and as a job summary line (reference, outcome, cache hit/miss, lease), never with the value.

## State transitions

- Connection status: `unknown → reachable ↔ unreachable` by health checks.
- Resolution outcome codes: `ok`, `refused_untrusted`, `refused_policy`, `refused_path`, `backend_error`, `revoked`, `invalid_value`, `disabled`.

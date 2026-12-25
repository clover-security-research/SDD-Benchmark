# Data Model

## secret_backend (org-level connection)
| Field | Type | Notes |
|-------|------|-------|
| id | pk | |
| owner_id | int64, index | org ID; unique with `name` |
| name | varchar(255) | `^[a-zA-Z0-9_-]+$`, unique per org |
| type | varchar(32) | `vault`, `aws-secrets-manager` |
| endpoint | text | validated against egress policy on save |
| auth_method | varchar(32) | vault: `token`/`approle`/`jwt`; aws: `access_key` |
| config | JSON text | non-secret options (namespace, mount, role, region, role ARN) |
| credential | LONGTEXT | AES-GCM via `modules/secret` + `SECRET_KEY`; never returned |
| enabled | bool | disabled ⇒ unusable, cache/leases dropped |
| allow_passthrough | bool default false | FR-028 |
| health_status / health_message / health_checked_unix | | message is sanitized, never contains the credential |
| created_unix / updated_unix | | |

## secret_backend_grant (usage policy)
Default deny: no rows ⇒ no access.

| Field | Type | Notes |
|-------|------|-------|
| id | pk | |
| backend_id | int64, index | |
| repo_id | int64 | 0 = all repositories in the org |
| environment | varchar(255) | empty = any/none; non-empty restricts to that job `environment` |
| refs | JSON text | ref patterns required when environment is set (default protected branches) |
| paths | JSON text | normalized exact/prefix patterns (≥1 required) |
| keys | JSON text | allowed keys, `*` for all |
| passthrough_policies | JSON text | Vault policy names for passthrough tokens |

Rules: repo must belong to the connection's org (re-checked at resolution, so transfer/delete voids the grant); renamed/deleted environment ⇒ no match; paths validated by the same normalizer used at resolution.

## secret_backend_lease
`id`, `task_id` (index), `backend_id`, `lease_id` (opaque backend ID, not a secret value), `expires_unix`. Rows deleted on release.

## secret_backend_resolution
`id`, `task_id` (index), `backend_id`, `path`, `key`, `version`, `cache_hit` bool, `lease` bool, `passthrough` bool, `created_unix`. Backs FR-033; deleted with the run via the existing run cleanup. Contains no values.

## Transient (memory only)
- **Cache entry**: sealed value + expiry, keyed as in research D6; per-connection generation counter.
- **Resolved value / passthrough token**: lives only in the task payload sent to the runner.

## State
Connection: `enabled ⇄ disabled`, health `unknown → healthy/unhealthy`. Lease: `active → renewed* → released|revoked|expired`.

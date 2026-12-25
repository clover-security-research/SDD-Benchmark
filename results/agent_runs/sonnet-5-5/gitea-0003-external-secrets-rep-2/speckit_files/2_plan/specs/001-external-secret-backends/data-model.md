# Data Model

All tables are new (one migration in `modelmigration/`). No table holds a secret value.

## SecretBackend (`secret_backend`)
| Field | Type | Notes |
|---|---|---|
| ID | int64 PK | |
| OwnerID | int64 INDEX | org ID; UNIQUE(owner_id, name) |
| Name | string | unique per org, `[a-z0-9._-]`, ≤ 64 |
| Type | string | `vault`, `awssm` (extensible) |
| Address | string | validated on save and on every call |
| AuthMethod | string | `vault-jwt`, `vault-token`, `vault-approle`, `aws-oidc`, `aws-static` |
| Config | JSON text | non-secret: role, namespace, mount, region, role ARN, audience |
| Credential | LONGTEXT | encrypted with `SECRET_KEY`; empty for OIDC methods; never returned |
| PassthroughEnabled | bool | default false |
| Disabled | bool | queued jobs fail at resolution |
| Version | int64 | bumped on any change to address/credential/config/grants; keys the cache |
| Status | string | `ok`, `unreachable`, `credential_error`, `unknown` |
| LastCheckedUnix | timestamp | |
| CreatedUnix / UpdatedUnix | timestamp | |

**Rules**: Name immutable after create or renaming bumps `Version`; deleting cascades grants and triggers lease release; undecryptable credential sets `credential_error`, never plaintext fallback.

## SecretBackendGrant (`secret_backend_grant`) (the usage policy)
| Field | Type | Notes |
|---|---|---|
| ID | int64 PK | |
| BackendID | int64 INDEX | |
| RepoID | int64 | 0 = all repos in org |
| Environment | string | empty = any / no environment |
| PathPrefix | string | whole-segment prefix, validated like references |

**Rules**: No grants ⇒ no reads (deny by default). A reference is allowed iff some grant matches repo (or RepoID 0), environment, and path prefix. Grant changes bump `SecretBackend.Version`. Repo deletion removes its grants.

## SecretBackendLease (`secret_backend_lease`)
| Field | Type | Notes |
|---|---|---|
| ID | int64 PK | |
| TaskID / JobID | int64 INDEX | |
| BackendID | int64 INDEX | |
| Kind | string | `lease` or `token` |
| BackendRef | string | lease ID / token accessor (not the value) |
| ExpiresUnix | timestamp | INDEX for sweeper |
| ReleasedUnix | timestamp | 0 while active |

**State**: `active → released` (job end, cancel, failure, revocation, orphan sweep). Never reused between jobs.

## In-memory / derived (not persisted)
- **ExternalSecretRef**: `{alias, connection, path, key, passthrough}` parsed from the job payload.
- **Resolved value**: only in `Task.Secrets` and the cache entry (TTL).
- **Resolution event**: audit entry + per-job summary row (connection, path, key, cache hit/miss, lease, outcome). The summary is rebuilt from audit entries keyed by run/job, so no extra table.

## Audit actions (added to `models/audit/action.go`)
`organization:secret_backend:{add,update,remove,credential_replace,grant_update}`, and `repository:external_secret:{resolve,deny,lease,token}`; metadata never includes credentials or values.

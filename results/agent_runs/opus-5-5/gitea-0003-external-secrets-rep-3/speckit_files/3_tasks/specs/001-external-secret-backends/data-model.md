# Data Model: External Secret Backends for Actions

**Feature**: `001-external-secret-backends` | **Plan**: [plan.md](plan.md) | **Research**: [research.md](research.md)

Four new XORM tables live in `models/actions`, plus one migration in `modelmigration/v29`, the next free number after 369. No existing table changes. No column ever holds a resolved secret value. The only stored credential is a per-job Vault token, encrypted with `SECRET_KEY`, kept so Gitea can revoke it later. Its row is deleted once it is revoked or expired.

## ActionSecretBackend (connection)

Table `action_secret_backend`. It is one organization's link to one backend (spec: Connection).

| Field | Type | Notes |
|---|---|---|
| ID | int64 pk autoincr | |
| OwnerID | int64, `UNIQUE(owner_name)`, INDEX | Organization ID. Rows for user-type owners are rejected by the service. |
| Name | VARCHAR(64), `UNIQUE(owner_name)` | Stored lower-cased, `^[a-z0-9][a-z0-9_-]{0,63}$`. Referenced by `connection:` in workflows, where it is matched case-insensitively. |
| Type | VARCHAR(32) | `vault` or `aws-secrets-manager` |
| Endpoint | VARCHAR(2048) | Normalized `https://host[:port]` (no path, query or userinfo). For AWS it is derived from the region. It also serves as the OIDC audience (research R2). |
| Settings | TEXT, JSON | Non-secret per-type settings, see below |
| IsDisabled | bool | |
| PassthroughEnabled | bool, default false | FR-024 |
| HealthStatus | VARCHAR(32) | `unknown` (initial), `reachable`, `unreachable`, `timeout`, `tls_error`, `denied_by_egress_policy`, `unexpected_status` |
| HealthCheckedUnix | timeutil.TimeStamp | |
| CreatedUnix / UpdatedUnix | timeutil.TimeStamp `created` / `updated` | |

Per-type `Settings`:

- `vault`: `auth_mount` (default `jwt`), `role` (required), `namespace` (optional)
- `aws-secrets-manager`: `region` (required, `^[a-z]{2}(-[a-z]+)+-\d$`), `role_arn` (required, `arn:aws[a-z-]*:iam::\d{12}:role/...`)

Validation:

- `Name` must be unique per owner. Lower-casing on save makes this case-insensitive.
- `Endpoint` must be `https`, except that `http` is accepted only when the host is a loopback IP. That exception is for tests and local dev. Loopback still has to be allowed through the egress list.
- On create and edit, the service runs a health check. The save succeeds even if the backend is unreachable, and the resulting status is shown. Rejecting the save would block setup before the backend trusts Gitea.

Secret settings: in 1.29 no connection setting is secret, because authentication is federated (research R2). FR-006 holds trivially. Any secret setting added later must use a separate encrypted, write-only column and the API's `*_set` boolean pattern ([contracts/rest-api.md](contracts/rest-api.md)).

State transitions: enabled ⇄ disabled, and any state → deleted (hard delete). Deleting a connection cascades to its grants. Lease rows are not deleted with the connection: they carry a backend snapshot, so revocation still works after the connection is disabled, edited or deleted. Resolution records keep a name snapshot.

## ActionSecretBackendGrant (grant)

Table `action_secret_backend_grant`. Each row is one rule of a connection's usage policy (FR-012).

| Field | Type | Notes |
|---|---|---|
| ID | int64 pk | |
| ConnectionID | int64 INDEX | |
| AllRepos | bool | true: every repository currently owned by the org |
| RepoIDs | []int64 JSON | Used when `AllRepos` is false; must be non-empty. Each repo must belong to the org at save time. |
| Environments | []string JSON | Empty means any environment or none |
| RequireProtectedRef | bool | Defaults to true when `Environments` is non-empty (FR-014). It may be set explicitly either way. |
| AllowPullRequestTarget | bool, default false | FR-016 |
| PathPrefixes | []string JSON | At least one. Each prefix is validated with the path rules (research R4), stored without a trailing `/`, and matched on whole segments. Not used for passthrough. |
| CreatedUnix / UpdatedUnix | | |

Matching, done in Go and never in SQL:

```text
permitted(ref, job) :=
  conn.Enabled && conn.OwnerID == job.Repo.OwnerID
  && !(run.IsForkPullRequest && run.TriggerEvent != "pull_request_target")
  && ∃ grant ∈ conn.Grants:
        (grant.AllRepos || job.RepoID ∈ grant.RepoIDs)
     && (len(grant.Environments) == 0 || job.Environment ∈ grant.Environments)
     && (!grant.RequireProtectedRef || job.RefProtected)
     && (!run.IsForkPullRequest || grant.AllowPullRequestTarget)
     && (ref.Passthrough || ∃ p ∈ grant.PathPrefixes: segments(p) is a prefix of segments(ref.Path))
```

Repository transfer: `conn.OwnerID == job.Repo.OwnerID` makes old grants inert. A repository deleted from a grant's list is ignored, and the UI prunes it on next save.

## ActionSecretBackendLease (lease)

Table `action_secret_backend_lease`. A backend credential Gitea must revoke when the job ends (FR-020, FR-024).

| Field | Type | Notes |
|---|---|---|
| ID | int64 pk | |
| TaskID | int64 INDEX | |
| RepoID / RunID / JobID | int64 | For audit |
| ConnectionID | int64 INDEX | |
| Kind | VARCHAR(32) | `vault_token` (resolution token holding dynamic leases) or `vault_passthrough_token` |
| BackendSnapshot | TEXT JSON | Endpoint, auth mount and namespace at issue time, so revocation works after the connection is edited or deleted |
| EncryptedToken | TEXT | `secret.EncryptSecret(setting.SecretKey, token)` |
| LeaseIDs | TEXT JSON | Dynamic lease IDs under this token, for renewal |
| TTLUnix | timeutil.TimeStamp | Current backend expiry, updated on renewal |
| ExpiresUnix | timeutil.TimeStamp INDEX | Task start plus the job time limit. Never renewed beyond this. |
| RevokeAttempts | int | |
| CreatedUnix | | |

Lifecycle:

```text
issued ──(task running, TTL < 2m, TTLUnix < ExpiresUnix)──▶ renewed ──▶ …
issued/renewed ──(task done | now ≥ ExpiresUnix)──▶ revoke-self ──ok──▶ row deleted, audit lease:revoke
                                                         └─fail──▶ RevokeAttempts++, retried next sweep (30s)
```

When the backend reports the token as already invalid or expired, revocation counts as success. AWS credentials never create rows.

## ActionSecretResolution (resolution record)

Table `action_secret_resolution`. One row per reference a task attempted (FR-025). It never holds values.

| Field | Type | Notes |
|---|---|---|
| ID | int64 pk | |
| RepoID | int64 INDEX | |
| RunID | int64 | |
| JobID | int64 INDEX | |
| TaskID | int64 INDEX | One per attempt, so re-runs get their own rows |
| SecretName | VARCHAR(255) | Key under `external-secrets` |
| ConnectionID | int64 | 0 if not found |
| ConnectionName | VARCHAR(255) | As written in the workflow |
| Path | VARCHAR(1024) | Evaluated path. Empty for passthrough or when evaluation failed. |
| SecretKey | VARCHAR(255) | Evaluated key. The column is named `secret_key` to avoid the SQL keyword `key`. |
| Version | VARCHAR(64) | Pinned version, or empty |
| IsPassthrough | bool | |
| Outcome | VARCHAR(48) | See outcomes below |
| LeaseIssued | bool | |
| CreatedUnix | | |

Outcomes, with the fixed user-facing messages defined in [contracts/workflow-syntax.md](contracts/workflow-syntax.md):

`resolved`, `not_enabled`, `fork_refused`, `connection_unavailable`, `not_permitted`, `invalid_path`, `invalid_reference`, `passthrough_disabled`, `passthrough_ttl_exceeded`, `denied_by_backend`, `not_found`, `version_unavailable`, `key_not_found`, `unreachable`, `timeout`, `denied_by_egress_policy`, `skipped`.

`skipped` covers references not attempted after another failed. Rows are deleted with their run, so the existing run deletion paths (run delete, `CleanupOldRuns`) must be extended to include this table.

## ActionSecretBackendFingerprint (ephemeral)

Table `action_secret_backend_fingerprint`. It lets Gitea drop job outputs that contain a resolved value (FR-021, research R10).

| Field | Type | Notes |
|---|---|---|
| ID | int64 pk | |
| TaskID | int64 INDEX | |
| Length | int | Byte length of the fingerprinted string |
| Digest | VARCHAR(64) | Hex HMAC-SHA256, key = HKDF(SECRET_KEY, "actions-external-secret", taskID) |

Rows are written in the same pass that builds the runner task. The lease sweeper deletes them 10 minutes after the task is done.

## Non-persisted entities

- **External reference**: the parsed form of one `external-secrets` entry: name, connection, raw path, key and version templates, passthrough flag. Built from `ActionRunJob.WorkflowPayload` at pick time ([contracts/workflow-syntax.md](contracts/workflow-syntax.md)).
- **Per-job identity**: an OIDC JWT with an `aud` equal to the connection endpoint and a 5-minute `exp`, plus the new `environment` and `fork` claims ([contracts/oidc-claims.md](contracts/oidc-claims.md)). It exists only in memory during the exchange.

## Relationships

```text
Organization 1──* ActionSecretBackend 1──* ActionSecretBackendGrant
ActionTask   1──* ActionSecretResolution *──0..1 ActionSecretBackend (by ID, name snapshot)
ActionTask   1──* ActionSecretBackendLease *──1 ActionSecretBackend (snapshot survives delete)
ActionTask   1──* ActionSecretBackendFingerprint
```

Deleting an organization deletes its connections and grants, following the existing org-deletion bean list in `services/org`. Repository deletion relies on the run cleanup above.

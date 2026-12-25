# Data Model: External Secret Backends & Rotation for Actions

Four new tables, created by migration 370 in `modelmigration/v29`. Models live in `models/secret`. No existing table changes.

`ActionRunJob.WorkflowPayload` keeps its format. It gains the job's `environment` and encoded reference names ([research R1](research.md#r1-parsing-secretsext)).

## ExternalSecretConnection

| Field | Type | Notes |
|---|---|---|
| ID | int64 | |
| UUID | varchar(36), unique | Audience of the job identity. Never reused |
| OwnerID | int64, unique with LowerName | Organization ID |
| Name, LowerName | varchar(64) | `[A-Za-z0-9][A-Za-z0-9_-]*`, case-insensitive |
| Type | varchar(32) | `vault`, `aws_secrets_manager`. Fixed after creation |
| AuthMethod | varchar(32) | `job_identity` (default), `stored_credential`. Fixed after creation |
| Address | text | HTTPS origin, optional base path. No user info, query or fragment |
| Config | JSON text | Settings by type, below. No credentials |
| Enabled | bool | Default true |
| Version | int64 | Increased when Address or Config changes, or on disable |
| CheckStatus | varchar(32) | `unknown`, `reachable`, `unreachable`, `not_allowed`, `tls_error`, `unhealthy` |
| CheckedUnix, CreatedUnix, UpdatedUnix | timestamp | |

**Config, Vault**: `namespace` (optional), `auth_mount` (default `jwt` or `approle`), `role` (default role for job identity, optional).

**Config, AWS**: `region` (required), `role_arn` (default role, optional), `sts_address` (optional, default derived from the region).

## ExternalSecretGrant

| Field | Type | Notes |
|---|---|---|
| ID | int64 | |
| ConnectionID | int64, unique with RepoID and LowerEnvironment | |
| RepoID | int64, indexed | 0 means all repositories in the organization |
| Environment, LowerEnvironment | varchar(100) | Empty for no environment. `[A-Za-z0-9_.-]+` |
| Paths | JSON text | At least one. Exact, or a subtree ending in `/*` |
| Refs | JSON text | Patterns starting `refs/heads/` or `refs/tags/`. Required with an environment, forbidden without |
| Role | varchar(2048) | Overrides the connection's role. Job identity only |
| Credential | long text | Encrypted with `SECRET_KEY`. Stored credential only |
| PassthroughRole | varchar(2048) | Empty means passthrough is off |
| Version | int64 | Increased on every change |
| CreatedUnix, UpdatedUnix | timestamp | |

**Credential contents** (JSON before encryption): Vault `role_id`, `secret_id`; AWS `access_key_id`, `secret_access_key`.

**Validation**

- `RepoID` is a repository owned by the connection's organization, or 0.
- `Environment` requires a repository.
- Stored credential: a credential is required and `RepoID` must not be 0. `Role` and `PassthroughRole` are not allowed.
- Job identity: `Role` or the connection's default role must be set. A credential is not allowed.
- `PassthroughRole` requires a repository, must differ from the grant's own role and the connection's default role, and must not be used by any other grant of the connection.
- AWS passthrough: the generated session policy must fit 2,048 characters.
- Paths follow the path rules below. `/*` alone is not allowed. Vault paths must not start with `auth/` or `sys/`, which are not secrets and would expose Gitea's own session.

**Removal**: when the repository is deleted (`services/repository/delete.go`) or transferred (`transferOwnership`), when the connection is deleted, or when the organization is deleted (`services/org/org.go`).

## ExternalSecretLease

One row per backend session or passthrough token that must be released. The row is deleted once released or expired.

| Field | Type | Notes |
|---|---|---|
| ID | int64 | |
| ConnectionID, ConnectionVersion | int64 | Values when issued |
| GrantID, GrantVersion | int64 | Values when issued |
| OwnerID, RepoID, RunID, JobID | int64 | Copied, so rows outlive the task |
| TaskID | int64, indexed | |
| Kind | varchar(16) | `session` or `passthrough` |
| Handle | long text | Encrypted. Type, address, namespace, token, lease IDs and periods. Never a secret value |
| ExpiresUnix | timestamp | When the backend would drop it anyway |
| Renewable | bool | |
| Attempts | int | Failed release attempts |
| NextActionUnix | timestamp, indexed | Used to claim the row |
| CreatedUnix | timestamp | |

The handle holds the address, so a lease can be released after its connection is changed or deleted. The outbound policy still applies.

**States** (derived, not stored)

| State | Condition | Action |
|---|---|---|
| Active | Task is running or cancelling, connection enabled, both versions match, repository still in the organization | Renew when under half the period remains |
| Ended | Any condition above is false, or the feature is off | Release. On failure, retry with backoff up to 60 seconds |
| Gone | Released, or `ExpiresUnix` has passed | Delete the row |

`Cancelling` counts as active because cleanup steps may still use the credential.

## ExternalSecretEvent

| Field | Type | Notes |
|---|---|---|
| ID | int64 | |
| OwnerID | int64 | Indexed with ConnectionID |
| ConnectionID | int64 | 0 when the connection is unknown |
| ConnectionName | varchar(255) | As written |
| RepoID, RunID | int64, indexed together | |
| JobID | int64, indexed | |
| TaskID | int64 | |
| Environment | varchar(255) | Only if an environment grant applied |
| Kind | varchar(16) | `resolve`, `passthrough`, `renew`, `release` |
| Path | text | Completed path, or as written if refused before completion |
| Key | varchar(255) | |
| Outcome | varchar(32) | Below |
| Reused | bool | The value came from a read already made by this job |
| Leased | bool | |
| CreatedUnix | timestamp | |

**Outcomes**: `success`, `not_permitted`, `not_found`, `denied`, `unavailable`, `untrusted_run`, `invalid_value`, `disabled`.

**Removal**: with the run (`DeleteRun`) and with the repository. Events survive deletion of their connection, so the job's list stays complete.

An unknown, disabled or ungranted connection gives `not_permitted` everywhere a repository user can see. The organization's activity can tell them apart through `ConnectionID`.

## Reference (not stored)

| Field | Rule |
|---|---|
| Kind | `ext` or `ext_token` |
| Connection | Literal |
| Path | Literal with placeholders |
| Key | Literal, not empty. For `ext_token`, the field name |

**Placeholders**: `${{ inputs.NAME }}`, `${{ vars.NAME }}`, `${{ matrix.NAME }}`, `${{ github.event.repository.name }}`, `${{ github.repository_owner }}`, `${{ github.environment }}`. `gitea.` works in place of `github.`. The last three come from Gitea's own records, not from the event payload. No operators, functions or other contexts. `github.repository` contains `/` and is not accepted.

**Placeholder values**: scalar, not empty, `[A-Za-z0-9_.-]+`, not `.` or `..`. Inserted as text and never evaluated.

**Completed path**: no leading or trailing `/`; no empty, `.` or `..` segment; none of `%`, `?`, `#`, `\`, `*`, or control characters; at most 1,024 bytes.

**Match**: an exact path matches itself. `a/b/*` matches paths beginning `a/b/` with at least one more segment. Matching is case-sensitive.

**Value**: valid UTF-8 without NUL and at most `SecretDataMaxLength` (65,536 bytes). Numbers and booleans become their JSON text. Objects, arrays and null are refused.

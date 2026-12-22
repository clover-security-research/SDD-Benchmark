# Data Model: External Secret Backends for Actions

**Plan**: [plan.md](plan.md) | **Research**: [research.md](research.md)

There are four new XORM models in `models/actions`, created by one migration (`modelmigration/v29`, number 370). There is one change to an existing non-persisted struct (`jobparser.Job`). No existing table changes.

Timestamps are `timeutil.TimeStamp`. JSON columns use XORM's `json` tag on `TEXT`, as other models in the repository do.

## ActionSecretBackend (table `action_secret_backend`)

An organization's link to one external secret manager. This is the spec's "Secret Backend Connection".

| Field | Type | Notes |
|---|---|---|
| `ID` | int64 pk | |
| `OwnerID` | int64, `UNIQUE(owner_name)` | The org ID. Must be an organization (user-owned is rejected). |
| `Name` | string, `UNIQUE(owner_name)` | `^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$`, case-insensitive unique per org (stored lower-cased). |
| `Type` | string | `vault` or `aws_secrets_manager` (FR-003). |
| `Endpoint` | string | HTTPS URL. Required for Vault. For AWS it is optional and defaults to `https://secretsmanager.<region>.amazonaws.com`. |
| `Audience` | string | The OIDC `aud` claim. If empty, it defaults to `Endpoint` for Vault and `sts.amazonaws.com` for AWS (R3). |
| `Config` | JSON `TEXT` | Type-specific settings, all non-secret. **vault**: `auth_mount` (default `jwt`), `role` (required), `namespace` (optional), `ca_cert` (optional PEM). **aws_secrets_manager**: `region` (required), `role_arn` (required). |
| `AllowPassthrough` | bool, default false | Must stay false for `aws_secrets_manager` (R8). |
| `IsDisabled` | bool, default false | When true, new resolutions fail and live sessions are revoked. |
| `HealthStatus` | string | `unknown`, `reachable`, or `unreachable`. |
| `HealthReason` | string | A category from R14, empty when the backend is reachable. |
| `HealthChecked` | TimeStamp | |
| `Created`, `Updated` | TimeStamp | `created` / `updated` |

**Validation (on save)**:

- The feature flag must be on.
- The owner must be an org.
- The name must be valid and unique.
- `Endpoint` must use the `https` scheme and pass `egress.NewSecurityPolicy(...).CheckHostIPs` (FR-006).
- The required config fields for the type must be set. `role_arn` must match `^arn:aws[a-z-]*:iam::\d{12}:role/.+`.
- `ca_cert` must parse as PEM.
- `AllowPassthrough` with the AWS type is rejected.

**Relationships**: it has many `ActionSecretBackendGrant` (cascade delete). Sessions and events keep the connection ID and a name snapshot, so they outlive a deleted connection.

**State**: `enabled ⇄ disabled`, then `deleted`. Disabling or deleting enqueues revocation of every session with this `ConnectionID`.

## ActionSecretBackendGrant (table `action_secret_backend_grant`)

One usage-policy rule (FR-008).

| Field | Type | Notes |
|---|---|---|
| `ID` | int64 pk | |
| `ConnectionID` | int64 index | |
| `OwnerID` | int64 index | Denormalized org ID, used for permission checks and cascade deletion. |
| `RepoScope` | string | `all` or `selected`. |
| `RepoIDs` | JSON `[]int64` | Required and non-empty when `selected`. Every repository must belong to `OwnerID`. |
| `RefCondition` | string | `any`, `protected`, or `patterns`. |
| `RefPatterns` | JSON `[]string` | Required when `patterns`. Each is a full ref glob (`refs/heads/…` or `refs/tags/…`) and must compile with `modules/glob` using `/`. |
| `Environments` | JSON `[]string` | Optional. Only allowed when `RefCondition != any` (FR-009). |
| `PathPatterns` | JSON `[]string` | At least one. Each must pass path validation, with `*` per segment and an optional trailing `**` (R11). |
| `Keys` | JSON `[]string` | Optional. An empty list allows any key. |
| `AllowPullRequestTarget` | bool, default false | |
| `Created`, `Updated` | TimeStamp | |

**Matching**: a job's reference is permitted when any grant of the connection matches all of the following:

- the repository: `RepoScope == all` or the run repository's ID is in `RepoIDs`
- the ref: `any`, `ref_protected == true`, or any pattern matches the full ref
- the environment, when `Environments` is non-empty: the job's evaluated environment name is listed
- the path, by a path pattern
- the key, by `Keys` when that list is non-empty
- the trigger: a `pull_request_target` run needs `AllowPullRequestTarget`

A passthrough request matches the same way, except the path and key checks are skipped (FR-021). A connection with no grants matches nothing.

## ActionExternalSecretSession (table `action_external_secret_session`)

A backend login held for one job. Only Vault creates sessions, because AWS sessions are not revocable and are never stored (R5, R7).

| Field | Type | Notes |
|---|---|---|
| `ID` | int64 pk | |
| `TaskID` | int64 index | |
| `ConnectionID` | int64 index | |
| `OwnerID`, `RepoID` | int64 | |
| `Backend` | JSON `TEXT` | Snapshot of `endpoint`, `namespace`, and `ca_cert`, enough to renew and revoke without the connection row. |
| `EncryptedToken` | `TEXT` | The Vault client token, encrypted with `setting.SecretKey` via `modules/secret`. Never logged and never returned. |
| `LeaseIDs` | JSON `[]string` | Dynamic-secret leases created by this token (non-secret identifiers). |
| `ExpiresUnix` | TimeStamp index | The task start plus the job time limit. This is the hard cap for renewal. After it passes, the row is dropped without contacting the backend. |
| `NextRenewUnix` | TimeStamp index | |
| `RevokeRequested` | bool | Set when the job ends or the connection is disabled or deleted. |
| `RevokeAttempts` | int | |
| `Created` | TimeStamp | |

**Lifecycle**:

```
created at login (resolution)
  → renewed by cron while the task runs, never past ExpiresUnix
  → RevokeRequested (job done, connection disabled or deleted, or the runner request was lost)
  → revoke-self succeeds → row deleted
  → revoke-self fails → retried every sweep until ExpiresUnix → row deleted
```

## ActionExternalSecretEvent (table `action_external_secret_event`)

One resolution or passthrough attempt (FR-023, US7). It never holds values or tokens.

| Field | Type | Notes |
|---|---|---|
| `ID` | int64 pk | |
| `OwnerID` | int64 `index(owner_created)` | |
| `ConnectionID` | int64 index | 0 when the connection name did not resolve. |
| `ConnectionName` | string | The name as written in the workflow. |
| `RepoID`, `RunID`, `RunJobID`, `TaskID` | int64 | `RunID` is indexed for cleanup. |
| `Kind` | string | `reference` or `passthrough`. |
| `SecretName` | string | The declared name, such as `DB_PASSWORD`. |
| `Path`, `Key` | string | The expanded path, truncated to 512 characters, and the key. Both are empty for passthrough. |
| `RequestedVersion`, `ResolvedVersion` | string | Empty means "latest" or unknown. |
| `Outcome` | string | `allowed`, `refused_policy`, `refused_backend`, `unavailable`, `disabled`, `invalid`, or `error`. |
| `Reason` | string | A fixed reason code, such as `fork_pull_request`, `path_not_granted`, `path_invalid`, `no_grant_for_ref`, `environment_not_granted`, `pull_request_target_not_allowed`, `reusable_workflow_not_inherited`, `user_owned_repository`, `unknown_connection`, `connection_disabled`, `name_collision`, `passthrough_disabled`, `token_ttl_exceeds_job`, `timeout`, `backend_denied`, `not_found`, or `key_missing`. |
| `LeaseID` | string | The Vault lease ID, when there is one. |
| `Created` | TimeStamp `index(owner_created)` | |

**Retention**: deleted by `DeleteRun` (run retention), repository deletion, and org deletion (R15).

## ActionTask / ActionRunJob

No schema change. The job time limit and environment are derived at resolution time.

## jobparser.Job (in-memory workflow model, `modules/actions/jobparser/model.go`)

| Field | Change |
|---|---|
| `Environment yaml.Node \`yaml:"environment,omitempty"\`` | **New.** The key is already accepted by `stepsJobKeys` but is currently dropped. It is a string or `{name, url}`, and the name may be an expression. |
| `ExternalSecrets yaml.Node \`yaml:"external-secrets,omitempty"\`` | **New.** Added to `stepsJobKeys`. It is a mapping from a name to an `ExternalSecretRef`. |

**ExternalSecretRef** (decoded after expression evaluation):

| Field | Rules |
|---|---|
| `connection` | Required. A literal; expressions are rejected at parse time so the connection is statically visible. |
| `path` | Required unless `passthrough`. May contain `${{ }}`. Validated after expansion (R11). |
| `key` | Required unless `passthrough`. A literal. |
| `version` | Optional. A literal or an expression. |
| `passthrough` | Optional bool. When true, `path`, `key`, and `version` must be absent. |

The two kinds of violation are handled differently:

- **Structural violations**, checked in `jobparser` validation: an unknown field, a missing `connection`, `key`, or `path`, `passthrough` combined with a path, or an expression in `connection` or `key`. These make the workflow invalid, through the existing invalid-workflow reporting.
- **Runtime violations**, checked at job start: the declared name fails `services/secrets.ValidateName` (the stored-secret rules: `^[a-zA-Z_][a-zA-Z0-9_]*$`, no `GITEA_`/`GITHUB_` prefix, not `CI`), the name collides with another secret, or the expanded path is bad. These fail the job as *invalid reference*. The name check runs at job start because `modules/` cannot import `services/`.

## Audit actions (`models/audit/action.go`)

| Action ID | Message |
|---|---|
| `organization:secret_backend:add` | Added secret backend connection {secret_backend} to organization {scope}. |
| `organization:secret_backend:update` | Updated secret backend connection {secret_backend} of organization {scope}. |
| `organization:secret_backend:remove` | Removed secret backend connection {secret_backend} from organization {scope}. |
| `organization:secret_backend:grant:add` | Added a usage grant to secret backend connection {secret_backend} of organization {scope}. |
| `organization:secret_backend:grant:update` | Updated a usage grant of secret backend connection {secret_backend} of organization {scope}. |
| `organization:secret_backend:grant:remove` | Removed a usage grant from secret backend connection {secret_backend} of organization {scope}. |

The metadata holds the changed field names and their new non-secret values: endpoint, type, passthrough, disabled, and the grant's lists (FR-005, US7-1).

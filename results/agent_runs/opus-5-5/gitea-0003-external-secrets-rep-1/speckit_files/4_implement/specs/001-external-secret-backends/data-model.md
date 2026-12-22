# Data Model: External Secret Backends for Actions

The persisted models live in `models/actions/`. Three new tables are added by one migration in `modelmigration/v29/` (next number after 369). No existing table changes. Values and backend tokens are never persisted (FR-014, SC-008).

## ActionSecretBackend (table `action_secret_backend`)

A secret backend connection owned by an organization.

| Field | Type | Notes |
|---|---|---|
| ID | int64 pk autoincr | |
| OwnerID | int64, `UNIQUE(owner_name)`, index | Org ID. Must be an organization (user owners rejected) |
| Name | string VARCHAR(255), `UNIQUE(owner_name)` | Case-insensitive unique per org; stored lower-cased. `[a-z0-9_-]`, 1–64 chars. Referenced by `connection:` in workflows |
| Type | string VARCHAR(32) | Enum `vault` \| `aws-secrets-manager` (FR-004); other values rejected |
| Endpoint | string TEXT | `https://` URL (Vault). For AWS optional override; empty = regional default |
| Config | `SecretBackendConfig` JSON TEXT | Type-specific, non-sensitive, see below |
| HealthStatus | string VARCHAR(16) | `unknown` \| `reachable` \| `unreachable` \| `blocked` |
| HealthCheckedUnix | timeutil.TimeStamp | 0 = never |
| CreatedUnix / UpdatedUnix | timeutil.TimeStamp `created`/`updated` | |

`SecretBackendConfig` (JSON):

| Field | Vault | AWS | Notes |
|---|---|---|---|
| AuthMount | required, default `jwt` | — | Vault JWT auth mount path |
| Role | required | required (role ARN) | Default role; grants may override (research R15) |
| Audience | default = endpoint URL | default `sts.amazonaws.com` | `aud` of the minted JWT |
| Namespace | optional | — | `X-Vault-Namespace` |
| CACertPEM | optional | optional | Public CA bundle for private TLS (Vault, or an AWS endpoint override) |
| Region | — | required | e.g. `eu-central-1` |

Validation (shared by UI form and API, FR-024): name format and uniqueness, enum type, `https` scheme (plain `http` refused), endpoint passes `egress.NewSecretBackendPolicy().CheckHostIPs` (FR-006), PEM parses, AWS role is an ARN `arn:aws:iam::<12 digits>:role/...`.

No sensitive fields exist in this release (research R14). Deleting a connection deletes its grants in the same transaction. The leases of running jobs on that connection are revoked by the next sweep (spec edge case).

## ActionSecretBackendGrant (table `action_secret_backend_grant`)

A usage-policy grant. A connection's policy is the union of its grants (FR-009).

| Field | Type | Notes |
|---|---|---|
| ID | int64 pk autoincr | |
| BackendID | int64 index | → ActionSecretBackend.ID |
| AllRepos | bool | true = every repo currently owned by the org |
| RepoIDs | []int64 JSON TEXT | Used when `AllRepos` is false; stable repo IDs, never names |
| PathPatterns | []string JSON TEXT | ≥1 unless passthrough-only. Glob with `/` separator, `*` one segment, `**` any depth (research R6) |
| Environments | []string JSON TEXT | Empty = any (including none) |
| ProtectedRefsOnly | bool | Requires `ref_protected` |
| AllowPullRequestTarget | bool default false | FR-020 |
| AllowPassthrough | bool default false | FR-021 |
| Role | string | Optional override of connection role |
| CreatedUnix / UpdatedUnix | timeutil.TimeStamp | |

Validation: the selected repos must belong to the org when the grant is saved. At least one path pattern or `AllowPassthrough` is required. Patterns are checked with the path charset and segment rules. Environment names must be non-empty.

Matching rules: see research R6. When the grant is evaluated at resolution time, `repo.OwnerID == backend.OwnerID` is checked again, so grants stop applying to a repository that was transferred away.

## ActionTaskExternalSecret (table `action_task_external_secret`)

Holds the job lease record and the resolved-reference listing. There is one row per reference that a task resolved, or tried to resolve, at start.

| Field | Type | Notes |
|---|---|---|
| ID | int64 pk autoincr | |
| TaskID | int64 index | → ActionTask.ID |
| RepoID, RunID, RunAttemptID, JobID | int64 | Denormalized for listing/audit |
| BackendID | int64 index | 0 if connection missing |
| BackendName | string | As referenced, kept after rename/delete |
| Role | string | The backend role the job logged in with, so the sweep can log in again after a restart. Identifier only |
| Name | string | Secret name the job receives |
| Path | string TEXT | Evaluated, normalized path (empty for passthrough) |
| Key | string | |
| Kind | string VARCHAR(16) | `value` \| `passthrough` |
| Outcome | string VARCHAR(16) | `resolved` \| `denied` \| `failed` \| `skipped` |
| LeaseID | string TEXT | Vault lease ID; Vault passthrough token accessor; empty otherwise. Identifier only, never a credential |
| LeaseState | string VARCHAR(16), index | `none` \| `active` \| `revoked` \| `expired` |
| LeaseExpiresUnix | timeutil.TimeStamp | Current backend expiry; always ≤ DeadlineUnix |
| DeadlineUnix | timeutil.TimeStamp | Task start + `ENDLESS_TASK_TIMEOUT` (FR-018) |
| CreatedUnix / UpdatedUnix | timeutil.TimeStamp | |

Index on `(lease_state, lease_expires_unix)` for the sweep.

### Lease state transitions

```text
none ──(leased read / passthrough issued)──▶ active
active ──(renew OK)──▶ active  (LeaseExpiresUnix advanced, capped at DeadlineUnix)
active ──(task final status, revoke OK)──▶ revoked
active ──(now ≥ LeaseExpiresUnix or DeadlineUnix, revoke not possible)──▶ expired
```

State changes are conditional updates (`WHERE lease_state = 'active'`), which makes them safe with several instances. Rows are deleted with their run by the existing Actions run cleanup (`cleanup_action_runs`).

## In-memory only (never persisted)

- **Job backend session**: Holds the Vault client token for a task, plus any passthrough child token, kept in a process-local map keyed by TaskID. It exists only for jobs with leases or passthrough, and is dropped after revoke-self (research R7).
- **Resolved values**: Exist only in the `runnerv1.Task.Secrets` map returned to the runner.
- **Minted OIDC JWT**: Valid for 5 minutes, used for one login exchange.

## Workflow-side entity: External secret reference

This is not persisted on its own. It lives in `ActionRunJob.WorkflowPayload` as the job key `external-secrets` (see [contracts/workflow-syntax.md](contracts/workflow-syntax.md)).

| Field | Required | Notes |
|---|---|---|
| (map key) | yes | Secret name, same rules as stored secret names (`services/secrets/validation.go`); uppercased like stored secrets |
| connection | yes | Connection name in the run repository's org |
| path | unless passthrough | Literal or expression, evaluated at job start |
| key | Vault: yes; AWS: optional | |
| passthrough | no, default false | Mutually exclusive with `path`/`key` |

## Relationships

```text
Organization 1──* ActionSecretBackend 1──* ActionSecretBackendGrant *──* Repository (by ID, same org)
ActionTask 1──* ActionTaskExternalSecret *──1 ActionSecretBackend (soft, by ID + name snapshot)
```

## Audit events (models/audit/action.go)

See [contracts/audit-events.md](contracts/audit-events.md).

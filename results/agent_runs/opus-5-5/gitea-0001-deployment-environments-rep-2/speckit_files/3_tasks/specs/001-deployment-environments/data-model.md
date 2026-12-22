# Data Model: Deployment Environments & Approval Gates

Phase 1 output for [plan.md](plan.md). All new models live in `models/actions/` and are registered with `db.RegisterModel` in `init()`.

## Migrations

One migration in `modelmigration/v29/` is registered as `newMigration(370, ...)` in `modelmigration/migrations.go`. It does the following:

- Creates every new table below, including the 1.29 tables, so 1.29 needs no migration.
- Adds `environment_name` and `deployment_id` to `action_run_job`.
- Adds `environment_id` to `secret` and `action_variable`, and rebuilds their unique indexes.
- Adds `deployment_id` to `notification`.

## New tables

### `action_environment` (Environment)

| Field | Type | Notes |
|---|---|---|
| ID | int64 pk | |
| OwnerID | int64 | Index. Non-zero only for organisation environments (1.29) |
| RepoID | int64 | Index. Non-zero only for repository environments |
| Name | varchar(255) | Display name as entered |
| LowerName | varchar(255) | `UNIQUE(owner_repo_lower_name)` together with OwnerID and RepoID (FR-003, case-insensitive) |
| URL | text | Optional. Must be http/https when set |
| WaitTimerMinutes | int | 0 = none. Allowed range 1–43200 (FR-022) |
| RequiredApprovals | int | 0 when there are no reviewers. Otherwise 1 ≤ N ≤ count(reviewers) (FR-013) |
| RestrictRepos | bool | 1.29. Org only. When true, only repos listed in `action_environment_repo` can see it |
| GateURL | text | 1.29. Empty = no external gate |
| GateSecret | text | 1.29. Encrypted with `secret_module.EncryptSecret`. Write-only (FR-026) |
| Created, Updated | TimeStamp | |

Validation:
- Name must match `^[A-Za-z0-9._-]{1,255}$`.
- Exactly one of OwnerID and RepoID is set.
- Names cannot be changed after creation.

Derived value: `IsProtected()` is true when the environment has reviewers, `WaitTimerMinutes > 0`, branch policies or `GateURL != ""`.

### `action_environment_reviewer`

| Field | Type | Notes |
|---|---|---|
| ID | int64 pk | |
| EnvironmentID | int64 | Index |
| UserID | int64 | Set this or TeamID, not both |
| TeamID | int64 | Must be a team of the repository's owner organisation |

Validation:
- At most 10 rows per environment.
- No duplicate rows.
- A listed user or team must have at least read access to Actions in the repo when saved. Access is re-checked when an approval is counted.

### `action_environment_branch_policy`

| Field | Type | Notes |
|---|---|---|
| ID | int64 pk | |
| EnvironmentID | int64 | Index |
| Type | smallint | 1 = branch, 2 = tag |
| Pattern | varchar(255) | Exact name or glob compiled with `modules/glob` using separator `/`. `UNIQUE(env_type_pattern)` |

No rows means every ref is allowed. Branch rules match only `refs/heads/<x>` and tag rules only `refs/tags/<x>`.

### `action_environment_repo` (1.29)

| Field | Type | Notes |
|---|---|---|
| EnvironmentID | int64 | `UNIQUE(env_repo)` |
| RepoID | int64 | `UNIQUE(env_repo)` |

### `action_deployment` (Deployment, deployment history for FR-036)

| Field | Type | Notes |
|---|---|---|
| ID | int64 pk | |
| RepoID | int64 | Index `(repo_id, environment_id, id)` for history and "last successful" lookups |
| RunID | int64 | Index |
| RunAttemptID | int64 | `UNIQUE(attempt_env)` |
| Attempt | int64 | Copied for display and audit |
| EnvironmentID | int64 | `UNIQUE(attempt_env)`. For shadowed environments this is the resolved repository environment. Org rules are evaluated live |
| EnvironmentName | varchar(255) | Name at the time of the deployment, kept if the environment is later deleted |
| CommitSHA | varchar(64) | |
| Ref | varchar(255) | `run.Ref`, the ref the branch policy was checked against |
| WorkflowID | varchar(255) | Workflow file name |
| TriggerUserID | int64 | The attempt's trigger user |
| PreviousDeploymentID | int64 | The previous deployment of the same run and environment (re-run link, FR-023). 0 = none |
| Status | smallint | See state machine below |
| StatusReason | varchar(255) | Machine reason key, such as `env_not_found`, `branch_not_allowed`, `fork_not_allowed`, `environment_deleted`, `expired` or `rejected` |
| WaitUntil | TimeStamp | 0 when there is no wait timer |
| HeldAt, ReleasedAt, FinishedAt | TimeStamp | |
| Created, Updated | TimeStamp | |

Bypass is recorded as a decision. `Status` becomes `released` and `Bypassed=true` is derivable from the decisions.

### `action_deployment_decision` (Deployment decision)

| Field | Type | Notes |
|---|---|---|
| ID | int64 pk | |
| DeploymentID | int64 | Index |
| Kind | smallint | 1 = approve, 2 = reject, 3 = gate_approve, 4 = gate_reject, 5 = bypass |
| ActorID | int64 | User for kinds 1, 2 and 5. 0 for gate decisions |
| GateRequestID | int64 | For kinds 3 and 4 |
| Comment | text | Optional for approve. Required (≤ 1000 characters) for reject and bypass |
| BypassedGates | varchar(255) | Kind 5 only. Comma list from `reviewers`, `wait_timer` and `external_gate` |
| Counted | bool | Set to true at release time for approvals that made up quorum (spec Assumption on quorum) |
| Created | TimeStamp | |

Decision rows are never updated or deleted, except for `Counted`, which is written once at release.

### `action_deployment_gate_request` (Gate request, 1.29)

| Field | Type | Notes |
|---|---|---|
| ID | int64 pk | |
| DeploymentID | int64 | Index |
| TokenHash | varchar(64) | `UNIQUE`. Salted SHA-256 of the callback credential |
| TokenSalt | varchar(32) | |
| Used | bool | Set by the conditional update `WHERE used = false` |
| DeliveryAttempts | int | |
| LastDeliveryError | text | |
| Outcome | smallint | 0 = pending, 1 = approved, 2 = rejected, 3 = blocked (egress), 4 = failed |
| Created, Updated | TimeStamp | |

## Changed tables

| Table | New column | Notes |
|---|---|---|
| `action_run_job` | `EnvironmentName varchar(255)` | Resolved name (expressions evaluated). Empty = no environment |
| `action_run_job` | `DeploymentID int64` index | 0 = no deployment. `cloneRunJobForAttempt` resets it for re-run jobs and keeps it for pass-through jobs |
| `secret` | `EnvironmentID int64 NOT NULL DEFAULT 0` | Unique index becomes `UNIQUE(owner_repo_env_name)` |
| `action_variable` | `EnvironmentID int64 NOT NULL DEFAULT 0` | Unique index becomes `UNIQUE(owner_repo_env_name)` |
| `notification` | `DeploymentID int64` | Used by the new `NotificationSourceDeployment` |

`FindSecretsOptions` and `FindVariablesOpts` gain `EnvironmentID optional.Option[int64]`. When it is unset, the query adds `environment_id = 0`, so existing callers never see environment values.

`jobparser.Job` (not persisted as its own table) gains `RawEnvironment yaml.Node \`yaml:"environment,omitempty"\``, which is stored inside `WorkflowPayload`.

## Deployment state machine

```text
 (job reaches gate step in emitter)
          │
          ├─ env missing / fork→protected / branch disallowed ──► rejected (job → failure)
          │
          ▼
        held ──all gates pass (re-checked now)──► released ──first task picked──► running
          │                                                         │
          ├─ eligible reject ─────────► rejected                    ├─ jobs all success ─► succeeded
          ├─ run cancelled ───────────► cancelled                   └─ any job failure/cancel ─► failed
          ├─ timeout cron ────────────► expired
          ├─ env deleted ─────────────► rejected (environment_deleted)
          └─ break-glass (1.29) ──────► released (bypass decision recorded)
```

- Every transition is a conditional update `WHERE status = <from>`, so concurrent approve, reject, cancel and expire calls can't both win.
- An unprotected environment goes `held → released` in the same emitter pass. It still gets a deployment row for history.
- `running`, `succeeded` and `failed` are derived when the deployment's jobs change status, through `WorkflowJobStatusUpdate` handling in `services/actions`.

## Relationships

```text
Repository 1─* Environment 1─* Reviewer
Organisation 1─* Environment 1─* BranchPolicy
                 Environment 1─* Secret / ActionVariable (environment_id)
                 Environment *─* Repository (environment_repo, org only)
ActionRunAttempt 1─* Deployment *─1 Environment
Deployment 1─* ActionRunJob (deployment_id)
Deployment 1─* Decision
Deployment 1─* GateRequest 1─* Decision (gate kinds)
Deployment 0..1─1 Deployment (previous_deployment_id)
```

## Deletion behaviour

- Deleting an environment:
  - removes its reviewers, policies, secrets, variables and repo links;
  - rejects held deployments with reason `environment_deleted`;
  - keeps the deployment and decision rows, which hold `EnvironmentName`, so history survives.
- Deleting a repository or organisation removes its environments and deployments through the existing `DeleteRepository` and `DeleteOrganization` bean lists.
- Run retention (`RUN_RETENTION_DAYS`) deleting a run also deletes that run's deployments, decisions and gate requests (see research R11).

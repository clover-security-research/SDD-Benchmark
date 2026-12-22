# Data Model: Deployment Environments & Approval Gates

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Research**: [research.md](research.md)

All tables are new and created by one migration (`modelmigration/v29/v370.go`, "Add Actions deployment environment tables"). Existing tables are not changed. Go models live in `models/actions/` and are registered with `db.RegisterModel`. Timestamps use `timeutil.TimeStamp`.

## Entity overview

```text
action_environment 1───* action_environment_reviewer
        │ 1───* action_environment_secret
        │ 1───* action_environment_variable
        │ 1───* action_deployment *───1 action_run_job (unique job_id)
                         │ 1───* action_deployment_decision
                         │ 1───0..1 action_deployment_gate
```

## action_environment (`ActionEnvironment`)

| Field | Type / XORM | Notes |
|-------|-------------|-------|
| ID | int64 pk | |
| OwnerID | int64 `INDEX UNIQUE(owner_repo_name) NOT NULL DEFAULT 0` | Org ID for organisation environments; 0 for repository environments (same convention as `secret`) |
| RepoID | int64 `INDEX UNIQUE(owner_repo_name) NOT NULL DEFAULT 0` | Repository ID; 0 for organisation environments |
| Name | VARCHAR(255) NOT NULL | Display name as entered |
| LowerName | VARCHAR(255) `UNIQUE(owner_repo_name) NOT NULL` | For case-insensitive uniqueness and lookup |
| URL | TEXT | Optional; must be `http`/`https` |
| RequiredApprovals | int `NOT NULL DEFAULT 0` | 0 = no reviewer rule; otherwise 1..len(potential reviewers) |
| PreventSelfReview | bool `NOT NULL DEFAULT TRUE` | FR-017 |
| WaitTimerMinutes | int `NOT NULL DEFAULT 0` | 0 = none, else 1..43200 |
| RefPolicies | `[]RefPolicy` `JSON TEXT` | Empty = all refs allowed. `RefPolicy{Type: "branch"\|"tag", Pattern string}` |
| GateURL | TEXT | Empty = no external gate |
| GateSecret | TEXT | Encrypted with `secret_module.EncryptSecret(setting.SecretKey, …)`, write-only |
| GateTimeoutMinutes | int `NOT NULL DEFAULT 1440` | 1..43200 |
| CreatedUnix / UpdatedUnix | `created` / `updated` | |

**Validation** (service layer, `services/actions/environment.go`):

- Exactly one of OwnerID and RepoID is non-zero. OwnerID must be an organisation.
- Name: 1–255 characters, trimmed, no control characters, no `/`. Names are unique case-insensitively within the same owner or repository.
- URL and GateURL: `http`/`https` only. GateURL must pass `egress.NewWebhookPolicy().CheckHostIPs` when saved.
- `RequiredApprovals ≤ |potential reviewers|`, where potential reviewers are the listed users plus the active members of listed teams, de-duplicated. If `RequiredApprovals > 0`, at least one reviewer is required. Reviewer lists are capped at 20 entries and ref policies at 50.
- RefPolicy patterns: non-empty, at most 255 characters, and must compile with `modules/glob`.

**Derived**: `HasProtectionRules() = RequiredApprovals > 0 || WaitTimerMinutes > 0 || len(RefPolicies) > 0 || GateURL != ""`. Without protection rules the job proceeds immediately (FR-010). The settings page warns when an environment has secrets but no rules.

## action_environment_reviewer (`ActionEnvironmentReviewer`)

| Field | Type / XORM | Notes |
|-------|-------------|-------|
| ID | int64 pk | |
| EnvironmentID | int64 `INDEX UNIQUE(env_reviewer) NOT NULL` | |
| ReviewerType | int `UNIQUE(env_reviewer) NOT NULL` | 1 = user, 2 = team |
| ReviewerID | int64 `INDEX UNIQUE(env_reviewer) NOT NULL` | user.id or team.id |

Teams must belong to the organisation that owns the environment (repository owner for repository environments). These rows are removed when the referenced user or team is deleted.

## action_environment_secret (`ActionEnvironmentSecret`)

| Field | Type / XORM | Notes |
|-------|-------------|-------|
| ID | int64 pk | |
| EnvironmentID | int64 `INDEX UNIQUE(env_name) NOT NULL` | |
| Name | VARCHAR(255) `UNIQUE(env_name) NOT NULL` | Uppercased; validated with `services/secrets.ValidateName` |
| Data | LONGTEXT | Encrypted. Never returned by the UI, API, logs or audit (FR-004) |
| Description | TEXT | ≤ 4096 runes |
| CreatedUnix / UpdatedUnix | | |

## action_environment_variable (`ActionEnvironmentVariable`)

| Field | Type / XORM | Notes |
|-------|-------------|-------|
| ID | int64 pk | |
| EnvironmentID | int64 `INDEX UNIQUE(env_name) NOT NULL` | |
| Name | VARCHAR(255) `UNIQUE(env_name) NOT NULL` | Uppercased; same rules as `ActionVariable` |
| Data | LONGTEXT | Plain text, like existing variables |
| Description | TEXT | |
| CreatedUnix / UpdatedUnix | | |

## action_deployment (`ActionDeployment`)

One row per attempt of one job against one environment. Reruns create a new row.

| Field | Type / XORM | Notes |
|-------|-------------|-------|
| ID | int64 pk | |
| RepoID | int64 `INDEX(repo_env_status) NOT NULL` | |
| OwnerID | int64 `INDEX NOT NULL` | Repository owner |
| EnvironmentID | int64 `INDEX(repo_env_status) NOT NULL` | May point to a deleted environment |
| EnvironmentName | VARCHAR(255) NOT NULL | Copied at creation for history |
| EnvironmentOwnerID | int64 NOT NULL | Organisation ID if the org environment was used, else 0 |
| RunID | int64 `INDEX NOT NULL` | |
| RunAttemptID | int64 NOT NULL | |
| JobID | int64 `UNIQUE NOT NULL` | `action_run_job.id`. The unique index ensures the job proceeds only once (FR-011) |
| CommitSHA | VARCHAR(64) `INDEX NOT NULL` | |
| Ref | VARCHAR(255) NOT NULL | |
| WorkflowID | VARCHAR(255) NOT NULL | Workflow file name, for the audit |
| TriggerUserID | int64 NOT NULL | `run.TriggerUserID` |
| AttemptTriggerUserID | int64 NOT NULL | Who triggered this attempt (rerun) |
| Status | `DeploymentStatus` int `INDEX(repo_env_status) INDEX(status_wait) INDEX(status_created) NOT NULL` | See state machine |
| ReleaseKind | int NOT NULL DEFAULT 0 | How it was released: 1 no-rules, 2 rules satisfied, 3 break-glass |
| Reason | VARCHAR(255) | Code for rejection or refusal: `reviewer`, `branch_policy`, `gate`, `gate_timeout`, `gate_delivery`, `expired`, `environment_deleted`, `not_found` |
| WaitUntil | timeutil.TimeStamp `INDEX(status_wait)` | `Created + WaitTimerMinutes`; 0 if no timer |
| GateDeadline | timeutil.TimeStamp | 0 if no gate |
| Created | `created INDEX(status_created)` | Time it entered "awaiting approval" |
| Decided | timeutil.TimeStamp | Time it was released or rejected |
| Stopped | timeutil.TimeStamp | Time the job finished |
| Updated | `updated` | |

### DeploymentStatus state machine

```text
                    ┌──────────── refused  (branch policy; terminal, no secrets, break-glass not allowed)
 (job reaches gate) │
        ───────────►├──► approved ──► running ──► success | failure | cancelled   (no protection rules: created directly as approved)
                    │       ▲
                    └──► waiting ──┬── all rules satisfied / break-glass ──┘
                                   ├── reviewer reject | gate reject | gate timeout | delivery failed ──► rejected
                                   ├── 30 days without a decision ──────────────────────────────────────► expired
                                   ├── run cancelled ───────────────────────────────────────────────────► cancelled
                                   └── environment deleted ─────────────────────────────────────────────► rejected
```

- Values: `waiting=1, approved=2, rejected=3, refused=4, expired=5, cancelled=6, running=7, success=8, failure=9`.
- Every transition is a conditional `UPDATE … WHERE status = <from>`. Only the writer whose update affects one row performs the side effects (job status change, audit entry, notifications).
- `waiting → approved` happens in the same transaction as the job's `Blocked → Waiting`. `rejected`, `refused` and `expired` set the job to `Failure` with an error summary; `cancelled` sets it to `Cancelled`. Dependent jobs are then skipped by the emitter (FR-013).
- `approved → running` happens when a task is created. `running → success|failure|cancelled` follows the job result through the existing job-finished notification path.
- Release condition, checked against the current configuration and eligibility (FR-012): `status = waiting AND now ≥ WaitUntil AND eligibleApprovals ≥ env.RequiredApprovals AND (env.GateURL == "" OR gate.decision = approved)`.

## action_deployment_decision (`ActionDeploymentDecision`)

| Field | Type / XORM | Notes |
|-------|-------------|-------|
| ID | int64 pk | |
| DeploymentID | int64 `INDEX UNIQUE(deployment_actor) NOT NULL` | |
| Kind | int `UNIQUE(deployment_actor) NOT NULL` | 1 reviewer, 2 gate, 3 system, 4 break-glass |
| ActorID | int64 `UNIQUE(deployment_actor) NOT NULL` | User ID for reviewer and break-glass decisions; −2 (Gitea Actions) for gate and system decisions |
| State | int NOT NULL | 1 approved, 2 rejected |
| Comment | TEXT | Optional reviewer or gate comment, ≤ 4096 runes |
| BypassedRules | `[]string` `JSON TEXT` | Break-glass only: `required_reviewers`, `wait_timer`, `external_gate` |
| Created | `created` | |

The unique index allows one decision per reviewer per deployment, so concurrent or batch submissions cannot count the same reviewer twice. A reviewer may not change their decision once it is recorded. The table is append-only: no feature path updates or deletes rows, apart from deletion together with the run (retention).

## action_deployment_gate (`ActionDeploymentGate`)

| Field | Type / XORM | Notes |
|-------|-------------|-------|
| ID | int64 pk | |
| DeploymentID | int64 `UNIQUE NOT NULL` | |
| TokenHash | VARCHAR(255) `UNIQUE NOT NULL` | PBKDF2 hash of the 32-byte decision token, as `ActionTask.TokenHash` |
| TokenSalt | VARCHAR(255) NOT NULL | |
| TokenLastEight | VARCHAR(8) `INDEX NOT NULL` | Narrows the lookup before hash comparison |
| Used | bool `NOT NULL DEFAULT FALSE` | Set by conditional update when a decision is accepted, or when the deployment leaves `waiting` |
| ExpiresUnix | timeutil.TimeStamp NOT NULL | = deployment `GateDeadline` |
| DeliveryStatus | int NOT NULL | 1 pending, 2 delivered (2xx), 3 failed |
| Attempts | int NOT NULL DEFAULT 0 | ≤ 5 |
| NextAttemptUnix | timeutil.TimeStamp `INDEX` | For the cron retry sweep |
| LastResponseCode | int | |

The plaintext token exists only in the outgoing request body.

## Changes to existing structures (not persisted)

- `modules/actions/jobparser.Job`: add `RawEnvironment yaml.Node \`yaml:"environment,omitempty"\``, include it in `Clone()`, and add `func (j *Job) EnvironmentName() (string, bool)` for the literal case. The stored `WorkflowPayload` now keeps the key.
- `modules/setting.Actions`: add `EnableEnvironments bool \`ini:"ENABLE_ENVIRONMENTS"\`` (default false).
- `models/audit/action.go`: new `actions:environment:*` actions (see [contracts/audit-events.md](contracts/audit-events.md)).
- `modules/structs`: new API types (see [contracts/api.md](contracts/api.md)).

## Cleanup hooks

| Trigger | Effect |
|---------|--------|
| Environment deleted | Waiting deployments → `rejected` (`environment_deleted`); reviewer, secret and variable rows deleted; deployments kept |
| Repository deleted | Its environments and their children, plus its deployments, decisions and gates, are deleted (add to the repository deletion bean list) |
| Organisation deleted | Its organisation environments and their children are deleted |
| User deleted / team deleted | Matching `action_environment_reviewer` rows deleted. Previously recorded decisions keep the user ID; history shows the ghost user |
| Run deleted (manual or retention) | Its deployments, decisions and gates are deleted together with the run |

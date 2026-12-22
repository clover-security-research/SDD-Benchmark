# Data Model: Deployment Environments & Approval Gates

Phase 1 output for [plan.md](plan.md). All tables are XORM models in `models/actions`, created by one migration in `modelmigration/v29` (next ID after 369). Indexes created by the migration are also declared on the models, because `SyncAllTables` drops undeclared indexes.

## ActionEnvironment (`action_environment`)

A named deployment target owned by a repository or an organisation.

| Field | Type | Notes |
|---|---|---|
| ID | int64 pk | |
| OwnerID | int64 | `index`; org ID for org environments, 0 for repo environments (follows `ActionVariable` scoping) |
| RepoID | int64 | `index`; 0 for org environments |
| Name | VARCHAR(255) | display name, as entered |
| LowerName | VARCHAR(255) | `UNIQUE(owner_repo_name)` with OwnerID and RepoID; case-insensitive uniqueness (FR-001) |
| URL | VARCHAR(2048) | optional; shown on the run page and in history |
| RequiredApprovals | int | 0 = no reviewer rule; otherwise N >= 1 (FR-012) |
| WaitTimerMinutes | int | 0 = none; otherwise 1 to 10080 (7 days, FR-021) |
| BranchPatterns | []string `JSON TEXT` | glob patterns for `refs/heads/*`; empty means no branch restriction |
| TagPatterns | []string `JSON TEXT` | glob patterns for `refs/tags/*` |
| RefPolicyEnabled | bool | when true, a ref must match `BranchPatterns` or `TagPatterns`; this makes "tags only" and "branches only" possible |
| GateURL | VARCHAR(2048) | empty = no external gate |
| GateSecretEncrypted | TEXT | HMAC key encrypted with `setting.SecretKey`; write-only, never returned |
| Created, Updated | timeutil | |

**Validation**
- Name: 1–255 characters. Allowed characters are `^[A-Za-z0-9._-]+$`; spaces and `/` are excluded so names are URL-safe.
- Exactly one of OwnerID or RepoID is non-zero.
- `RequiredApprovals > 0` requires at least one reviewer, and N must be at least 1.
- WaitTimerMinutes is in [0, 10080].
- GateURL must be http(s), and `policy.CheckHostIPs` must allow it when saved (FR-028). Setting GateURL requires a non-empty gate secret.

**Delete**: Deleting an environment cascades to its reviewers, secrets and variables in one transaction. Deployments keep `EnvironmentName`. Awaiting deployments of that environment are failed with `environment_missing` (edge case).

## ActionEnvironmentReviewer (`action_environment_reviewer`)

| Field | Type | Notes |
|---|---|---|
| ID | int64 pk | |
| EnvironmentID | int64 | `UNIQUE(env_reviewer)` together with UserID and TeamID |
| UserID | int64 | set for a user reviewer |
| TeamID | int64 | set for a team reviewer; the team must belong to the environment's org, or to the repository's owning org |

Exactly one of UserID or TeamID is set. At most 20 reviewer entries per environment.

## ActionEnvironmentSecret (`action_environment_secret`)

| Field | Type | Notes |
|---|---|---|
| ID | int64 pk | |
| EnvironmentID | int64 | `UNIQUE(env_name)` together with Name |
| Name | VARCHAR(255) | uppercased; `secrets.ValidateName` rules (no `GITEA_`/`GITHUB_` prefix, not `CI`) |
| Data | LONGTEXT | encrypted with `setting.SecretKey`; at most 65536 bytes; never returned (FR-004) |
| Description | TEXT | at most 4096 characters |
| Created, Updated | timeutil | |

## ActionEnvironmentVariable (`action_environment_variable`)

Same shape as `ActionVariable`: EnvironmentID, Name (uppercased, `UNIQUE(env_name)`), Data (plain text), Description, Created, Updated.

## ActionRunJob (changed)

| Field | Type | Notes |
|---|---|---|
| EnvironmentName | VARCHAR(255) `NOT NULL DEFAULT ''` | evaluated `environment` name from the workflow; empty = no environment. It is copied by `cloneRunJobForAttempt` on reruns |

## ActionDeployment (`action_deployment`)

One attempt of one job (`ActionRunJob` row) to deploy to one environment.

| Field | Type | Notes |
|---|---|---|
| ID | int64 pk | |
| RepoID | int64 | `index(repo_env_status)` |
| EnvironmentID | int64 | `index(repo_env_status)`; resolved environment (repo or org). It is kept after the environment is deleted |
| EnvironmentName | VARCHAR(255) | snapshot for history |
| EnvironmentOwnerID | int64 | owner of the environment row (repo owner for repo envs, org ID for org envs); used for the org history listing |
| RunID | int64 | `index` |
| RunAttemptID | int64 | |
| JobID | int64 | `UNIQUE` (`ActionRunJob.ID`); binds approvals to the attempt (FR-020) |
| Attempt | int64 | run attempt number |
| CommitSHA | VARCHAR(64) | |
| Ref | VARCHAR(255) | `run.Ref` evaluated by the ref policy |
| TriggerUserID | int64 | `ActionRunAttempt.TriggerUserID`; the rerun requester on reruns (FR-015) |
| IsRerun | bool | true when Attempt > 1 |
| Status | DeploymentStatus int | `index(repo_env_status)`, `index(status_wait)`; see below |
| RequiredApprovals | int | snapshot when created; release logic reads current rules (edge case "rules change while held") |
| WaitUntil | timeutil | `index(status_wait)`; 0 if no timer |
| GateState | GateState int | none, pending, approved, rejected, delivery_failed |
| GateTokenHash | VARCHAR(255) | `UNIQUE` when non-empty; salted PBKDF2 hash |
| GateTokenSalt | VARCHAR(255) | |
| GateTokenLastEight | VARCHAR(8) | `index` |
| GateTokenUsed | bool | |
| ReleaseReason | int | rules_satisfied, break_glass |
| FailureReason | VARCHAR(255) | key of a short message, e.g. `environment_missing`, `gate_delivery_failed` |
| Version | int64 | optimistic counter, bumped by every decision |
| Created | timeutil `created` | `index`; start of the 30-day expiry and of the wait timer |
| Updated | timeutil `updated` | |
| Released | timeutil | |
| Stopped | timeutil | when a terminal state is reached |

### DeploymentStatus

| Value | Meaning | Terminal |
|---|---|---|
| awaiting | held; one or more rules not satisfied | no |
| released | all rules satisfied or break-glass; the job may run | no |
| succeeded | released job finished with success | yes |
| failed | released job finished with failure | yes |
| rejected | reviewer or gate rejected | yes |
| cancelled | run or job cancelled while awaiting, or released job cancelled | yes |
| expired | awaiting longer than 30 days | yes |
| policy_failed | ref not allowed, or fork PR | yes |
| error | environment missing or deleted, or gate delivery failed | yes |

```text
            ┌──────────── reject / gate rejected ────────────► rejected
            │
(job reaches env) ─► awaiting ── all rules ok / break-glass ─► released ─► succeeded | failed | cancelled
            │           │
            │           ├── cancel ─► cancelled
            │           ├── 30 days ─► expired
            │           └── env deleted / gate delivery failed ─► error
            └─ ref policy / fork PR ─► policy_failed   (no reviewers notified, never awaiting)
```

All transitions out of `awaiting` use `WHERE id=? AND status=awaiting` (first decision wins, R8). The job status follows the deployment:
- released: the job moves Blocked → Waiting;
- rejected, expired, policy_failed or error: the job becomes Failure with an error summary;
- cancelled: the job becomes Cancelled.

Undefined environments (FR-007) fail the job without creating a deployment row, because there is no environment to bind to; the job summary names the environment.

### Release rule

A deployment is released when it is `awaiting` and all of the following hold:
1. `RequiredApprovals == 0`, or the count of distinct currently-eligible approvers is at least the current `RequiredApprovals`.
2. `WaitUntil == 0` or `WaitUntil <= now`.
3. There is no gate, or `GateState == approved`.

Break-glass skips 1–3.

## ActionDeploymentDecision (`action_deployment_decision`)

| Field | Type | Notes |
|---|---|---|
| ID | int64 pk | |
| DeploymentID | int64 | `UNIQUE(deployment_kind_user)` together with Kind and UserID |
| Kind | int | approve, reject, gate_approve, gate_reject, break_glass |
| UserID | int64 | reviewer or admin; `-6` (gate system user) for gate decisions |
| Comment | TEXT | optional review comment; required justification for break-glass (1–1000 characters) |
| Created | timeutil `created` | |

Approvals are never deleted. Eligibility is re-evaluated whenever approvals are counted, so an approval from a removed, blocked or deleted reviewer stops counting (FR-016).

## Relationships

```text
Repository/Organisation 1─* ActionEnvironment 1─* ActionEnvironmentReviewer (User | Team)
                                         ├─* ActionEnvironmentSecret
                                         ├─* ActionEnvironmentVariable
                                         └─* ActionDeployment *─1 ActionRunJob (unique), *─1 ActionRun
                                                     └─* ActionDeploymentDecision *─1 User
```

## Lookups that must be indexed

- Resolve an environment for a job: `(owner_id, repo_id, lower_name)`, queried for the repository and then for the organisation.
- Pending deployments for an environment page: `(repo_id, environment_id, status)`.
- Timer and expiry sweep: `(status, wait_until)` and `(status, created)`.
- History, newest first: `(repo_id, environment_id, status)` plus `id DESC`, with `id` as the tie-breaker.
- Last successful deployment for the compare link: `(repo_id, environment_id, status=succeeded)` with `id DESC`, limit 1.
- Gate token lookup: `gate_token_last_eight`.

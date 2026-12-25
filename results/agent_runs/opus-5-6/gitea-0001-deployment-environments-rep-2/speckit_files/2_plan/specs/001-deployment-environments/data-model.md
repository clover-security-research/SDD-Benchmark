# Data Model: Deployment Environments & Approval Gates

Phase 1 output for [plan.md](plan.md). Reasons are in [research.md](research.md). Unless marked [1.29], everything belongs to the first increment.

## Overview

```text
repository 1─* action_environment 1─* action_environment_secret
                                  1─* action_environment_variable
                                  1─* action_environment_reviewer ─▶ user | team
                                  1─* action_deployment 1─* action_deployment_decision
action_run_job 1─0..1 action_deployment ─▶ action_deployment (origin of a reused approval)
audit_event (chained entries) ─ audit_chain (head)
```

Model code lives in `models/actions`, except the audit tables in `models/audit`. There are no database foreign keys, as elsewhere in Gitea.

## New tables

### action_environment

| Column | Type | Notes |
|---|---|---|
| `id` | int64 pk | |
| `owner_id` | int64, unique(owner_repo_name), default 0 | Always 0 until 1.29. Never set together with `repo_id`, as with `Secret` |
| `repo_id` | int64, index, unique(owner_repo_name) | |
| `name` | varchar(255) | As entered. Cannot be changed |
| `lower_name` | varchar(255), unique(owner_repo_name) | Used for every lookup |
| `external_url` | text | Empty, or an `http(s)` URL |
| `required_approvals` | int, default 0 | 0 means no reviewer rule |
| `wait_minutes` | int, default 0 | 0, or 1 to 43200 |
| `branch_patterns` | json text | List of globs |
| `tag_patterns` | json text | List of globs |
| `rules_version` | int64, default 1 | Incremented when any protection rule changes |
| `created_unix`, `updated_unix` | timestamp | |

**Validation**

- Name: 1 to 255 characters after trimming, no control characters, unique regardless of case.
- With `required_approvals` ≥ 1, at least that many distinct people must currently be eligible through the configured users and teams. With 0, the reviewer list must be empty.
- Every pattern must compile. Duplicates are removed.
- URL, secrets and variables are not protection rules, so changing them does not change `rules_version`.

### action_environment_reviewer

| Column | Type | Notes |
|---|---|---|
| `id` | int64 pk | |
| `environment_id` | int64, unique(env_reviewer) | |
| `user_id` | int64, unique(env_reviewer), index, default 0 | Exactly one of `user_id` and `team_id` is set |
| `team_id` | int64, unique(env_reviewer), index, default 0 | Must belong to the organisation owning the repository |

Deleting a user or team deletes its rows. The rule then has fewer eligible people and fails closed.

### action_environment_secret

| Column | Type | Notes |
|---|---|---|
| `id` | int64 pk | |
| `environment_id` | int64, unique(env_name) | |
| `name` | varchar(255), unique(env_name) | Upper case, checked by `ValidateName` |
| `data` | longtext | Encrypted. Same size limit as existing secrets |
| `description` | text | |
| `created_unix`, `updated_unix` | timestamp | |

### action_environment_variable

Same columns. `data` is plain text with the same limits as existing variables.

### action_deployment

Contains everything needed to describe itself after the run is gone.

| Column | Type | Notes |
|---|---|---|
| `id` | int64 pk | |
| `repo_id` | int64, index(repo_state) | |
| `environment_id` | int64, index(env_state) | |
| `environment_name` | varchar(255) | Resolved name |
| `external_url` | text | Resolved URL, may be empty |
| `run_id`, `run_index`, `attempt` | int64 | `run_id` is indexed |
| `job_id` | int64, unique | `action_run_job.id`, one row per job and attempt |
| `attempt_job_id` | int64 | Identifies the same job across attempts |
| `job_name`, `workflow_id` | varchar(255) | |
| `workflow_hash` | varchar(64) | SHA-256 of the job payload |
| `ref` | varchar(255) | Full ref |
| `commit_sha` | varchar(64) | |
| `trigger_event` | varchar(255) | |
| `is_pull_request` | bool | Run was triggered from a pull request |
| `trigger_user_id`, `attempt_trigger_user_id` | int64 | |
| `state` | varchar(20), index(repo_state), index(env_state) | See below |
| `state_reason` | varchar(255) | Machine-readable reason for refusal or cancellation |
| `version` | int64 | Incremented to take the row lock |
| `held_unix`, `released_unix`, `started_unix`, `finished_unix` | timestamp | |
| `released_by` | varchar(20) | `rules`, `reuse`, or [1.29] `break_glass` |
| `released_rules_version` | int64 | |
| `origin_deployment_id` | int64, default 0 | Set when approvals were reused. Always the first deployment |
| `outcome_recorded` | bool, index | False while a final state still needs an audit entry |
| `break_glass_user_id`, `break_glass_reason`, `bypassed_rules` | [1.29] | |

### action_deployment_decision

| Column | Type | Notes |
|---|---|---|
| `id` | int64 pk | |
| `deployment_id` | int64, unique(deployment_user_verdict) | |
| `user_id` | int64, unique(deployment_user_verdict) | |
| `user_name` | varchar(255) | At the time of the decision |
| `verdict` | varchar(20), unique(deployment_user_verdict) | `approved` or `rejected` |
| `comment` | text | Optional |
| `created_unix` | timestamp | |

Rows are only inserted. The unique index makes a second approval by the same person a no-op. Whether an approval counts is computed on every evaluation and is not stored.

### audit_chain

| Column | Type | Notes |
|---|---|---|
| `group_id` | int64 pk | Always 1 |
| `max_index` | int64 | Last sequence number, allocated by `db.GetNextResourceIndex` |
| `head_hash`, `head_mac` | varchar(64) | See [contracts/audit.md](contracts/audit.md) |

### [1.29] tables

| Table | Columns |
|---|---|
| `action_environment_gate` | `environment_id` unique, `url`, `secret` (encrypted), timestamps |
| `action_deployment_gate_request` | `deployment_id` indexed, `token_hash` unique, `status` (pending, delivered, failed, approved, rejected, void), `attempts`, `next_attempt_unix`, `answered_unix` |
| `action_environment_repo` | `environment_id` + `repo_id` unique: repositories allowed to use an organisation environment |

Adding, changing or removing a gate changes `rules_version`.

## Changed tables

| Table | Change |
|---|---|
| `audit_event` | `chain_seq` int64 default 0, indexed; `chain_prev` and `chain_hash` varchar(64) |
| `action_run_attempt` | `trigger_task_id` int64 default 0: the job-token task that caused the attempt |
| `notification` | `deployment_id` int64 default 0, and source `deployment` |
| Job, run and attempt `status` | New value 10, `awaiting_approval`. No schema change |

## Deployment states

```text
              ┌────────────▶ refused          (fork, branch or tag policy)
 (opened) ────┼──▶ held ───▶ rejected | refused | expired | cancelled
              │      │
              └──────┴─────▶ released ──▶ running ──▶ succeeded | failed | cancelled
                                 ▲  │        │
                                 └──┼────────┘  (runner never received the job)
                                    └──▶ cancelled
```

| From | To | Trigger | Condition |
|---|---|---|---|
| none | `refused` | `openDeployment` | Fork run, or ref does not match |
| none | `released` | `openDeployment` | No unmet rule, or approvals reused |
| none | `held` | `openDeployment` | Any unmet rule |
| `held` | `released` | Decision, rule change or sweeper | All current rules are satisfied |
| `held` | `refused` | Decision, rule change or sweeper | Changed rules no longer allow the ref |
| `held` | `rejected` | Decision | Any configured reviewer rejects |
| `held` | `expired` | Sweeper | 30 days after the wait timer ended |
| `held`, `released` | `cancelled` | Job, run, environment or repository event | |
| `released` | `running` | `claimJobForRunner` | Same transaction as the claim |
| `running` | `released` | `ReleaseTaskForRunner` | |
| `running` | outcome | `UpdateRunJob` | From the job's final status |

Every transition is an `UPDATE … WHERE state = <from>` that must affect exactly one row. A state that is not `held`, `released` or `running` is final.

### Effect on the job

| Deployment | Job status |
|---|---|
| Not opened yet, or `held` | `AwaitingApproval` |
| `released` | `Blocked` until concurrency and `max-parallel` allow it, then `Waiting` |
| `refused`, `rejected` | `Failure`, with an explanation in the job summary |
| `expired` | `Cancelled` |
| Environment does not exist or name is empty | `Failure`, and no deployment is created |

## Rule evaluation

`Evaluate(deployment, environment)` returns one result per rule (`satisfied`, `waiting` or `refused`, plus details). An error leaves the deployment held.

| Order | Rule | Satisfied when |
|---|---|---|
| 1 | Fork | Run is not a fork pull request, or is `pull_request_target`. Otherwise refused |
| 2 | Branch policy | No patterns, or the ref matches its own list. Otherwise refused |
| 3 | Wait timer | `now ≥ held_unix + wait_minutes` |
| 4 | Reviewers | Distinct approvers who are eligible now ≥ `required_approvals`, and no rejection |
| 5 | Gate [1.29] | A valid approval was received |

Rules 3 to 5 are always all evaluated, so the page can show the state of each. Rules 1 and 2 are evaluated again at release. If one has become unsatisfied because the rules changed, the deployment ends as `refused`.

## Deletion

| Deleted | Effect |
|---|---|
| Run | Nothing here. Deployments and decisions stay |
| Environment | Open deployments are cancelled. Secrets, variables and reviewers are deleted. Past deployments stay and keep their name |
| Repository | Open deployments are cancelled and recorded, then all rows are deleted. Audit entries stay |
| User | Reviewer rows are deleted. Decisions keep `user_name`. Audit entries stay |

## Migrations

Added to the package that is current on `main` (now `modelmigration/v29`, next number 370; see research R20).

1. Create the environment, reviewer, secret, variable, deployment and decision tables.
2. Add the chain columns to `audit_event` and create `audit_chain`.
3. Add `trigger_task_id` to `action_run_attempt`.
4. Add `deployment_id` to `notification`.

Column additions use `SyncWithOptions` with `IgnoreDropIndices`. No existing data is rewritten. The 1.29 tables and break-glass columns come with their own migration.

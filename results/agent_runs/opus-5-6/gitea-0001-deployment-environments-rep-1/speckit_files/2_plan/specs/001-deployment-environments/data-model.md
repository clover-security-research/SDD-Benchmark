# Data Model: Deployment Environments & Approval Gates

All timestamps are `timeutil.TimeStamp`. Names and IDs of users are both stored where a record must outlive the account.

## New tables

### `action_environment`

| Field | Type | Notes |
|---|---|---|
| `id` | int64 pk | never reused; history refers to it after deletion |
| `owner_id`, `repo_id` | int64 | exactly one is non-zero; `owner_id` is used from [1.29] |
| `name` | varchar(255) | as entered, cannot change |
| `lower_name` | varchar(255) | unique with `owner_id`, `repo_id` |
| `url` | text | empty, `http` or `https` |
| `reviewer_user_ids`, `reviewer_team_ids` | JSON text | |
| `required_approvals` | int | 0 when there are no reviewers, otherwise at least 1 |
| `wait_timer_minutes` | int | 0 to 43,200 |
| `branch_policy` | varchar | `none`, `protected`, `custom` |
| `branch_patterns`, `tag_patterns` | JSON text | globs, `/` is a separator |
| `rules_version` | int64 | raised by every rule change |
| `created_unix`, `updated_unix` | | |

Validation:

- Name: 1 to 255 characters after trimming, no control characters. `/` is allowed and must be URL-encoded in API paths.
- Reviewers must be eligible when saved, except the self-approval rule. `required_approvals` cannot exceed the number of distinct eligible people.
- Teams must belong to the owning organisation.
- `custom` needs at least one pattern, and each pattern must compile.
- Saving with secrets but no rules is allowed and shows a warning. "No rules" means no reviewers, no timer, no branch policy and no gate.

[1.29] The external gate adds `gate_url` and `gate_secret` (encrypted) in a later migration.

### `action_environment_secret`

`id`, `environment_id`, `name` (upper case, unique with `environment_id`), `data` (encrypted), `description`, `created_unix`.

### `action_environment_variable`

`id`, `environment_id`, `name` (upper case, unique with `environment_id`), `data`, `description`, `created_unix`, `updated_unix`.

Names and sizes follow the existing rules for Actions secrets and variables.

### `action_deployment`

One attempt of one job against one environment at one commit. It is kept when the run is deleted.

| Field | Type | Notes |
|---|---|---|
| `id` | int64 pk | |
| `repo_id` | int64 | indexed with `state` |
| `environment_id`, `environment_name` | | name kept for deleted environments |
| `run_id`, `run_index`, `run_attempt_id`, `attempt` | int64 | |
| `job_id` | int64 unique | job row |
| `job_name`, `run_title` | varchar(255) | |
| `ref`, `commit_sha` | | effective `github.ref` and `github.sha` from `runRefs` |
| `trigger_event` | | |
| `pull_request_index` | int64 | set for runs caused by a pull request |
| `is_fork_pull_request` | bool | true means no credentials are ever delivered |
| `workflow_id`, `workflow_repo_id`, `workflow_repo_name`, `workflow_commit_sha` | | source of the job's own workflow file, including reusable ones |
| `url` | text | shown after release |
| `initiators` | JSON | list of `{id, name}`, fixed when created |
| `state` | varchar(20) | see below |
| `state_reason` | varchar(50) | `environment_not_found`, `feature_disabled`, `branch_policy`, `environment_deleted`, and so on |
| `audited_state` | varchar(20) | last state written to the audit log |
| `version` | int64 | lock counter |
| `held_unix`, `released_unix`, `started_unix`, `ended_unix` | | support SC-010 |
| `last_approval_unix` | | basis for the 24-hour window |
| `next_check_unix` | | indexed, 0 when there is nothing to check |
| `release_kind` | varchar(20) | `no_rules`, `rules`, `reused`; [1.29] `break_glass` |
| `release_rules_version` | int64 | |
| `rules_snapshot` | JSON | rules at release and how each was satisfied |
| `approval_source_id` | int64 | originally approved deployment when approval was reused |
| `created_unix`, `updated_unix` | | |

Initiators can be fixed at creation, because a run can only be re-run once it is done.

For an unknown environment, `environment_id` is 0 and the row is created in a failed state.

### `action_deployment_decision`

| Field | Notes |
|---|---|
| `id`, `deployment_id` | |
| `user_id`, `user_name` | |
| `decision` | `approved` or `rejected`; unique with `deployment_id`, `user_id` |
| `comment` | text, up to 1,024 characters |
| `created_unix` | |

Approving twice changes nothing. A reviewer who approved may still reject while the deployment is held.

### `audit_chain`

One row, `name = 'actions:environment'`.

| Field | Notes |
|---|---|
| `last_seq`, `last_mac` | newest entry |
| `pruned_seq`, `pruned_mac` | newest entry removed by retention |
| `state_mac` | HMAC over the fields above |

### `action_deployment_gate_request` [1.29]

`id`, `deployment_id` (unique), `token_hash` (indexed), `token_encrypted`, `status` (`pending`, `delivered`, `delivery_failed`, `approved`, `rejected`, `cancelled`), `delivery_count`, `next_delivery_unix`, `last_error` (never response content), `comment`, `decided_unix`.

### Break-glass [1.29]

Extra columns on `action_deployment`: `bypass_user_id`, `bypass_user_name`, `bypass_reason`, `bypass_was_initiator`. Skipped rules are in `rules_snapshot`.

## Changed tables

| Table | Column | Purpose |
|---|---|---|
| `action_run_job` | `raw_environment` text | empty if none, or if it does not apply |
| | `deployment_id` int64 default 0 | set by the gate |
| | `previous_deployment_id` int64 default 0 | set by a re-run that repeats no dependency |
| `action_run` | `inherited_initiator_ids` JSON text | from a dispatching or source run |
| `audit_event` | `chain_seq` int64 default 0, plain index | 0 outside the family |
| | `chain_mac` varchar(64) | |
| `notification` | `deployment_id` int64 default 0, indexed | |

New status value: `StatusAwaitingApproval = 10`, name `awaiting_approval`.

`chain_seq` has no unique index, because most rows share the value 0. The locked head row keeps it unique, and verification reports duplicates.

## Relationships

```text
repository (or owner [1.29]) 1──n environment 1──n environment secret / variable
environment 1──n deployment 1──n decision
run ──n attempt ──n job 1──0..1 deployment
deployment n──0..1 deployment (approval_source_id)
```

Only database IDs link history to runs and environments. There are no cascading deletes.

## Deployment states

| State | Job status | Final |
|---|---|---|
| `held` | `AwaitingApproval` | no |
| `released` | `Blocked` or `Waiting` | no |
| `running` | `Running` or `Cancelling` | no |
| `succeeded` | `Success` | yes |
| `failed` | `Failure` | yes |
| `rejected` | `Failure` | yes |
| `cancelled` | `Cancelled` | yes |
| `expired` | `Failure` | yes |

```text
             ┌─────────────► failed     (unknown environment, policy, feature off)
 (created) ──┼─► held ─────► released ─► running ─► succeeded | failed | cancelled
             │     │            │  ▲         │
             │     │            │  └─────────┘ (task returned undelivered)
             │     │            └─► failed | cancelled
             │     └─► rejected | expired | cancelled | failed
             └─► released       (no rules, or approval reused)
```

| Transition | Guard | Audit |
|---|---|---|
| create → held / released / failed | unique `job_id` | strict |
| held → released | all rules satisfied at that moment; job still `AwaitingApproval` | strict |
| held → rejected | eligible reviewer | strict |
| held → expired | 30 days after the timer | strict |
| held or released → failed | environment deleted, feature switched off, or policy no longer met at release | strict; when audit is off, written later |
| any open state → cancelled | job cancelled | after commit, with retry |
| released ⇄ running, running → final | follows the job status | final states only, after commit, with retry |

Once a state is final, no transition matches, so late approvals and gate answers have no effect.

## Rule evaluation

Input: deployment, current environment, decisions, current time. Any error leaves the deployment held.

1. The feature is on and the environment with this ID exists.
2. **Branch policy** (failure ends the deployment):
   - `protected`: the ref is a branch and has a protection rule.
   - `custom`: a branch matches `branch_patterns`, or a tag matches `tag_patterns`.
   - Refs of pull requests never match. A `pull_request_target` run counts as its base branch.
3. **Reviewers**: the number of distinct users who approved, are eligible now and are not initiators is at least `required_approvals`.
4. **Timer**: `held_unix + wait_timer_minutes` has passed.
5. **External gate** [1.29]: the request was approved.

## Deletion

| Deleted | Effect |
|---|---|
| Environment | secrets and variables deleted; held and released-but-not-started deployments fail; history stays |
| Run | requires a finished run; any deployment still open is cancelled first; history stays |
| Repository | open deployments are cancelled and recorded; then environments, secrets, variables, deployments and decisions are deleted; audit entries stay |
| User | approvals stop counting; names in history and audit stay |
| Team | its members stop being eligible through it |
| Organisation [1.29] | as for repository, for its own environments |

When a repository is transferred, reviewer teams of the old owner stop counting. The settings page shows that the required count cannot be reached.

## Migrations

All in `modelmigration/v29`, starting at ID 370. Renumber on conflict.

1. `audit_chain` and the `audit_event` columns
2. Environment tables, `action_deployment`, `action_deployment_decision`, and the `action_run_job` and `action_run` columns
3. `notification.deployment_id`
4. [1.29] gate request table, gate columns and break-glass columns

Existing tables use `SyncWithOptions` with `IgnoreDropIndices` and `IgnoreConstrains`. Nothing is backfilled.

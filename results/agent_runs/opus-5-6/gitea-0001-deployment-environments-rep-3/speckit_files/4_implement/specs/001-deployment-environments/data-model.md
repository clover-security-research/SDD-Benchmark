# Data Model: Deployment Environments & Approval Gates

Go models live in `models/actions`, and the audit chain in `models/audit`. All timestamps are `timeutil.TimeStamp`. Reasons for the main choices are in [research.md](research.md).

## Phase A: new tables

### `action_environment`

| Field | Type | Rules |
|---|---|---|
| `id` | bigint, primary key | |
| `owner_id` | bigint | 0 for repository environments. Set only in phase B |
| `repo_id` | bigint, indexed | 0 for organisation environments |
| `name` | varchar(255) | Trimmed, 1 to 255 characters, no control characters. Cannot be changed |
| `lower_name` | varchar(255) | Unique with `owner_id` and `repo_id` |
| `url` | text | Empty, or `http`/`https` without credentials |
| `required_approvals` | int | 0 means no reviewer rule |
| `wait_minutes` | int | 0 means no timer, otherwise 1 to 43200 |
| `branch_patterns`, `tag_patterns` | JSON text | Each must compile. Both empty means any ref |
| `created_unix`, `updated_unix` | timestamp | |

Exactly one of `owner_id` and `repo_id` is non-zero.

The reviewer rule exists when `required_approvals` is above 0, not when reviewers exist. If every reviewer is later deleted, deployments stay held.

### `action_environment_reviewer`

`id`, `environment_id`, `reviewer_type` (`user` or `team`), `reviewer_id`. Unique on the last three.

- Reviewers without `required_approvals` default to 1. `required_approvals` without reviewers is refused.
- On save, `required_approvals` must not exceed the number of distinct eligible people.
- A team must belong to the repository's owner and have access to the repository.
- Deleting a user or team deletes its rows. `required_approvals` does not change.

### `action_environment_secret` and `action_environment_variable`

`id`, `environment_id`, `name` (upper case, unique per environment), `data`, `description`, `created_unix`; variables also have `updated_unix`.

Secret `data` is encrypted. No function returns it except the one building a runner task.

### `action_deployment`

One row per job attempt that reached an environment. Rows are kept when the run is deleted, and removed with the repository.

| Field | Notes |
|---|---|
| `id`, `version` | `version` increments on each state change |
| `repo_id`, `environment_id`, `environment_name`, `environment_owner_id` | Name and level kept for display after deletion |
| `run_id`, `run_index`, `run_attempt_id`, `attempt`, `job_id`, `attempt_job_id`, `job_name` | `job_id` is unique |
| `workflow_id`, `workflow_repo_id`, `workflow_commit_sha`, `content_hash` | See research R11 |
| `commit_sha`, `ref`, `trigger_event`, `url` | `ref` as given by `runRefs` |
| `requester_ids`, `requester_names` | JSON. Empty means no human requester was found |
| `state`, `state_reason` | See below |
| `held_unix`, `released_unix`, `started_unix`, `stopped_unix` | |
| `release_type` | `no_rules`, `rules`, `reused`, `break_glass` (phase B) |
| `release_details` | JSON: approvals relied on, timer, bypassed rules |
| `reused_from_id` | The original approved deployment, never an intermediate one |
| `notify_pending`, `completion_recorded` | Work left for the cron task |

Indexes: `(repo_id, environment_id, state)`, `(run_id, attempt_job_id)`, `(state)`, `(completion_recorded)`.

A job naming an environment that does not exist fails without a deployment row, because there is no environment to attach it to. Its audit entry is still written.

### `action_deployment_approval`

`id`, `deployment_id`, `reviewer_id` (unique together), `reviewer_name`, `impersonator_id`, `decision` (`approved` or `rejected`), `comment` (at most 4096 characters), `created_unix`.

A reviewer who approved can still reject while the deployment is held; the row is updated and both events stay in the audit log.

### `audit_chain_entry` and `audit_chain_state`

- Entry: `seq` (primary key, not auto-increment), `event_id` (unique), `prev_mac`, `mac`.
- State: `id` (always 1), `seq`, `head_mac`, `pruned_seq`, `pruned_mac`, `state_mac`.

To append, update the state row first. That takes the row lock on every supported database and serialises writers until commit.

## Phase A: changed tables

| Table | Column | Purpose |
|---|---|---|
| `action_run_job` | `raw_environment` text | Marks a job that must pass the gate |
| `action_run` | `requester_ids` JSON text | Requesters fixed at creation |
| `action_schedule` | `commit_pusher_id` bigint, default 0 | Requester for scheduled runs |
| `notification` | `run_id` bigint, indexed, default 0 | Links to the run |

The migrations take the next free numbers (370 onwards at the time of writing) and add tables and columns only. Existing rows need no conversion.

## Phase B: additions

- `action_environment`: `gate_url`, `gate_secret` (encrypted), `all_repos` (default true, organisation environments only).
- `action_environment_repo`: `environment_id`, `repo_id`, unique together. Used when `all_repos` is false.
- `action_deployment_gate`: `deployment_id` (unique), `url`, `credential_hash` (unique), `credential` (encrypted), `delivery_state` (`pending`, `delivered`, `failed`), `attempts`, `next_attempt_unix`, `last_error` (category or status code only), `decision`, `decided_unix`.

## Deployment states

```text
(job reaches the gate)
   ├─ fork run, or ref not allowed ───────────────► refused
   ├─ no unsatisfied rules ───────────────────────► released
   └─ otherwise ──► awaiting_approval
                       ├─ all rules satisfied ────► released
                       ├─ rejected ───────────────► rejected
                       ├─ policy no longer allows ► refused
                       ├─ held too long ──────────► expired
                       ├─ environment gone ───────► failed
                       └─ run cancelled ──────────► cancelled
released ──► running ──► succeeded | failed | cancelled
   ├─ runner never received it: running ──► released
   └─ environment gone or feature off ──► failed;  cancelled or skipped ──► cancelled
```

`refused`, `rejected`, `expired`, `failed`, `cancelled` and `succeeded` are final.

| Deployment | Job status |
|---|---|
| `awaiting_approval` | `awaiting_approval` |
| `released` | `blocked`, then `waiting` once slots and concurrency allow |
| `running` | `running` or `cancelling` |
| `refused`, `rejected`, `expired`, `failed` | `failure` |
| `succeeded`, `cancelled` | `success`, `cancelled` (or `skipped`) |

The job's error summary explains every refusal, rejection, expiry and failure before start.

## Evaluation order

`evaluateDeployment` runs in one transaction, holding the deployment row:

1. The feature is on, otherwise leave it held.
2. The environment name still resolves to the same ID, otherwise fail.
3. The run is not from a fork, otherwise refuse.
4. The branch policy matches, otherwise refuse.
5. The hold has not expired: 30 days after the later of `held_unix` and the timer's end.
6. The reviewer rule: distinct approvals from people who are eligible now.
7. The wait timer: `held_unix` plus the current `wait_minutes`. Counts as satisfied for a reused approval.
8. The external gate (phase B).

Release needs 6 to 8 satisfied. An error at any step rolls back and leaves the deployment held.

**Eligible** means: named directly or through a team that still has access to the repository; an active, individual user allowed to sign in; write access to the Actions unit; and not a requester. For a reused approval, only the original requesters are excluded.

## Audit events

All use scope `repository` (`organization` for changes to organisation environments).

| Action | When |
|---|---|
| `actions:environment:create`, `:update`, `:delete` | Definition. `update` carries old and new values, including rules and reviewers |
| `actions:environment:secret:add`, `:update`, `:remove` | Name only |
| `actions:environment:variable:add`, `:update`, `:remove` | Name only |
| `actions:environment:deployment:request`, `:hold`, `:refuse` | At the gate. `refuse` includes an unknown environment |
| `actions:environment:deployment:approve`, `:reject` | Decision, with comment |
| `actions:environment:deployment:release` | Every approval or bypass relied on |
| `actions:environment:deployment:expire`, `:cancel`, `:complete` | End of a deployment. `complete` carries the result |
| `actions:environment:gate:request`, `:decide` | Phase B |
| `actions:environment:breakglass` | Phase B. Administrator, reason, bypassed rules |

Deployment entries carry: deployment ID, environment name and ID, repository, commit, ref, workflow, run ID and number, job, attempt, and requester IDs and names. An empty requester list is recorded as `"requester": "unknown"`.

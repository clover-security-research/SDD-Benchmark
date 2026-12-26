# Data Model: Deployment Environments & Approval Gates

**Date**: 2026-12-25 | **Plan**: [plan.md](plan.md) | **Research**: [research.md](research.md)

All tables are new except the two changed ones at the end. Timestamps are Unix seconds (`timeutil.TimeStamp`). Ownership follows the existing secrets convention: a repository row has `repo_id` set and `owner_id` 0; an organisation row has `owner_id` set and `repo_id` 0.

## Environment — `action_environment`

| Field | Type | Notes |
|-------|------|-------|
| `id` | int64 PK | |
| `owner_id` | int64, indexed | Organisation ID for organisation environments, else 0 |
| `repo_id` | int64, indexed | Repository ID for repository environments, else 0 |
| `name` | varchar(255) | As entered |
| `lower_name` | varchar(255) | Unique with (`owner_id`, `repo_id`) |
| `url` | text | Optional, `http`/`https` only |
| `required_approvals` | int | 0 = no reviewer rule; otherwise ≥ 1 |
| `wait_timer_minutes` | int | 0 = no timer; maximum 43200 |
| `has_ref_policy` | bool | When true, only refs matching a pattern may deploy |
| `gate_url` | text | Empty = no external gate |
| `gate_signing_secret` | text | Encrypted; never returned |
| `gate_timeout_minutes` | int | 0 = the holding period |
| `gate_last_delivery_ok` | bool, nullable | Only delivery outcome shown to configurers |
| `rules_version` | int64 | Incremented on every protection-rule change |
| `created_unix`, `updated_unix` | timestamp | |

Validation:

- Name non-empty, no `/` or control characters, unique per owner without regard to case, immutable after creation.
- `required_approvals` must not exceed the number of distinct eligible reviewers (named users plus members of named teams, with write access to the repository; for organisation environments, distinct named users plus team members).
- `gate_url` must pass the instance's webhook outbound policy.
- "Has protection rules" means any of: `required_approvals > 0`, `wait_timer_minutes > 0`, `has_ref_policy`, `gate_url != ""`.

Deleting an environment deletes its reviewers, ref patterns, secrets and variables, fails its held deployments, and keeps its deployments, reviews, gate requests and audit entries.

## Environment reviewer — `action_environment_reviewer`

| Field | Type | Notes |
|-------|------|-------|
| `id` | int64 PK | |
| `environment_id` | int64 | Unique with (`reviewer_type`, `reviewer_id`) |
| `reviewer_type` | int | User or team |
| `reviewer_id` | int64 | User ID or team ID |

Teams must belong to the organisation that owns the repository or the environment.

## Environment ref pattern — `action_environment_ref_pattern`

| Field | Type | Notes |
|-------|------|-------|
| `id` | int64 PK | |
| `environment_id` | int64, indexed | |
| `kind` | int | Branch or tag |
| `pattern` | varchar(255) | Exact name or glob, branch-protection syntax |

## Environment secret — `action_environment_secret`

| Field | Type | Notes |
|-------|------|-------|
| `id` | int64 PK | |
| `environment_id` | int64 | Unique with `name` |
| `name` | varchar | Upper-cased, same naming rules as existing secrets |
| `data` | longtext | Encrypted with the instance secret key |
| `description` | text | |
| `created_unix`, `updated_unix` | timestamp | `updated_unix` is the "last changed" time shown |

The value is never selected for display or API output.

## Environment variable — `action_environment_variable`

| Field | Type | Notes |
|-------|------|-------|
| `id` | int64 PK | |
| `environment_id` | int64 | Unique with `name` |
| `name` | varchar | Upper-cased, same naming rules as existing variables |
| `data` | longtext | Plain text |
| `description` | text | |
| `created_unix`, `updated_unix` | timestamp | |

## Deployment — `action_deployment`

One job's targeting of one environment for one commit within one attempt of one run.

| Field | Type | Notes |
|-------|------|-------|
| `id` | int64 PK | |
| `repo_id` | int64, indexed | Repository of the run |
| `environment_id` | int64, indexed with `state` | Resolved environment; kept after the environment is deleted |
| `environment_name` | varchar(255) | Copied, so history survives deletion |
| `is_inherited` | bool | Environment belonged to the organisation |
| `run_id` | int64, indexed | |
| `run_attempt_id` | int64 | |
| `job_id` | int64, unique | `action_run_job.id` |
| `attempt_job_id` | int64 | Stable across attempts; used for approval reuse |
| `commit_sha` | varchar(64) | |
| `ref` | varchar | |
| `workflow_id` | varchar | Workflow file name |
| `trigger_user_id` | int64 | Trigger user of the attempt |
| `run_trigger_user_id` | int64 | Trigger user of the run |
| `state` | int, indexed | See states below |
| `release_kind` | int | None, no rules, rules satisfied, approval reused, break-glass |
| `rules_version` | int64 | Environment `rules_version` at release |
| `reused_from_id` | int64 | Deployment holding the original approvals; 0 otherwise |
| `timer_elapsed_audited` | bool | Ensures one "timer elapsed" audit entry |
| `break_glass_user_id` | int64 | |
| `break_glass_reason` | text | |
| `break_glass_bypassed` | JSON text | Names of the rules that were pending |
| `failure_reason` | varchar | Short machine-readable reason for failed, rejected, expired |
| `held_unix` | timestamp | When it started waiting; 0 if never held |
| `released_unix` | timestamp | |
| `finished_unix` | timestamp | |
| `created_unix`, `updated_unix` | timestamp | |

### States

```text
                      ┌──────────────► failed      (branch policy refused, environment deleted,
                      │                              environment no longer available, gate timed out)
                      ├──────────────► rejected    (reviewer or external gate rejected)
                      ├──────────────► expired     (holding period passed)
(created) ─► awaiting_approval ──────► cancelled   (run or job cancelled or superseded)
    │                 │
    │                 ▼
    └──────────► proceeding ─────────► succeeded | failed | cancelled   (from the job's result)
```

- A deployment is created as `proceeding` when the environment has no rules or an approval is reused, as `failed` when the branch policy refuses it, otherwise as `awaiting_approval`.
- Every transition out of `awaiting_approval` is a conditional update on the current state, so the first valid outcome wins and later ones are refused.
- Environment secrets and variables are released only in state `proceeding`.
- `awaiting_approval → proceeding` requires, evaluated together in one transaction against the environment as it is at that moment: the environment still exists and is still available to the repository; the branch policy is satisfied; `held_unix + wait_timer` has passed; approvals from `required_approvals` distinct currently eligible reviewers exist; the gate request, if a gate is configured, is `approved`. Break-glass skips all but the first.

An undefined environment name produces no deployment: the job fails with an error naming the environment.

## Review decision — `action_deployment_review`

| Field | Type | Notes |
|-------|------|-------|
| `id` | int64 PK | |
| `deployment_id` | int64 | Unique with `reviewer_id` |
| `reviewer_id` | int64 | |
| `decision` | int | Approved or rejected |
| `commit_sha` | varchar(64) | |
| `comment` | text | |
| `created_unix` | timestamp | |

A reviewer has at most one decision per deployment. A rejection moves the deployment to `rejected`. An approval is counted at release only if the reviewer is still eligible.

Eligibility (checked when deciding and again when releasing): named reviewer or member of a named team of the deployment's environment; write access to the repository's Actions unit; not `trigger_user_id` or `run_trigger_user_id`; an ordinary user account acting as themselves.

## Gate request — `action_deployment_gate_request`

| Field | Type | Notes |
|-------|------|-------|
| `id` | int64 PK | Also the delivery ID |
| `deployment_id` | int64, unique | |
| `token_hash` | varchar(64) | SHA-256 of the single-use credential |
| `delivery_status` | int | Pending, delivered, failed |
| `delivery_attempts` | int | |
| `next_attempt_unix` | timestamp, indexed | For retry |
| `decision` | int | None, approved, rejected |
| `decided_unix` | timestamp | Non-zero once the credential is used |
| `expires_unix` | timestamp | End of the gate's waiting period |
| `created_unix` | timestamp | |

The credential is accepted only while `decision` is none, `expires_unix` is in the future and the deployment is `awaiting_approval`.

## Changed existing tables

- `action_run_job`: new column `raw_environment` (text, default empty) holding the job's unevaluated `environment` value. Copied to the new job row on re-run.
- `audit_event`: no schema change. New actions are listed in [contracts/audit-events.md](contracts/audit-events.md).

## Relationships

```text
Repository / Organisation 1 ── * Environment 1 ── * Reviewer
                                             1 ── * Ref pattern
                                             1 ── * Secret
                                             1 ── * Variable
Run 1 ── * Attempt 1 ── * Job 1 ── 0..1 Deployment * ── 1 Environment
Deployment 1 ── * Review decision
Deployment 1 ── 0..1 Gate request
Deployment 0..1 ── * Deployment (reused_from_id)
```

## Lifecycle of related data

- Repository deleted: all of its environments, their children, its deployments, reviews and gate requests are deleted.
- Organisation deleted: its environments and their children are deleted.
- Run deleted (manually or by run retention): its deployments, reviews and gate requests are kept as history; they no longer link to a run.
- Feature switched off: nothing is deleted; no deployment is created or released and no environment value is delivered.

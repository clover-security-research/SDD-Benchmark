# Data Model: Deployment Environments & Approval Gates

**Feature**: [spec.md](spec.md) | **Research**: [research.md](research.md)

Table names follow the `action_` prefix used by existing Actions tables. Columns marked
**1.29** are created in the 1.28 migration but only read and written by 1.29 code, so the
schema does not change again.

## Existing tables changed

### `action_secret` (models/secret)
- Add `environment_id` `BIGINT NOT NULL DEFAULT 0`. `0` means repository or owner scope.
- Name uniqueness is per (`owner_id`, `repo_id`, `environment_id`, `name`).
- Values stay encrypted with `setting.SecretKey`, as today.

### `action_variable` (models/actions/variable.go)
- Add `environment_id` `BIGINT NOT NULL DEFAULT 0`, with the same uniqueness rule.

## New tables

### `action_environment`
| Field | Type | Notes |
| --- | --- | --- |
| `id` | bigint PK | |
| `repo_id` | bigint, unique with `name` | Owner of the environment. 1.29 adds `owner_id` for shared environments. |
| `owner_id` | bigint | Set now to the repository owner; used by 1.29 shared environments. |
| `name` | varchar | Unique per repository (FR-002). Case-sensitive, matching workflow `environment:` values. |
| `url` | varchar, optional | Display only. |
| `required_approvals` | int, default 1 | N in FR-009. Must be ≤ eligible reviewers (FR-010). |
| `wait_timer_minutes` | int, default 0 | 0 to 43200 (30 days) (FR-019). |
| `branch_policy` | text | JSON list of exact names or globs. Empty allows all (FR-020). |
| `gate_url` | varchar, nullable | **1.29** External gate URL (FR-027). |
| `gate_credential` | text, nullable | **1.29** Encrypted gate credential (D13). Never returned. |
| `created_unix`, `updated_unix` | timestamps | |

Indexes: unique (`repo_id`, `name`).

### `action_environment_reviewer`
| Field | Type | Notes |
| --- | --- | --- |
| `id` | bigint PK | |
| `environment_id` | bigint, indexed | |
| `user_id` | bigint, nullable | Set when a named user is a reviewer. |
| `team_id` | bigint, nullable | Set when a team is a reviewer. Members count only with write access (FR-012). |

Constraint: exactly one of `user_id` and `team_id` is set. Unique (`environment_id`, `user_id`)
and (`environment_id`, `team_id`) where set.

### `action_deployment`
One row per job that targets an environment, per run. It outlives re-run attempts.

| Field | Type | Notes |
| --- | --- | --- |
| `id` | bigint PK | |
| `repo_id` | bigint, indexed | |
| `run_id` | bigint, indexed | |
| `job_id` | bigint, indexed | `ActionRunJob.ID` of the job in the first attempt. |
| `environment_id` | bigint, indexed | |
| `commit_sha` | varchar(64) | Bound at run creation; a new push does not change it (spec edge case). |
| `trigger_user_id` | bigint | Used for FR-013. |
| `status` | int | `awaiting_approval`, `rejected`, `cancelled`, `running`, `succeeded`, `failed`, plus a `released` state. Mapped in code; stored as int. |
| `wait_until_unix` | bigint | Timer deadline set when the deployment enters `awaiting_approval` (D9). |
| `released_unix` | bigint | When the job was released to run. |
| `finished_unix` | bigint | When the job reached a final result. |
| `gate_status` | int | **1.29** Gate request state: none, requested, passed, failed. |
| `break_glass_by` | bigint | **1.29** Instance admin who forced release; `0` if none. |
| `break_glass_reason` | text | **1.29** Required non-empty when set. |
| `created_unix`, `updated_unix` | timestamps | |

Indexes: (`repo_id`, `environment_id`, `status`) for the environment page; (`run_id`) for run
view; (`environment_id`, `commit_sha`, `status`) for re-run lookup (D8).

### `action_deployment_approval`
| Field | Type | Notes |
| --- | --- | --- |
| `id` | bigint PK | |
| `deployment_id` | bigint, indexed | |
| `reviewer_id` | bigint | User who approved or rejected. |
| `decision` | int | `approved` or `rejected`. |
| `commit_sha` | varchar(64) | Copied from the deployment. |
| `revoked` | bool, default false | Set when the reviewer loses eligibility (FR-036). |
| `created_unix` | timestamp | |

Indexes: unique (`deployment_id`, `reviewer_id`) so a reviewer counts once (FR-014). A
duplicate approve returns the existing row.

### `action_gate_result` **(1.29)**
| Field | Type | Notes |
| --- | --- | --- |
| `id` | bigint PK | |
| `deployment_id` | bigint, indexed | |
| `outcome` | int | `approved`, `rejected`, `request_failed`. |
| `detail` | text | Non-secret error text for request failures. |
| `created_unix` | timestamp | |

### `action_break_glass` **(1.29)**
Break-glass is recorded on `action_deployment` (see above) and in the audit log. No separate
table is needed unless a list view is required; the plan does not add one.

## Relationships

- `action_environment` 1 — N `action_environment_reviewer`
- `action_environment` 1 — N `action_deployment`
- `action_deployment` 1 — N `action_deployment_approval`
- `action_deployment` N — 1 `ActionRun`, via `run_id`
- `action_environment` 1 — N `action_secret` and `action_variable` (via `environment_id`)

## Validation rules

- `name`: non-empty, unique per repository (FR-002), no leading or trailing whitespace.
- `required_approvals` ≥ 1 and ≤ count of distinct eligible reviewers at save time (FR-010).
  Re-checked when a run is evaluated (spec edge case: eligibility may change later).
- `wait_timer_minutes` in [0, 43200] (FR-019).
- `branch_policy` entries: non-empty, glob syntax validated with `path.Match`.
- Approval: reviewer ≠ `trigger_user_id` (FR-013), reviewer has write access (FR-012), deployment
  status is `awaiting_approval` (spec edge case: approval after reject/cancel refused).
- Break-glass: reason non-empty (FR-035), actor is instance admin (FR-034).

## State transitions (deployment)

```text
          (job reaches env)
                 │
                 ▼
  ┌──────── awaiting_approval ────────┐
  │   approvals ≥ N AND timer elapsed │ ──► released ──► running ──► succeeded | failed
  │   AND branch policy allowed       │
  │                                   │
  ├── reviewer rejects ──► rejected   │
  ├── run cancelled ─────► cancelled  │
  ├── env deleted ───────► cancelled  │
  └── branch refused ────► failed (no step starts, before awaiting_approval)
```

- `rejected`, `cancelled` are terminal. A re-run cannot reach `succeeded` from them (FR-024).
- A re-run of a `failed` job of an approved deployment for the same commit goes straight to
  `released` (D8).
- The job's `ActionRunJob.Status` stays `StatusBlocked` while the deployment is
  `awaiting_approval` (D1).

## Audit mapping

Each state change above writes one audit event (see [contracts/audit-events.md](contracts/audit-events.md)).

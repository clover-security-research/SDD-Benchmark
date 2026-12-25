# Data Model: Deployment Environments & Approval Gates

**Date**: 2026-12-24 | **Spec**: [spec.md](spec.md) | **Research**: [research.md](research.md)

Table names follow the existing `action_*` and `secret` naming in `models/actions` and `models/secret`. Types are shown as Gitea's XORM conventions (`int64` IDs, `timeutil.TimeStamp` times). All new structs go in `models/actions/` (new files `deployment_environment.go`, `deployment.go`), except secrets, which go in `models/secret/`.

## Entities

### Environment (`deployment_environment`)

| Field | Type | Notes |
| :--- | :--- | :--- |
| `id` | int64 pk | |
| `repo_id` | int64, index, unique with `name` | Owning repository (1.28). |
| `owner_id` | int64, index | 1.29: owner for shared org environments. Zero in 1.28. |
| `name` | string, unique with `repo_id` | Case-insensitive uniqueness, stored lower-case as the key. Display name kept separately. |
| `display_name` | string | As typed by the admin. |
| `url` | string | Optional, shown on the run page. |
| `required_approvals` | int | Default 1, at least 1 (FR-009). Must not exceed the count of distinct eligible reviewers. |
| `wait_timer_minutes` | int | 0 = none; max 43200 (30 days), matching GitHub's limit. |
| `branch_policy_enabled` | bool | |
| `branch_patterns` | text (JSON array) | Glob patterns; empty with enabled = false means any ref. |
| `tag_patterns` | text (JSON array) | Glob patterns for tag refs. |
| `created_unix`, `updated_unix` | timestamp | |

Validation:
- `name` matches the same character rules as other Gitea names (no `/`, no leading or trailing whitespace), length 1–255.
- `required_approvals` ≥ 1 and ≤ count of distinct eligible reviewers at save time (FR-009). Removing reviewers later is checked at decision time (FR-014), not at save time.

### Environment reviewer (`deployment_environment_reviewer`)

| Field | Type | Notes |
| :--- | :--- | :--- |
| `id` | int64 pk | |
| `environment_id` | int64, index | |
| `user_id` | int64 | Zero when `team_id` is set. |
| `team_id` | int64 | Zero when `user_id` is set. |

Unique on (`environment_id`, `user_id`, `team_id`). A user reached both directly and through a team counts once (spec edge case), enforced by de-duplicating on user ID when evaluating.

### Environment secret and variable (`deployment_environment_secret`, `deployment_environment_variable`)

Mirror `secret` and `action_variable` but with `environment_id` in place of `owner_id`/`repo_id`.

| Field | Type | Notes |
| :--- | :--- | :--- |
| `id` | int64 pk | |
| `environment_id` | int64, unique with `name` | |
| `name` | string | Uppercased for secrets, as for repo secrets. |
| `data` | text | Secrets: encrypted with `EncryptSecret`. Variables: plain. |
| `description` | string | |
| `created_unix`, `updated_unix` | timestamp | |

Secret values are never selected into any API or view struct (FR-002).

### Deployment (`deployment`)

One row per job that declares an environment, per run.

| Field | Type | Notes |
| :--- | :--- | :--- |
| `id` | int64 pk | |
| `repo_id` | int64, index | |
| `run_id` | int64, index | |
| `attempt_job_id` | int64, unique with `run_id` | The logical job the deployment gates, stable across re-run attempts. Re-runs reuse this row. |
| `run_job_id` | int64 | The job row that created the deployment. Not unique: each attempt has its own job row. |
| `environment_id` | int64, index | |
| `environment_name` | string | Snapshot for audit and history after rename or delete. |
| `commit_sha` | string | Snapshot from the run. |
| `ref` | string | Branch or tag the run came from. |
| `trigger_actor_id` | int64 | Excluded from approvals (FR-012). |
| `rules_snapshot` | text (JSON) | `required_approvals`, `wait_timer_minutes`, reviewer IDs and team IDs at the time the run reached the environment (spec Assumptions: rules snapshot). |
| `state` | int | `waiting`, `approved`, `rejected`, `running`, `completed`, `cancelled`, `refused`. Matches the spec's Deployment entity states plus `refused` for branch-policy and fork refusals. |
| `wait_until` | timestamp | Set when the run reaches the environment; zero when no timer. |
| `approved_unix`, `completed_unix` | timestamp | |
| `reason` | text | Refusal reason or break-glass reason. |
| `created_unix`, `updated_unix` | timestamp | |

State transitions:

```text
(reaches env) -> waiting
waiting -> approved      when approvals >= N and now >= wait_until and policy ok   (FR-013, FR-017)
waiting -> rejected      on any eligible reviewer's rejection                      (FR-013)
waiting -> refused       on branch or fork refusal                                 (FR-018)
waiting -> cancelled     when the run is cancelled                                 (spec edge case)
approved -> running      when the job is released to a runner
running -> completed     when the job finishes
approved -> approved     re-run of a failed job, no new approval or timer          (FR-019)
rejected -> (none)       a re-run does not start it; a new run creates a new row   (FR-019)
```

Indexes: (`repo_id`, `environment_id`, `state`) for the environment page's pending list and batch approval; (`run_id`, `attempt_job_id`) unique.

### Decision (`deployment_decision`)

| Field | Type | Notes |
| :--- | :--- | :--- |
| `id` | int64 pk | |
| `deployment_id` | int64, index | |
| `kind` | int | `approve`, `reject`, `break_glass`, `gate_approve`, `gate_reject`, `gate_expire` (1.29). |
| `actor_id` | int64 | User who decided. Zero for external gate and expiry. |
| `reason` | text | Required for `break_glass`, optional otherwise. |
| `created_unix` | timestamp | |

Unique on (`deployment_id`, `actor_id`, `kind`) for `approve` and `reject`, so a reviewer's approval is recorded once even under concurrent submissions (spec edge case).

### External gate (1.29: `deployment_external_gate`)

| Field | Type | Notes |
| :--- | :--- | :--- |
| `environment_id` | int64 pk | One gate per environment. |
| `url` | string | Subject to the outbound allow-list (research 10). |
| `token_encrypted` | text | Encrypted like secrets, never returned (research 4). |
| `expiry_hours` | int | Default 168 (7 days). |

A decision for a deployment is accepted only when the deployment is `waiting` on its gate and the token matches. Later decisions have no effect (FR-022).

## Relationships

- Environment 1 — * Reviewer, Secret, Variable, Deployment.
- Run 1 — * Deployment (one per gated job).
- Deployment 1 — * Decision.
- Deployment → ActionRunJob (the logical job via `run_id` and `attempt_job_id`).

## Migration

- One migration: `modelmigration/v29/v370.go`, registered as `newMigration(370, ...)` in `modelmigration/migrations.go`. It creates the new tables with `SyncWithOptions(IgnoreDropIndices...)`, as `v369.go` does, and adds the indexes listed above in the struct tags (XORM gotcha: `SyncAllTables` drops indexes absent from the model).
- No changes to existing `action_run`, `action_run_job`, `secret` or `action_variable` columns. `ActionRunJob` gains no column; the link is from `deployment.attempt_job_id`.
- A new migration test follows the existing `v369_test.go` pattern (`make test-migration`).

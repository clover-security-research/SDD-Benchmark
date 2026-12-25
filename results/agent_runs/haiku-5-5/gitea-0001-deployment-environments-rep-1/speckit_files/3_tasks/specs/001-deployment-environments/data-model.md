# Data Model: Deployment Environments & Approval Gates

Scope is 1.28 (FR-039). Tables and fields are in `models/actions`. Migration: `modelmigration/v29/v370.go`, registered as `newMigration(370, "Add deployment environments", ...)`. See [research.md](research.md) for the reasons behind each choice.

## Entities

### Environment (`action_environment`)

| Field | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `repo_id` | bigint, indexed, unique with `name` | Owning repository. 1.28 has no organization-owned environments (FR-002 is 1.29). |
| `name` | varchar(255) | Unique within the repository. Trimmed, case-sensitive, validated with the same rules as repository secret names. |
| `url` | varchar(2048) | Optional. Shown as the deployment link. |
| `wait_minutes` | bigint | 0 to 43200 (30 days), FR-017. |
| `required_reviewer_count` | int | N, at least 1 when any reviewer is set, FR-009. Ignored when there are no reviewers. |
| `branch_patterns` | text (JSON array of strings) | Empty means no restriction for branches, FR-019. |
| `tag_patterns` | text (JSON array of strings) | Empty means no restriction for tags. |
| `created_unix`, `updated_unix` | timestamp | |

**Validation**
- `name` unique per repository; rename is not supported in 1.28 (delete and create).
- `required_reviewer_count` ≤ count of distinct eligible reviewers at save (FR-009).
- At most 10 reviewers (research.md item 6).
- Patterns are compiled with `modules/glob`; invalid patterns are rejected on save.

### Environment reviewer (`action_environment_reviewer`)

| Field | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `environment_id` | bigint, indexed, unique with the reviewer key | |
| `user_id` | bigint | Set for a user reviewer; 0 for a team reviewer. |
| `team_id` | bigint | Set for a team reviewer; 0 for a user reviewer. |

Exactly one of `user_id` or `team_id` is non-zero. Eligibility is not stored; it is checked at decision time (FR-011).

### Environment secret (`action_environment_secret`)

| Field | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `environment_id` | bigint, unique with `name` | |
| `name` | varchar(255) | |
| `data` | longtext | Encrypted with `modules/secret` and `setting.SecretKey`, as repository secrets. Never returned. |
| `description` | text | Max 4096 characters. |
| `created_unix` | timestamp | |

Write-only (FR-003). Max data length 65536, as repository secrets.

### Environment variable (`action_environment_variable`)

| Field | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `environment_id` | bigint, unique with `name` | |
| `name`, `data` | varchar / text | Readable by repository readers (FR-004). |

### Deployment (`action_deployment`)

One row per run job that declares an environment.

| Field | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `repo_id` | bigint, indexed | |
| `run_id`, `run_job_id` | bigint, indexed | `run_job_id` is the job row of the attempt that created it. |
| `environment_id` | bigint, indexed | Null is not allowed; a deleted environment fails the job (FR-005, edge case). |
| `environment_name` | varchar(255) | Copied at creation, so the audit and history still show it after rename or delete. |
| `commit_sha` | varchar(64), indexed | |
| `workflow_hash` | varchar(64) | SHA-256 of the job's stored `WorkflowPayload`. |
| `trigger_user_id` | bigint | Copied from the run. Never counted as an approver (FR-012). |
| `status` | int | See the state machine below. |
| `wait_minutes` | bigint | Copied from the environment at creation (edge case). |
| `wait_until` | timestamp, nullable | Set when reviewers are satisfied and a wait applies. Checked by the cron task. |
| `approved_from_id` | bigint | Set on re-runs that carry an approval forward (FR-021). 0 otherwise. |
| `version` | int | Optimistic lock, as `ActionRun.Version`. |
| `created_unix`, `updated_unix`, `completed_unix` | timestamp | |

**Index**: `(repo_id, environment_id, commit_sha, workflow_hash, status)` for the re-run lookup.

### Deployment decision (`action_deployment_decision`)

| Field | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `deployment_id` | bigint, unique with `decider_user_id` | |
| `decider_user_id` | bigint | |
| `decision` | int | `approved` or `rejected`. |
| `commit_sha` | varchar(64) | Copied from the deployment, so the decision alone shows the commit (FR-014). |
| `created_unix` | timestamp | |

A second decision by the same user on the same deployment is a no-op (spec edge case). A rejection by an eligible reviewer ends the deployment (FR-013).

## State machine: deployment

```text
            job needs met
(none) ───────────────────► waiting_reviewers ──── N eligible approvals ────► (timer?)
                                  │                                           │
                                  │ eligible rejection                        │ wait_until passes
                                  ▼                                           ▼
                              rejected                                     approved ──► job starts (StatusWaiting)
                                                                              │
                  cancel while held (any state before approved) ──► cancelled │
                                                                              ▼
                                                                      completed (job finished)

re-run with same env, commit, workflow_hash and an approved source ──► approved (approved_from_id set; timer and branch policy still applied)
```

- `waiting_reviewers`: the job is `StatusBlocked`. Entered on job-needs-met when the environment has reviewers.
- `rejected`: terminal. The job is set to `StatusFailure` with the rejecter, environment and commit in the reason (spec User Story 2, scenario 5). No secrets are injected.
- `cancelled`: terminal. Recorded when the run or job is cancelled while held (edge case).
- `approved`: reviewers satisfied (or none required) and timer cleared. The only state in which values are injected.
- `completed`: terminal, set when the job finishes. Written with the deployment-completion audit event.

Branch and tag policy is evaluated on the transition into `approved` and on every re-run (FR-019, FR-020). A failed branch policy moves the job to `StatusFailure` with a reason and no deployment is approved.

## Relationships

- Environment 1—N reviewer rows, N secret rows, N variable rows.
- Repository 1—N environments (`repo_id`).
- Deployment N—1 environment, N—1 run job, N—1 run.
- Deployment 1—N decisions.
- Deployment N—0..1 approved-from deployment (re-runs).

## Audit

Each transition writes an `actions:environment:*` event (see [contracts/audit-events.md](contracts/audit-events.md)). Audit metadata carries the environment name, repository, commit, deployment ID and secret names only, never values.

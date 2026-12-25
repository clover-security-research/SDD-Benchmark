# Data Model: Deployment Environments & Approval Gates

All new models live in `models/actions` and are created by one migration (ID 370, `modelmigration/v29`). Timestamps are `timeutil.TimeStamp`. Decision references (D*n*) point to [research.md](research.md).

## New tables

### `action_environment`

A named deployment target owned by a repository or an organisation (FR-001, FR-004).

| Column | Type | Notes |
|--------|------|-------|
| `id` | int64 pk | |
| `owner_id` | int64 | organisation ID for organisation environments, else 0 |
| `repo_id` | int64 | repository ID for repository environments, else 0 |
| `name` | varchar(255) | as entered |
| `lower_name` | varchar(255) | unique with (`owner_id`, `repo_id`) |
| `url` | text | optional |
| `required_approvals` | int | 0 = no reviewer rule, otherwise N ≥ 1 |
| `wait_timer_minutes` | int | 0 = none, otherwise 1 to 43200 |
| `gate_url` | text | empty = no external gate |
| `gate_secret` | text | encrypted with `SECRET_KEY`, write-only |
| `rules_version` | int64 | incremented by every protection-rule change (D9) |
| `created_unix`, `updated_unix` | | |

Rules:

- Exactly one of `owner_id`, `repo_id` is non-zero, as for `secret`.
- Name: 1 to 255 characters, no control characters, unique ignoring case within its owner (FR-001).
- `required_approvals > 0` requires at least one reviewer row. Saving warns when N exceeds the number of people who could approve.
- `gate_url` must be `http` or `https` and pass the webhook egress policy when saved (FR-030).
- "Has protection rules" means any of: `required_approvals > 0`, `wait_timer_minutes > 0`, a branch policy row, a `gate_url`. The settings page warns when an environment has secrets and no protection rules (FR-013).

### `action_environment_reviewer`

| Column | Type | Notes |
|--------|------|-------|
| `id` | int64 pk | |
| `environment_id` | int64 | index, unique with (`type`, `reviewer_id`) |
| `type` | int | 1 = user, 2 = team |
| `reviewer_id` | int64 | user ID or team ID |

Teams must belong to the organisation that owns the environment or its repository.

### `action_environment_branch_policy`

| Column | Type | Notes |
|--------|------|-------|
| `id` | int64 pk | |
| `environment_id` | int64 | index, unique with (`type`, `pattern`) |
| `type` | int | 1 = branch, 2 = tag |
| `pattern` | varchar(255) | exact name or glob, `/` is a separator |

No rows means every ref may deploy.

### `action_environment_secret`

| Column | Type | Notes |
|--------|------|-------|
| `id` | int64 pk | |
| `environment_id` | int64 | unique with `name` |
| `name` | varchar(255) | upper-cased, same validation as `secret.name` |
| `data` | longtext | encrypted with `SECRET_KEY`; never returned (FR-002) |
| `description` | text | |
| `created_unix`, `updated_unix` | | |

### `action_environment_variable`

Same columns as `action_environment_secret`, with `data` stored in clear, same limits as `action_variable`.

### `action_deployment`

One run attempt's deployment of one commit to one environment (D5).

| Column | Type | Notes |
|--------|------|-------|
| `id` | int64 pk | |
| `repo_id` | int64 | index with `status` |
| `run_id` | int64 | unique with (`run_attempt_id`, `environment_id`) |
| `run_attempt_id` | int64 | |
| `environment_id` | int64 | index with `status` |
| `environment_name` | varchar(255) | kept after the environment is deleted |
| `environment_level` | int | 1 = repository, 2 = organisation (FR-012) |
| `commit_sha` | varchar(64) | |
| `ref` | varchar(255) | ref that triggered the run |
| `trigger_user_id` | int64 | trigger user of this attempt |
| `status` | int | see state machine |
| `wait_until_unix` | timestamp | 0 = no timer |
| `expires_unix` | timestamp | created + 30 days (FR-026) |
| `rules_version` | int64 | environment's value when released (D9) |
| `release_reason` | int | 0 none, 1 no rules, 2 approved, 3 carried over, 4 break-glass |
| `released_by_id` | int64 | break-glass administrator or re-running user, else 0 |
| `release_note` | text | break-glass reason |
| `bypassed_rules` | JSON text | break-glass only: any of `reviewers`, `wait_timer`, `external_gate` |
| `carried_over_from_id` | int64 | earlier deployment whose release was reused |
| `released_unix`, `finished_unix`, `created_unix`, `updated_unix` | | |

### `action_deployment_review`

One reviewer's decision (FR-014 to FR-019).

| Column | Type | Notes |
|--------|------|-------|
| `id` | int64 pk | |
| `deployment_id` | int64 | unique with `user_id` |
| `user_id` | int64 | |
| `state` | int | 1 = approved, 2 = rejected |
| `comment` | text | optional |
| `created_unix` | | |

### `action_deployment_gate_request`

One call to the external gate (FR-029 to FR-033).

| Column | Type | Notes |
|--------|------|-------|
| `id` | int64 pk | |
| `deployment_id` | int64 | unique |
| `token_hash` | varchar(64) | SHA-256 of the credential, unique; the credential itself is never stored |
| `status` | int | 1 pending delivery, 2 delivered, 3 delivery failed, 4 approved, 5 rejected, 6 void |
| `response_status` | int | HTTP status of the last delivery, for the run page; the response body is not kept |
| `comment` | text | from the decision |
| `decided_unix`, `created_unix`, `updated_unix` | | |

## Changed tables

### `action_run_job`

| Column | Type | Notes |
|--------|------|-------|
| `deployment_id` | int64, index, default 0 | deployment this job waits for or runs under; 0 = no environment |

## Workflow model

`jobparser.Job` gains `RawEnvironment yaml.Node` (`yaml:"environment,omitempty"`), carried through `Clone` and the single-job payload.

## Deployment state machine

```text
                    branch policy fails ──────────────► refused
                    │
(job reaches gate) ─┼─ no rules / carried over ───────► released
                    │
                    └─► waiting ─┬─ all rules satisfied ► released ─┬─ every job succeeded ─► succeeded
                                 ├─ break-glass ────────► released  └─ otherwise ───────────► failed
                                 ├─ reviewer or gate rejects ─────► rejected
                                 ├─ run/job cancelled, environment deleted ► cancelled
                                 └─ 30 days ──────────────────────► expired
```

- `refused`, `rejected`, `cancelled`, `expired`, `succeeded` and `failed` are final. Every transition out of `waiting` is a conditional `UPDATE … WHERE status = waiting`, so concurrent decisions cannot both win (FR-018, FR-032).
- "All rules satisfied" is evaluated against the environment as it is at that moment: N currently eligible approvers, `wait_until_unix` passed, gate request `approved` (FR-017 and the "rules change while pending" edge case). A rule added while a deployment waits must be satisfied; a gate added then gets its request at the next evaluation.
- Jobs of a `refused`, `rejected` or `expired` deployment end as `failure` with a job error summary; jobs of a `cancelled` one end as `cancelled`.
- Leaving `waiting` voids the gate request.

## Eligibility to review (FR-015, FR-016)

A user may approve or reject a `waiting` deployment when all hold at that moment:

1. They are listed in `action_environment_reviewer` directly, or are a member of a listed team.
2. They have write access to the repository's Actions unit.
3. They are not `action_run.trigger_user_id` and not the `trigger_user_id` of any attempt of the run up to and including the deployment's attempt.
4. The request is not authenticated with a job token (FR-040).

## Secret and variable resolution (FR-006, FR-008, FR-009)

For a task whose job has `deployment_id` pointing at a deployment in `released` status:

- Secrets: owner < repository < environment, then the existing reusable-workflow narrowing.
- Variables: global < owner < repository < environment, in the runner payload only. Server-side expression evaluation (`if`, concurrency, matrix, the environment name itself) keeps using run-level variables.

For every other task nothing from any environment is read. Fork pull-request runs keep today's early return and additionally never get a deployment: a job of such a run that targets an environment fails (FR-009).

## Deletion

| When | Effect |
|------|--------|
| Environment deleted | its `waiting` deployments become `cancelled`; reviewers, branch policies, secrets, variables removed; finished deployments stay |
| Run deleted or pruned | its deployments, reviews and gate requests removed |
| Repository deleted | its environments and everything above removed |
| Organisation deleted | its environments removed |

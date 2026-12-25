# Phase 1 Data Model: Deployment Environments & Approval Gates

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All tables are new, live in `models/actions`, and are created by one migration in `modelmigration/v29`.
No existing table changes. Timestamps are `timeutil.TimeStamp` (Unix seconds).

```text
action_environment 1 ──< action_environment_secret
                   1 ──< action_environment_variable
                   1 ──< action_deployment >── 1 action_run_job   (one deployment per job row)
                                    1 ──< action_deployment_review
                                    1 ──0..1 action_deployment_gate
```

## action_environment

A named deployment target of a repository or an organisation, with its protection rules.

| Field | Type | Notes |
|---|---|---|
| `id` | int64 pk | |
| `owner_id` | int64 | Organisation ID for a shared environment, else 0 |
| `repo_id` | int64 | Repository ID for a repository environment, else 0 |
| `name` | varchar(100) | As entered; immutable |
| `lower_name` | varchar(100) | `UNIQUE(owner_id, repo_id, lower_name)` |
| `url` | text | Optional |
| `reviewer_user_ids` | JSON `[]int64` | |
| `reviewer_team_ids` | JSON `[]int64` | Teams of the owning organisation |
| `required_approvals` | int | 0 when no reviewers are configured |
| `wait_timer` | int | Minutes, 0–43,200 |
| `deployment_ref_patterns` | JSON `[]string` | Empty = any branch or tag |
| `gate_url` | text | Empty = no external gate |
| `gate_secret` | text | Encrypted; signs gate requests; write-only |
| `gate_timeout` | int | Minutes; 0 = instance default |
| `rules_version` | int64 | Incremented on every change to the rule fields above |
| `created_unix`, `updated_unix` | timestamp | |

**Rules**

- Exactly one of `owner_id`, `repo_id` is non-zero (as for `action_variable`).
- `name`: 1–100 characters from `A–Z a–z 0–9 . _ -`, first character a letter or digit; unique within its scope ignoring case (FR-002).
- `required_approvals`: when any reviewer is configured, between 1 and the number of distinct currently eligible reviewers; otherwise 0 (FR-015).
- `deployment_ref_patterns`: each compiles with `modules/glob.Compile(p, '/')`.
- `gate_url`: absolute `http` or `https` URL.
- "Has protection rules" = reviewers configured, or `wait_timer > 0`, or `gate_url` set. A ref policy alone refuses or admits, it does not hold.
- **Resolution** of a name used by a job in repository R: R's environment with that lower-cased name, else the environment of R's owner when the owner is an organisation (FR-037).
- **Delete**: its secrets and variables are deleted; its `awaiting_approval` deployments become `rejected` (`environment_deleted`); finished deployments keep their snapshot of the name (spec edge case).

## action_environment_secret

| Field | Type | Notes |
|---|---|---|
| `id` | int64 pk | |
| `environment_id` | int64 | `UNIQUE(environment_id, name)` |
| `name` | varchar(255) | Upper-cased; `services/secrets.ValidateName` |
| `data` | longtext | Encrypted with the instance secret key; never returned (FR-003) |
| `description` | text | |
| `created_unix`, `updated_unix` | timestamp | `updated_unix` is the "last updated" shown to admins |

## action_environment_variable

| Field | Type | Notes |
|---|---|---|
| `id` | int64 pk | |
| `environment_id` | int64 | `UNIQUE(environment_id, name)` |
| `name` | varchar(255) | Upper-cased; same name rule as secrets |
| `data` | longtext | Up to 65,536 characters, as for `action_variable` |
| `description` | text | |
| `created_unix`, `updated_unix` | timestamp | |

**Precedence when delivered to a released job** (FR-005): environment > repository > organisation/user > instance.

## action_deployment

One job's attempt to run against one environment at one commit.

| Field | Type | Notes |
|---|---|---|
| `id` | int64 pk | |
| `repo_id` | int64 index | Repository whose run deploys |
| `run_id` | int64 index | |
| `run_attempt_id` | int64 | |
| `job_id` | int64 unique | The `action_run_job` row; binds the release to one job (FR-012) |
| `attempt_job_id` | int64 | Stable across attempts; used by carry-over |
| `environment_id` | int64 index | Resolved once, at creation |
| `environment_name` | varchar(100) | Snapshot for history after deletion |
| `commit_sha` | varchar(64) | |
| `ref` | varchar(255) | Full ref of the run |
| `payload_hash` | char(64) | SHA-256 of the job's workflow payload at creation |
| `trigger_user_id` | int64 | Who triggered the run, or the re-run for later attempts |
| `status` | int index | See states |
| `reject_reason` | varchar(32) | `reviewer`, `branch_policy`, `external_gate`, `gate_timeout`, `gate_undeliverable`, `environment_deleted` |
| `release_reason` | varchar(32) | `no_rules`, `approved`, `carried_over`, `break_glass` |
| `released_rules_version` | int64 | Environment `rules_version` at release |
| `carried_from_id` | int64 | Root deployment whose approval was reused |
| `bypass_user_id` | int64 | Instance administrator who used break-glass |
| `bypass_reason` | text | |
| `held_unix` | timestamp | Start of the hold; the wait timer and pending limit count from here |
| `timer_passed_unix` | timestamp | When the wait timer was first seen elapsed |
| `released_unix`, `finished_unix` | timestamp | |
| `created_unix`, `updated_unix` | timestamp | |

**States** (API names)

```text
                 ┌─────────────────────────── refused by ref policy ──► rejected
 job reaches ────┤
 the gate        ├── no rules / carried over ─────────────────────────► released
                 │
                 └── rules ──► awaiting_approval ──┬─ all rules satisfied ─► released
                                                   ├─ break-glass ─────────► released
                                                   ├─ reviewer rejects ────► rejected
                                                   ├─ gate rejects / times out / undeliverable ► rejected
                                                   ├─ environment deleted ─► rejected
                                                   ├─ pending limit ───────► expired
                                                   └─ run or job cancelled ► cancelled

 released ──► succeeded | failed | cancelled      (from the job's result)
```

- Every transition is a conditional update on the current status, so the first decision wins.
- **Release test** for `awaiting_approval`, using the environment as it is now (FR-013): distinct approving reviewers who are eligible now ≥ `required_approvals` (FR-017); `now ≥ held_unix + wait_timer` (FR-024); gate, if configured, is `approved` (FR-033); and the job's commit and payload hash still equal the stored ones (FR-012).
- **Break-glass** is accepted only in `awaiting_approval` (FR-044).
- **Carry-over** conditions are in [research.md §6](./research.md#6-re-run-carry-over).
- While a row exists and is not `released`, its job cannot be claimed by a runner, whatever the feature switch says.

## action_deployment_review

An approval or rejection by one person for one deployment.

| Field | Type | Notes |
|---|---|---|
| `id` | int64 pk | |
| `deployment_id` | int64 | `UNIQUE(deployment_id, reviewer_id)` — one decision per person (US2 scenario 3) |
| `reviewer_id` | int64 | |
| `state` | int | `approved`, `rejected` |
| `comment` | text | Optional |
| `created_unix` | timestamp | |

**Rules**: accepted only while the deployment is `awaiting_approval`; only from an individual user who is an eligible reviewer at that moment and is not `trigger_user_id` nor the run's trigger user (FR-016, FR-018, FR-020). A rejection moves the deployment to `rejected` in the same transaction (FR-019). An approval from someone who later loses eligibility stays stored but is not counted (spec edge case).

## action_deployment_gate

One notification to an external system for one deployment.

| Field | Type | Notes |
|---|---|---|
| `id` | int64 pk | |
| `deployment_id` | int64 unique | |
| `url` | text | Gate URL at request time |
| `token_hash`, `token_salt` | varchar | The token itself is never stored |
| `state` | int | `pending`, `approved`, `rejected`, `timed_out`, `undeliverable` |
| `comment` | text | From the external system |
| `deadline_unix` | timestamp | `held_unix` + the smaller of the environment's and the instance's gate timeout |
| `delivered_unix`, `decided_unix` | timestamp | |
| `created_unix` | timestamp | |

**Rules**: a decision is accepted only with the matching token, in state `pending`, before `deadline_unix`; accepting it is a conditional update from `pending`, which makes the token single-use and the first decision final (FR-032, FR-033). `rejected`, `timed_out` and `undeliverable` reject the deployment (FR-034).

## Audit entry

Not a new table: rows of the existing `audit_event` with actions under `actions:environment:`. See [contracts/audit-events.md](./contracts/audit-events.md).

## Deletion

| When | Removed |
|---|---|
| Environment deleted | Its secrets and variables |
| Run deleted or pruned | Its deployments, their reviews and gates |
| Repository deleted | Its environments, their secrets and variables, and all of its deployments, reviews and gates |
| Organisation deleted | Its environments, their secrets and variables |

# Data Model: Rulesets & Push Protection

**Feature**: `001-rulesets-push-protection` | **Plan**: [plan.md](plan.md) | **Research**: [research.md](research.md)

Tables are defined in `models/ruleset` and created by `modelmigration/v29/v370.go`. Names follow the Gitea convention (singular, snake_case). Timestamps use `timeutil` Unix seconds, as elsewhere in `models/`.

## Entities

### Ruleset (`ruleset`)

| Field | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `owner_id` | bigint, indexed | Organization ID for organization rulesets; repository owner ID for repository rulesets |
| `repo_id` | bigint, 0 for organization rulesets | Set for repository rulesets. Indexed with `owner_id` |
| `name` | varchar(100) | Unique per (`owner_id`, `repo_id`) |
| `enforcement` | varchar(16) | `active`, `evaluate`, `disabled`. New rulesets default to `evaluate` (FR-008) |
| `targets` | text (JSON) | Repository include/exclude patterns (organization rulesets only) and ref include/exclude patterns, including `default` and `all` refs (FR-003) |
| `rules` | text (JSON) | List of rule objects: `type` plus parameters (`required_approvals`, `required_status_checks`, `signature_required`, `custom_patterns`, `builtin_secret_patterns`, `external_checks`). Types from FR-010 to FR-014 |
| `bypass` | text (JSON) | List of bypass entries: `user`, `team`, `repo_admin`, `deploy_key`, `deploy_token`, `gitea_actions`. Team entries only on organization rulesets (FR-017) |
| `bypass_reviewer_team_id` | bigint, 0 for none | Team whose members decide bypass requests. If 0 on an organization ruleset, no reviewers exist. On a repository ruleset owned by a user, reviewers are repository admins (spec edge case) |
| `created_unix`, `updated_unix` | bigint | |
| `creator_id`, `updater_id` | bigint | Creator and last updater (Key Entities) |

Validation on save (in `models/ruleset`):

- Name is non-empty and unique within its scope.
- `enforcement` is one of the three values.
- Organization ruleset targets may include repository patterns; repository ruleset targets must not.
- A repository ruleset may only add rules. Saving it never removes an inherited rule, because inherited rules are not stored on it (FR-004).
- Count per owner must stay below `[ruleset] MAX_PER_OWNER` (default 75) at create time, checked in the same transaction as the insert (spec edge case).

### Repository Override (`ruleset_repo_override`)

Grants one repository an Evaluate override for an inherited Active organization ruleset (FR-005).

| Field | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `ruleset_id` | bigint | Organization ruleset |
| `repo_id` | bigint | Repository the override applies to |
| `set_by_id` | bigint | Organization owner who set it; shown on the ruleset card |
| `created_unix` | bigint | |

Unique index on (`ruleset_id`, `repo_id`).

### Bypass Request (`ruleset_bypass_request`)

| Field | Type | Notes |
|---|---|---|
| `id` | bigint PK | Shown as request `#N` |
| `ruleset_id` | bigint, indexed | Only this ruleset is bypassed (FR-022) |
| `repo_id` | bigint, indexed | |
| `branch_name` | varchar(255) | Approval is recorded per branch, not per commit |
| `requester_id` | bigint | Only the user whose push was rejected may submit (FR-040) |
| `reason` | text | Required, non-empty |
| `rule_type` | varchar(64) | Rule that blocked the push |
| `finding_json` | text | Masked findings for the same evaluation (FR-036) |
| `status` | varchar(16) | `pending`, `approved`, `denied`, `expired`, `closed` |
| `decider_id` | bigint | Reviewer who decided; 0 until decided |
| `decided_unix` | bigint | Decision time |
| `expires_unix` | bigint, indexed | For `pending`: created + 7 days. For `approved`: decided + 24 h |
| `created_unix` | bigint | |

Indexes: (`repo_id`, `requester_id`, `branch_name`, `status`) for the push-time lookup; (`status`, `expires_unix`) for the expiry cron task.

### Rule Evaluation (`ruleset_evaluation`)

One row per ruleset per push or merge evaluation (FR-030).

| Field | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `owner_id`, `repo_id` | bigint, indexed | `owner_id` drives the organization view (FR-031) |
| `ruleset_id` | bigint, indexed | 0 if the ruleset was deleted after the evaluation |
| `ruleset_name` | varchar(100) | Copied at evaluation time so deleted rulesets stay readable |
| `actor_id` | bigint, indexed | Doer, or the Actions task's user |
| `actor_name` | varchar(255) | Copied for display |
| `ref_name` | varchar(255), indexed | Full ref name |
| `old_commit`, `new_commit` | varchar(64) | |
| `operation` | varchar(16) | `push` or `merge` |
| `outcome` | varchar(16) | `pass`, `fail`, `bypassed`, `evaluate-fail` (FR-030) |
| `bypass_request_id` | bigint | Set when `outcome` is `bypassed` through an approved request |
| `details` | text (JSON) | Per-rule results: failing commit, failing check, push-protection findings (file, line, credential type, masked match), external check status and detail |
| `created_unix` | bigint, indexed | Retention cutoff uses this column (FR-033) |

Indexes: (`repo_id`, `created_unix`) and (`owner_id`, `created_unix`). Filters by ruleset, actor, outcome and branch scan within these ranges; add indexes only if a query is slow in tests.

### External Check (`external_check`)

| Field | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `repo_id` | bigint, indexed | |
| `name` | varchar(64) | Used in the status context `ruleset/<name>`. Unique per repository. Letters, digits, `-` and `_` only |
| `url` | varchar(2048) | HTTP or HTTPS |
| `secret` | text | Shared secret, stored encrypted with the instance secret key, never returned by the API or the UI after save (FR-024) |
| `created_unix`, `updated_unix` | bigint | |
| `creator_id` | bigint | |

Latest result per commit is not stored here. It is a commit status with context `ruleset/<name>` (existing `commit_status` table). The status description carries the first 1 KB of the response on failure (FR-027).

## Relationships

```text
Organization (owner_id) 1 ── * Ruleset (repo_id = 0)
Repository   (repo_id)  1 ── * Ruleset (repo_id > 0)
Ruleset      1 ── * Ruleset_Repo_Override  (organization rulesets only)
Ruleset      1 ── * Ruleset_Bypass_Request
Ruleset      1 ── * Ruleset_Evaluation     (ruleset_id may become 0 after deletion)
Repository   1 ── * External_Check
Repository   1 ── * commit_status           (context ruleset/<name>, existing table)
```

## State transitions

### Ruleset enforcement

Any mode can move to any other mode; the mode only decides what happens on evaluation:

- `evaluate`: results are recorded, nothing is blocked (FR-007). New rulesets start here (FR-008).
- `active`: results are recorded and failures block the push or merge.
- `disabled`: nothing is evaluated or recorded.
- Deleting or disabling a ruleset closes its pending and approved bypass requests (spec edge case).
- A repository override turns an inherited `active` ruleset into `evaluate` for that repository only.

### Bypass request

```text
              submit (requester = rejected pusher, reason required)
                              │
                              ▼
                         ┌─────────┐
           7 days pass    │ pending │   reviewer approves (first decision wins)
     ┌──────────────────  └─────────┘ ──────────────────┐
     ▼                         │                        ▼
┌─────────┐              reviewer denies          ┌──────────┐  24 h pass  ┌─────────┐
│ expired │ ◄─────────────────┘                  │ approved │ ──────────► │ expired │
└─────────┘                                       └──────────┘             └─────────┘
                                                       │
                                     ruleset deleted or disabled
                                                       ▼
                                                  ┌────────┐
                                                  │ closed │
                                                  └────────┘
```

- `denied`, `expired` and `closed` grant nothing (FR-023).
- Only `approved` with `expires_unix` in the future grants a bypass, and only for the matching requester, ruleset, repository and branch.
- A requester cannot decide their own request (FR-021).

## Validation rules from requirements

| Rule | Source |
|---|---|
| Repository ruleset cannot remove or relax an inherited organization rule | FR-004, Story 1 scenario 4 |
| Only organization owners set a repository override | FR-005 |
| New rulesets default to Evaluate | FR-008 |
| At most 75 rulesets per owner by default | FR-009 |
| `required_approvals` defaults to 1 and must be at least 1 | FR-011 |
| Custom patterns must compile as RE2 | Decision 9 |
| Team bypass entries only on organization rulesets | FR-017 |
| External check name is unique per repository and uses only safe characters for the status context | FR-025 |
| External check URL must be HTTP or HTTPS | FR-024 |
| Shared secret is write-only | FR-024 |
| Only the rejected pusher can submit a bypass request | FR-040 |
| Requests are decided once | FR-021, Story 5 scenario 5 |

# Data Model: Rulesets & Push Protection

New tables are in `models/ruleset` and are created by migration 370. All have an auto-increment `id`. Times are `timeutil.TimeStamp`. JSON columns use `LONGTEXT`, as `ProtectedBranch` does.

## Ruleset (`ruleset`)

| Field | Type | Notes |
|---|---|---|
| `owner_id` | int64, index | Organization ID; 0 for repository rulesets |
| `repo_id` | int64, index | Repository ID; 0 for organization rulesets |
| `name` | varchar(100) | Required; unique per owner, ignoring case |
| `enforcement` | varchar(10) | `active`, `evaluate`, `disabled` |
| `target` | varchar(10) | `branch`, `tag` |
| `config` | JSON | Conditions, rules and reviewer teams, below |
| `created_unix`, `updated_unix` | timestamp | |

**`config`**

- `repo_include`, `repo_exclude`: patterns; organization rulesets only.
- `ref_include`, `ref_exclude`: patterns, plus `~DEFAULT_BRANCH` and `~ALL`.
- `reviewer_team_ids`.
- `rules`: at most one of each type.

| Rule type | Parameters | Targets |
|---|---|---|
| `deletion` | — | branch, tag |
| `non_fast_forward` | — | branch, tag |
| `creation` | — | branch, tag |
| `pull_request` | `required_approving_review_count` (0–10) | branch |
| `required_status_checks` | `contexts[]`, `check_ids[]` | branch, tag |
| `required_signatures` | `require_signer_identity` | branch, tag |
| `push_protection` | `custom_patterns[]` of `{name, regex}` | branch, tag |

**Validation**

- Exactly one of `owner_id` and `repo_id` is set, and the owner is an organization.
- At least one ref include pattern, and for organizations at least one repository include pattern. All patterns compile.
- `~DEFAULT_BRANCH` only for branch rulesets.
- `check_ids` belong to the same organization or repository as the ruleset. `contexts` must not begin with `ruleset/`.
- Reviewer teams belong to the organization. For repository rulesets they also need access to the repository. None are allowed for personal repositories.
- Enforcement defaults to `evaluate` for organizations and `active` for repositories.
- The number per owner does not exceed `MAX_RULESETS_PER_OWNER`.

## Bypass actor (`ruleset_bypass_actor`)

| Field | Type | Notes |
|---|---|---|
| `ruleset_id` | int64, unique(actor) | |
| `actor_type` | varchar(20), unique(actor), index | `user`, `team`, `repository_admin`, `deploy_key`, `gitea_actions` |
| `actor_id` | int64, unique(actor), index | 0 for `repository_admin` and `gitea_actions` |

`team` is valid only for organization rulesets, and `deploy_key` only for repository rulesets with a key of that repository.

## Repository exception (`ruleset_repo_exception`)

| Field | Type | Notes |
|---|---|---|
| `ruleset_id` | int64, unique(rr) | Organization ruleset |
| `repo_id` | int64, unique(rr), index | Repository of that organization |
| `doer_id` | int64 | Owner who set it |
| `created_unix` | timestamp | |

A row makes an Active ruleset behave as Evaluate for that repository only.

## Evaluation (`ruleset_evaluation`)

One row per ref update and ruleset.

| Field | Type | Notes |
|---|---|---|
| `push_uid` | varchar(36), index | Groups evaluations of one operation |
| `repo_id` | int64, index with `id` | |
| `owner_id` | int64, index with `id` | Repository owner at that time |
| `ruleset_id` | int64, index | Kept after the ruleset is deleted |
| `ruleset_name` | varchar(100) | Copy |
| `actor_id` | int64, index | May be a system user |
| `actor_deploy_key_id` | int64 | |
| `action_run_id` | int64 | Set for automatic-token pushes |
| `ref_name` | varchar(255), index | Full ref name |
| `old_commit_id`, `new_commit_id` | varchar(64) | |
| `pull_id` | int64 | Set for merges |
| `outcome` | varchar(15), index | `pass`, `fail`, `bypassed`, `evaluate-fail` |
| `bypass_actor_type` | varchar(20) | When an entry matched |
| `bypass_actor_id` | int64 | |
| `details` | JSON | Below |
| `created_unix` | timestamp, index | |

**`details`**

- `rules[]`: `{type, passed, violations[], error}`.
- `violations[]`: `{key, message, commit}`.
- `findings[]`: `{secret_type, path, line, commit, preview, fingerprint}`, at most 100, with `findings_total`.
- `not_scanned[]`: `{path, commit, reason}`, where reason is `too_large` or `binary`; at most 100, with a total.
- `signatures[]`: `{commit, signer_id, key, instance_key, claimed_author, claimed_committer}`, at most 1,000, with `signatures_truncated`.
- `bypass`: names at the time, including workflow, run and triggering user for Gitea Actions.
- `request_ids[]`: approvals that covered violations.

`fingerprint` and `key` are internal and never leave the service.

The outcome is `bypassed` when an entry matched or approvals covered every violation. An evaluation that failed with an error is `fail` for Active and `evaluate-fail` for Evaluate.

## Bypass request (`ruleset_bypass_request`)

| Field | Type | Notes |
|---|---|---|
| `repo_id` | int64, index | |
| `ruleset_id` | int64, index | |
| `evaluation_id` | int64 | The rejection it came from |
| `requester_id` | int64, index | Individual user |
| `ref_name` | varchar(255) | |
| `reason` | text | Redacted before storing; required; at most 1,000 characters |
| `violations` | JSON | Copy of keys and display details, so it outlives the evaluation |
| `dedup_hash` | varchar(64), index | Requester, ruleset, ref and keys |
| `status` | varchar(10), index | `pending`, `approved`, `denied`, `expired`, `used` |
| `has_reusable`, `has_one_time`, `one_time_used` | bool | Which kinds of violation it covers |
| `decider_id`, `decided_unix`, `decision_comment` | | Comment redacted as well |
| `expires_unix` | timestamp, index | Creation plus 7 days, then decision plus 24 hours |

```text
pending ──approve──▶ approved ──one-time violation consumed, nothing reusable──▶ used
   │                    └──24 h──▶ expired
   ├──deny──▶ denied
   └──7 days, or ruleset deleted──▶ expired
```

- Expiry is always judged by `expires_unix`. A cron task updates `status` for display and metrics.
- If a request covers both kinds, `one_time_used` is set and the status stays `approved` until expiry.
- Deleting a ruleset also expires its approved requests.

## External check (`ruleset_check`)

| Field | Type | Notes |
|---|---|---|
| `owner_id`, `repo_id` | int64, unique(name) | One is 0, as for rulesets |
| `lower_name` | varchar(50), unique(name) | |
| `name` | varchar(50) | Letters, digits, `.`, `_`, `-` |
| `url` | text | `http` or `https`, without user information |
| `secret_encrypted` | text | `modules/secret` with `SECRET_KEY` |
| `created_unix` | timestamp | |

The secret is required. A check cannot be deleted while a ruleset lists its ID.

## Check result (`ruleset_check_result`)

| Field | Type | Notes |
|---|---|---|
| `check_id` | int64, unique(cr) | |
| `repo_id` | int64, unique(cr), index | Base repository |
| `commit_sha` | varchar(64), unique(cr) | |
| `run_uid` | varchar(36) | Changes on each run; late answers for an older run are ignored |
| `state` | varchar(10) | `pending`, `success`, `failure` |
| `description`, `target_url` | text | Plain text; `http` or `https` links only |
| `response_status` | int | |
| `response_excerpt` | text | First 1 KB of a failed response; managers only |
| `ref_name`, `before_sha`, `pull_id`, `pusher_id` | | Used to rebuild the payload |
| `next_attempt_unix`, `deadline_unix` | timestamp, index on the first | For `pending` |
| `updated_unix` | timestamp | |

A re-run sets `pending` first, so an old success does not count while a new answer is awaited.

## Notification (existing table)

New column `ruleset_bypass_request_id` (int64, not null, default 0, index) and new source `NotificationSourceRulesetBypass`.

## Deletion and transfer

| Event | Effect |
|---|---|
| Ruleset deleted | Actors and exceptions deleted; requests expired; evaluations kept |
| Repository deleted | All rows for the repository deleted |
| Organization deleted | Its rulesets and checks deleted |
| User deleted | `user` entries deleted; pending requests expired; history shows the ghost user |
| Team deleted | `team` entries deleted; ID removed from reviewer teams |
| Deploy key deleted | `deploy_key` entries deleted |
| Repository transferred | See [research.md](research.md), R9 and R12 |

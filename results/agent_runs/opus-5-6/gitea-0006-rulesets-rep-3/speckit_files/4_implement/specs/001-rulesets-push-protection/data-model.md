# Data Model: Rulesets & Push Protection

All tables are new and added by migration 370 (`modelmigration/v29/v370.go`). Unless noted, models live in `models/ruleset` and are registered with `db.RegisterModel`. Indexes must be declared in the models, because `SyncAllTables` drops undeclared ones.

## Ruleset (`ruleset`)

| Field | Type | Notes |
|---|---|---|
| `id` | int64 pk | |
| `owner_id` | int64, index | Organization ID, or 0 for a repository ruleset |
| `repo_id` | int64, index | Repository ID, or 0 for an organization ruleset |
| `name` | varchar(255) | Unique per owner or repository, ignoring case (checked under the owner lock) |
| `target` | varchar(10) | `branch`, `tag` |
| `enforcement` | varchar(10) | `active`, `evaluate`, `disabled` |
| `config` | longtext JSON | `RulesetConfig` below |
| `created_unix`, `updated_unix` | timestamp | |

Exactly one of `owner_id` and `repo_id` is set.

**RulesetConfig**

| Field | Content |
|---|---|
| `repository_name` | `include[]`, `exclude[]`. Organization rulesets only |
| `ref_name` | `include[]`, `exclude[]` |
| `rules[]` | `type` and `parameters`, at most one per type |
| `bypass_actors[]` | `actor_type`, `actor_id` |
| `bypass_reviewer_team_ids[]` | Teams of the owning organization |

**Rule types**

| Type | Parameters |
|---|---|
| `creation`, `deletion`, `non_fast_forward` | none |
| `pull_request` | `required_approving_review_count` (0 or more) |
| `required_status_checks` | `contexts[]`, `external_check_ids[]`, at least one in total |
| `required_signatures` | `require_signer_is_author` (default false) |
| `push_protection` | `custom_patterns[]` of `name`, `pattern` |

**Bypass actor types**: `user`, `team`, `repository_admin`, `deploy_key` (keys and tokens, which share the `deploy_key` table), `gitea_actions`.

**Validation**

- Include lists need at least one entry. Patterns are `modules/glob` globs with `/` as separator, or `~ALL`; ref patterns also accept `~DEFAULT_BRANCH`. Refs are case-sensitive, repository names are not. Exclusion wins.
- New organization rulesets default to `evaluate`, repository rulesets to `active`.
- `team` actors and reviewer teams must belong to the owning organization. `deploy_key` is allowed only in repository rulesets and must belong to the repository.
- `external_check_ids` must have the same owner as the ruleset. Contexts starting with `ruleset/` are refused.
- `pull_request` is allowed only for the target `branch`.
- Custom patterns: at most 50, 1,024 characters each, unique names, must compile and must not match the empty string.
- Count per owner or repository is at most `[ruleset] MAX_PER_OWNER`, checked under `globallock`.

## RulesetRepoEvaluate (`ruleset_repo_evaluate`)

Per-repository Evaluate setting (FR-009).

| Field | Type | Notes |
|---|---|---|
| `id` | int64 pk | |
| `ruleset_id`, `repo_id` | int64 | unique together, index on `repo_id` |
| `doer_id` | int64 | |
| `created_unix` | timestamp | |

It lowers `active` to `evaluate` for the repository. It has no effect on other enforcements.

## Evaluation (`ruleset_evaluation`)

One row per ruleset and ref update.

| Field | Type | Notes |
|---|---|---|
| `id` | int64 pk | |
| `push_id` | varchar(36), index | UUID shared by all rows of one operation, used in the blocked push URL |
| `repo_id` | int64, index with `created_unix` | |
| `ruleset_id` | int64, index | Kept after the ruleset is deleted |
| `ruleset_name`, `ruleset_owner_id` | | Snapshot. Owner 0 for repository rulesets |
| `actor_id` | int64, index | May be a system user (-2 Actions, -3 deploy key) |
| `actor_detail` | JSON | Deploy key ID and name, or task, run and workflow |
| `operation` | varchar(10) | `create`, `update`, `delete`, `merge` |
| `pull_id` | int64 | For merges |
| `ref_name` | varchar(255), index | Full ref name |
| `old_commit_id`, `new_commit_id` | varchar(64) | |
| `enforcement` | varchar(10) | Effective value at the time |
| `outcome` | varchar(15), index | See below |
| `blocked` | bool | True if this row rejected the operation |
| `bypass_basis` | JSON | List entry (type, ID, name) or request IDs |
| `results` | longtext JSON | Per rule: `type`, `passed`, `reason`, `commit`, `check`, `findings[]`, `not_scanned[]` |
| `error` | bool | Could not be evaluated. Details are only in the server log |
| `created_unix` | timestamp, index | |

**Outcome**

| Enforcement | All rules pass | Some fail, bypass actor or full approval | Some fail |
|---|---|---|---|
| `active` | `pass` | `bypassed` | `fail`, blocked |
| `evaluate` | `pass` | `evaluate-fail`, basis recorded | `evaluate-fail` |

An evaluation error counts as a failure. A bypass actor who violates nothing is recorded as `pass` with the basis.

**Finding** (inside `results`): `secret_type`, `pattern_name` (custom only), `file`, `line`, `commit`, `preview`, `identifier`. `identifier` is stored but has no field in API or template types. Scanning stops after 1,000 findings, and the evaluation says so.

**Retention**: rows older than the retention period are deleted unless `outcome` is `bypassed` or a bypass request refers to them. Deleted with the repository. There is no user-facing way to edit or delete.

## EvaluationCommit (`ruleset_evaluation_commit`)

Signer details for rulesets with `required_signatures` (FR-019).

| Field | Type |
|---|---|
| `id` | int64 pk |
| `evaluation_id` | int64, index |
| `commit_id` | varchar(64) |
| `signer_id` | int64, 0 for the instance, -1 for none |
| `key_fingerprint` | varchar(255) |
| `author_name`, `author_email`, `committer_name`, `committer_email` | varchar(255) |
| `signer_is_author` | bool |
| `reason` | varchar(50), empty if verified |

Reasons: `unsigned`, `unknown_key`, `unproven_key`, `key_expired`, `bad_signature`, `inactive_account`, `signer_mismatch`, `author_mismatch`, `unknown_origin`.

## BypassRequest (`ruleset_bypass_request`)

| Field | Type | Notes |
|---|---|---|
| `id` | int64 pk | Shown as `#N` |
| `evaluation_id` | int64, index | The blocked evaluation |
| `ruleset_id` | int64, index | |
| `ruleset_name` | varchar(255) | Snapshot |
| `repo_id` | int64, index with `ref_name`, `requester_id` | |
| `requester_id` | int64 | Real users only |
| `ref_name` | varchar(255) | |
| `reason` | text | Required. Refused if it contains a detected secret |
| `rules` | JSON | Failing rule types |
| `findings` | longtext JSON | As above, including identifiers |
| `status` | varchar(10), index | |
| `reviewer_id` | int64 | |
| `review_comment` | text | |
| `created_unix`, `decided_unix` | timestamp | |

**States**

```text
pending ──approve──▶ approved   (usable until decided_unix + 24 h)
   │────deny─────▶ denied
   └──7 days, or repository transferred──▶ expired
```

- All end states are final. Decisions use a conditional update on `pending` and an age below 7 days.
- An approval stops matching if the repository has left the organization that owns the ruleset.

## ExternalCheck (`external_check`, in `models/externalcheck`)

| Field | Type | Notes |
|---|---|---|
| `id` | int64 pk | |
| `owner_id`, `repo_id` | int64, index | Exactly one is set |
| `name` | varchar(50) | `[A-Za-z0-9._-]+`, unique per owner or repository, ignoring case |
| `url` | text | `http` or `https`, no credentials |
| `secret_encrypted` | text | `secret.EncryptSecret`, never returned |
| `created_unix`, `updated_unix` | timestamp | |

A check required by a ruleset cannot be deleted until it is removed from the ruleset. This avoids a rule that can never pass.

## ExternalCheckRun (`external_check_run`)

| Field | Type | Notes |
|---|---|---|
| `id` | int64 pk | |
| `check_id`, `repo_id`, `commit_id`, `ref_name` | | Unique together. `ref_name` is the target ref |
| `before_commit_id`, `pull_id`, `pusher_id` | | Request content |
| `state` | varchar(10) | `pending`, `success`, `failure` |
| `description`, `target_url` | text | Plain text, at most 255 characters; `http` or `https` only |
| `failure_reason` | varchar(20) | `status`, `invalid_body`, `timeout`, `unreachable`, `not_permitted`, `pending_too_long` |
| `response_status` | int | |
| `response_excerpt` | text | First 1 KB, only on invalid responses, only shown to check managers |
| `attempts` | int | At most 1 + 3 retries |
| `started_unix`, `next_unix` | timestamp | `next_unix` indexed, 0 when finished |

```text
queued ──2xx success/failure──▶ done
   ├──2xx pending──▶ poll again after 60 s, until started + 1 h ──▶ failure
   ├──timeout, connection error, 5xx, 429──▶ retry after 5, 20, 60 s ──▶ failure
   └──other response, invalid body, not permitted──▶ failure
```

A re-run resets the row to `pending`. Runs are deleted with their check or repository.

## InstanceSignedCommit (`instance_signed_commit`, in `models/asymkey`)

| Field | Type | Notes |
|---|---|---|
| `id` | int64 pk | |
| `commit_id` | varchar(64), unique | |
| `doer_id` | int64 | On whose behalf the instance signed |
| `poster_id` | int64 | PR author for merges, otherwise 0 |
| `created_unix` | timestamp | |

## Changes to existing tables

- `notification`: new source `NotificationSourceBypassRequest` and column `ruleset_bypass_request_id` (not null, default 0). `HTMLURL`, `Link`, API conversion and the notification list handle the new source.

## Lifecycle hooks

| Event | Effect | Code |
|---|---|---|
| Repository deleted | Delete all rows with its `repo_id`, and evaluation commits | `DeleteRepositoryDirectly` |
| Repository transferred | Drop team actors, reviewer teams and per-repository Evaluate rows. Expire pending requests | `transferOwnership` |
| Organization deleted | Delete its rulesets, checks and Evaluate rows | `services/org` |
| Team deleted | Remove from actors and reviewers | `DeleteTeam` |
| User deleted | Remove from actors. History shows the ghost user | `services/user/delete.go` |
| Deploy key deleted | Remove from actors | `services/asymkey/deploy_key.go` |
| Ruleset deleted | Delete Evaluate rows. Keep evaluations and requests | `services/ruleset` |

# Data Model: Rulesets & Push Protection

**Feature**: `001-rulesets-push-protection` | **Date**: 2026-12-24

All tables are new, live in `models/ruleset` and are created by migration 370. Timestamps are `timeutil.TimeStamp`. No existing table changes except one added notification source value (no schema change).

## Ruleset (`ruleset`)

| Field | Type | Notes |
|-------|------|-------|
| `id` | int64 pk | |
| `owner_id` | int64, index | organization ID for an organization ruleset, `0` for a repository ruleset |
| `repo_id` | int64, index | repository ID for a repository ruleset, `0` for an organization ruleset |
| `name` | string | |
| `lower_name` | string | unique with `owner_id`, `repo_id` |
| `target` | string | `branch` or `tag` |
| `enforcement` | string | `active`, `evaluate`, `disabled` |
| `ref_include`, `ref_exclude` | JSON `[]string` | glob patterns, `~DEFAULT_BRANCH`, `~ALL` |
| `repo_include`, `repo_exclude` | JSON `[]string` | repository name globs, `~ALL`; organization rulesets only |
| `rules` | JSON `[]Rule` | see Rule |
| `created_unix`, `updated_unix` | | |

Validation:

- Exactly one of `owner_id`, `repo_id` is set; `owner_id` must be an organization (FR-001).
- Name is required, at most 100 characters, unique per owner or repository without regard to case (FR-002).
- At most `[rulesets] MAX_RULESETS` rulesets per owner or repository (FR-008).
- New organization rulesets default to `evaluate` (FR-004).
- At least one `ref_include` entry; every pattern must compile with `modules/glob`.
- `repo_*` must be empty on repository rulesets.
- Rule types allowed for `target = tag`: `creation`, `deletion`, `non_fast_forward`, `required_signatures`, `push_protection`.

A ruleset applies to a ref of a repository when it is not disabled, the repository matches (repository ruleset of that repository, or organization ruleset of the repository's current owner whose repository patterns include and do not exclude its name), the ref kind equals `target`, and the short ref name matches an include and no exclude pattern. `~DEFAULT_BRANCH` is the repository's current default branch.

## Rule (JSON inside `ruleset.rules`)

| `type` | Parameters | Requirement |
|--------|------------|-------------|
| `creation` | none | FR-009 |
| `deletion` | none | FR-009 |
| `non_fast_forward` | none | FR-009 |
| `pull_request` | `required_approving_review_count` (0–10) | FR-010 |
| `required_status_checks` | `required_status_checks: [{context}]`, `required_external_checks: [{id}]` | FR-011 |
| `required_signatures` | none | FR-012 |
| `push_protection` | `custom_patterns: [{name, pattern}]` | FR-013, FR-014 |

Validation:

- Each type at most once per ruleset.
- `required_external_checks` IDs must belong to the same repository (repository ruleset) or the same organization (organization ruleset) (FR-025).
- `required_status_checks.context` must not start with `ruleset/`.
- At most 20 custom patterns, each at most 512 characters and compilable as a Go regular expression; names unique within the ruleset (FR-014).

## Bypass actor (`ruleset_bypass_actor`)

| Field | Type | Notes |
|-------|------|-------|
| `id` | int64 pk | |
| `ruleset_id` | int64, index | |
| `actor_type` | string | `User`, `Team`, `RepositoryRole`, `DeployKey`, `GiteaActions` |
| `actor_id` | int64 | user, team or deploy key ID; `0` for `RepositoryRole` (admin) and `GiteaActions` |

Unique on (`ruleset_id`, `actor_type`, `actor_id`).

Validation:

- `Team` only when the ruleset or its repository is owned by an organization, and the team belongs to that organization.
- `DeployKey` must exist and, for a repository ruleset, belong to that repository; for an organization ruleset, to a repository of the organization (FR-018).
- Rows are deleted with their ruleset, user, team or deploy key.

## Bypass reviewer team (`ruleset_bypass_reviewer`)

| Field | Type | Notes |
|-------|------|-------|
| `id` | int64 pk | |
| `ruleset_id` | int64, index | |
| `team_id` | int64, index | team of the owning organization |

Unique on (`ruleset_id`, `team_id`). Not offered for personal repositories. Rows are deleted with their ruleset or team.

## Evaluation (`ruleset_evaluation`)

The Rule Insights record of one change checked against one ruleset.

| Field | Type | Notes |
|-------|------|-------|
| `id` | int64 pk | |
| `repo_id` | int64, index with `created_unix` | |
| `ruleset_id` | int64, index | kept after the ruleset is deleted |
| `ruleset_name` | string | copy for display after deletion |
| `ruleset_source` | string | `organization` or `repository` |
| `enforcement` | string | `active` or `evaluate` at evaluation time |
| `actor_id` | int64, index | user ID or system user ID |
| `actor_credential` | string | `deploy-key:<id>`, `gitea-actions:<task id>` or empty |
| `ref_name` | string, index | full ref name |
| `old_commit_id`, `new_commit_id` | string | |
| `pull_request_id` | int64 | `0` unless a merge |
| `outcome` | string, index | `pass`, `fail`, `bypassed`, `evaluate-fail` |
| `bypass_actor_type`, `bypass_actor_id` | string, int64 | the bypass entry that matched |
| `bypass_request_id` | int64 | the approved request that was used |
| `details` | JSON | per rule: result, failing commit, failing check, signing accounts, skipped file count, evaluation error |
| `created_unix` | index | |

Rules:

- Written only by the evaluator. No update or delete outside the retention task (FR-034).
- `outcome` is `bypassed` when the rules would have failed and a bypass entry or approved request let the change through; `evaluate-fail` when they failed under `evaluate`.
- `details` never contains file paths, lines or previews of findings; those are in `ruleset_finding`.

## Finding (`ruleset_finding`)

| Field | Type | Notes |
|-------|------|-------|
| `id` | int64 pk | |
| `evaluation_id` | int64, index | |
| `repo_id` | int64 | |
| `secret_type` | string | built-in pattern ID or `custom:<name>` |
| `path` | string | |
| `line` | int | line in the new file |
| `commit_id` | string | |
| `preview` | string | masked |
| `fingerprint` | string, index | keyed hash of type and value |

The secret value is never a field (FR-016). Rows are readable only by the evaluation's actor, repository admins, organization owners and reviewers of the ruleset (FR-017). Deleted with their evaluation by the retention task.

## Bypass request (`ruleset_bypass_request`)

| Field | Type | Notes |
|-------|------|-------|
| `id` | int64 pk | the `#N` shown to users |
| `repo_id` | int64, index | |
| `ruleset_id` | int64, index | |
| `evaluation_id` | int64 | the rejection it refers to |
| `requester_id` | int64, index | |
| `ref_name` | string | |
| `rule_type` | string | the rule that rejected |
| `reason` | text | plain text, at most 1000 characters |
| `status` | string, index | `pending`, `approved`, `denied`, `expired` |
| `decider_id` | int64 | |
| `decision_comment` | text | plain text, at most 1000 characters |
| `decided_unix` | | |
| `valid_until_unix` | | approval time plus 24 hours |
| `created_unix`, `updated_unix` | | |

State transitions:

```text
pending ──approve──▶ approved (valid for 24 h)
pending ──deny─────▶ denied
pending ──7 days───▶ expired
```

Rules:

- Created only by the actor of a `fail` evaluation whose ruleset has at least one reviewer team, and only by a signed-in user (FR-021).
- One pending request per requester, ruleset, repository and ref; submitting again updates `evaluation_id` and `reason` in place.
- Decided once, by a member of a reviewer team other than the requester, through a conditional update on `status = pending` and the `evaluation_id` the reviewer saw (FR-022).
- An approved request applies to pushes by `requester_id` to `ref_name` of `repo_id` evaluated against `ruleset_id` before `valid_until_unix`, while the ruleset exists and is not disabled. It covers the fingerprints of the findings of `evaluation_id` when `rule_type` is `push_protection`, otherwise `rule_type` itself (FR-023).
- No update after a decision and no delete outside the retention task (FR-034).

## External check (`ruleset_external_check`)

| Field | Type | Notes |
|-------|------|-------|
| `id` | int64 pk | |
| `owner_id` | int64, index | organization ID or `0` |
| `repo_id` | int64, index | repository ID or `0` |
| `name` | string | |
| `lower_name` | string | unique with `owner_id`, `repo_id` |
| `url` | text | `http` or `https` |
| `secret_encrypted` | text | write-only (FR-030) |
| `timeout_seconds` | int | 1 to `[rulesets] EXTERNAL_CHECK_TIMEOUT` |
| `created_unix`, `updated_unix` | | |

Validation: name of letters, digits, `-`, `_` and `.`, at most 50 characters; URL host must pass the webhook egress policy when saved (FR-027). Deleting a check leaves rules that require it unsatisfied until they are edited.

## External check run (`ruleset_external_check_run`)

| Field | Type | Notes |
|-------|------|-------|
| `id` | int64 pk | |
| `check_id` | int64, index with `repo_id`, `commit_id` | |
| `repo_id` | int64 | |
| `commit_id` | string | |
| `state` | string | `pending`, `success`, `failure` |
| `reason` | string | generic: `ok`, `failure reported`, `error status`, `unreadable response`, `timeout`, `destination not allowed` |
| `response_excerpt` | text | first 1 KB, shown only to those who can manage the check (FR-029) |
| `duration_ms` | int64 | |
| `created_unix`, `updated_unix` | | |

The latest run for a check and commit decides *Require status checks*. Deleted by the retention task and with the check.

## Relationships

```text
Organization 1──* Ruleset *──1 Repository          (one of the two)
Ruleset 1──* BypassActor
Ruleset 1──* BypassReviewer *──1 Team
Ruleset 1──* Evaluation 1──* Finding
Evaluation 1──0..1 BypassRequest *──1 User (requester), 0..1 User (decider)
Organization | Repository 1──* ExternalCheck 1──* ExternalCheckRun
```

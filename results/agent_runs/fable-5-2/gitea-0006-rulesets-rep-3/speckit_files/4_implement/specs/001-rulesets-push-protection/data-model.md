# Data Model: Rulesets & Push Protection

**Date**: 2026-12-26 | **Spec**: [spec.md](spec.md) | **Research**: [research.md](research.md)

All tables are new, declared in `models/ruleset` and created by one migration in `modelmigration/v29`. Timestamps are `timeutil.TimeStamp`. Every list query orders by `id` as tiebreaker.

## Overview

```text
ruleset ──< ruleset_bypass_actor
   │    ──< ruleset_bypass_reviewer >── team
   │
   ├──< ruleset_evaluation ──< ruleset_finding
   │            │
   │            └──>  ruleset_bypass_request   (attached / accepted-through)
   │
ruleset_external_check ──< ruleset_check_run
```

## ruleset

A named policy owned by an organization or a repository.

| Field | Type | Notes |
|---|---|---|
| `id` | int64 pk | |
| `owner_id` | int64, index | organization id for organization rulesets, else 0 |
| `repo_id` | int64, index | repository id for repository rulesets, else 0 |
| `name` | string(255) | |
| `lower_name` | string(255) | unique with (`owner_id`, `repo_id`) |
| `target` | string | `branch` or `tag` |
| `enforcement` | string | `active`, `evaluate`, `disabled` |
| `repo_include`, `repo_exclude` | JSON []string | organization rulesets only |
| `ref_include`, `ref_exclude` | JSON []string | globs, `~DEFAULT_BRANCH`, `~ALL` |
| `rules` | JSON | see below |
| `creator_id` | int64 | |
| `created_unix`, `updated_unix` | timestamp | |

**Rules JSON** — a list of `{type, parameters}`:

| `type` | `parameters` | Targets |
|---|---|---|
| `deletion` | – | branch, tag |
| `non_fast_forward` | – | branch, tag (re-pointing) |
| `creation` | – | branch, tag |
| `pull_request` | `required_approving_review_count` (0–10) | branch |
| `required_status_checks` | `contexts` []string, `external_checks` []int64 (check ids) | branch |
| `required_signatures` | – | branch, tag |
| `push_protection` | `custom_patterns` [{`name`, `regex`}] (max 20) | branch, tag |

**Validation**

- Exactly one of `owner_id`, `repo_id` is non-zero. `owner_id` must be an organization.
- Name: 1–255 characters, unique (case-insensitive) per owner or repository.
- New organization rulesets default to `evaluate`; new repository rulesets default to `active` (FR-004 names organization rulesets only).
- At most one rule per type. `pull_request` and `required_status_checks` are refused when `target` is `tag`.
- Patterns: at most 50 per list, each must compile as a glob. `repo_*` lists refused on repository rulesets; an organization ruleset needs at least one `repo_include`. Every ruleset needs at least one `ref_include`.
- `custom_patterns[].regex`: compiles with Go `regexp`, at most 1024 characters, must not match the empty string.
- `contexts` entries must not start with `ruleset/`.
- `external_checks`: organization rulesets may list only checks of the same organization; repository rulesets may list checks of the repository or of its owning organization.
- Count per owner or repository ≤ `[rulesets] MAX_PER_OWNER`.

**Lifecycle**: `disabled` ⇄ `evaluate` ⇄ `active` in any direction, by a manager only. Disabling or deleting closes pending bypass requests and ends approved exceptions. Deleting removes the ruleset, its bypass actors and reviewers; evaluations keep `ruleset_name`.

## ruleset_bypass_actor

| Field | Type | Notes |
|---|---|---|
| `id` | int64 pk | |
| `ruleset_id` | int64 | unique with (`actor_type`, `actor_id`) |
| `actor_type` | string | `user`, `team`, `repository_role`, `deploy_key`, `actions` |
| `actor_id` | int64, index with `actor_type` | user id, team id, deploy key id; 0 for `repository_role` (Admin) and `actions` |

**Validation**: `team` only on organization rulesets or repository rulesets of an organization-owned repository, and the team must belong to that organization. `deploy_key` only on repository rulesets and the key (SSH key or token) must belong to that repository. `repository_role` and `actions` at most once.

**Cleanup**: rows are deleted in the existing delete paths for users, teams, deploy keys and repositories.

## ruleset_bypass_reviewer

| Field | Type | Notes |
|---|---|---|
| `id` | int64 pk | |
| `ruleset_id` | int64 | unique with `team_id` |
| `team_id` | int64, index | team of the owning organization |

Not available for rulesets of personal repositories. Deleted with the team; when the last reviewer of a ruleset is removed its pending requests are closed.

## ruleset_evaluation

The immutable record of checking one ref change against one ruleset. Basis of Rule Insights and of the blocked push page. There is no update or delete path except the fields noted and the retention task.

| Field | Type | Notes |
|---|---|---|
| `id` | int64 pk | |
| `repo_id` | int64 | index (`repo_id`, `created_unix`) |
| `ruleset_id` | int64, index | kept after the ruleset is deleted |
| `ruleset_name` | string | copied at evaluation time |
| `ruleset_source` | string | `organization` or `repository` |
| `enforcement` | string | `active` or `evaluate` at evaluation time |
| `actor_id` | int64, index | pusher user id (Actions and deploy-key system users included) |
| `actor_detail` | JSON | optional: Actions run id, deploy key id and name |
| `ref_name` | string, index with `repo_id` | full ref |
| `old_commit_id`, `new_commit_id` | string(64) | |
| `pull_request_id` | int64 | set for merges |
| `outcome` | string, index | `pass`, `fail`, `bypassed`, `evaluate_fail` |
| `bypass_actor_type`, `bypass_actor_id` | string, int64 | matching bypass entry when `bypassed` by the list |
| `bypass_request_id` | int64 | request the change was accepted through, when `bypassed` by request |
| `request_id` | int64, index | request this failed evaluation is attached to; the only field written after insert |
| `rule_results` | JSON | per rule: `type`, `result`, `reason`, failing commit, failing check name; for signatures: signer user id, key type, key id per commit (capped at 100 commits) |
| `created_unix` | timestamp, index | |

`rule_results` never contains file content, matched text, check URLs or response bodies.

## ruleset_finding

A push-protection detection belonging to one evaluation.

| Field | Type | Notes |
|---|---|---|
| `id` | int64 pk | |
| `evaluation_id` | int64, index | |
| `repo_id` | int64 | |
| `pattern_id` | string | built-in id or `custom` |
| `secret_type` | string | display name of the pattern |
| `path` | text | |
| `line` | int | line in the new file |
| `commit_id` | string(64) | |
| `masked_preview` | string | at most last 4 characters visible; none for private keys |
| `fingerprint` | string(64), index | keyed HMAC-SHA256 of the value |

There is no column for the value. At most 100 findings are stored per evaluation; the record notes when more were found.

**Visibility**: `secret_type` to every reader of the repository; all other columns only to the pusher, reviewers of the ruleset who can read the repository, and repository admins.

## ruleset_bypass_request

| Field | Type | Notes |
|---|---|---|
| `id` | int64 pk | shown as *request #N* |
| `repo_id` | int64 | index (`repo_id`, `status`) |
| `ruleset_id` | int64, index | |
| `ruleset_name` | string | |
| `requester_id` | int64 | index (`requester_id`, `ruleset_id`, `repo_id`, `ref_name`, `status`) |
| `ref_name` | string | |
| `reason` | text | plain text, ≤ 1000 characters |
| `status` | string | `pending`, `approved`, `denied`, `expired` |
| `decider_id` | int64 | |
| `decision_comment` | text | plain text, ≤ 1000 characters |
| `decided_unix` | timestamp | |
| `valid_until_unix` | timestamp | approved: `decided + 24h`; 0 when ended early |
| `approved_rule_types` | JSON []string | frozen at approval |
| `approved_fingerprints` | JSON []string | frozen at approval |
| `created_unix` | timestamp | pending requests expire 7 days after this |

**State transitions**

```text
            approve (reviewer ≠ requester)
pending ───────────────────────────────────▶ approved ──(24h, or ruleset/reviewers removed)──▶ no longer applies
   │  deny (reviewer ≠ requester)
   ├────────────────────────────────────────▶ denied
   │  7 days / ruleset deleted or disabled / last reviewer removed
   └────────────────────────────────────────▶ expired
```

- Every transition out of `pending` is one conditional update on `status = pending`; the first wins.
- Create: only by the pusher of a `fail` evaluation of an Active ruleset that has reviewers. If the requester already has a pending request for the same ruleset, repository and ref, the evaluation is attached to it and no new notification is sent.
- An approved request applies to pushes by `requester_id` to `ref_name` in `repo_id` while `now < valid_until_unix`, when the push's failed rule types ⊆ `approved_rule_types` and its fingerprints ⊆ `approved_fingerprints`.

## ruleset_external_check

| Field | Type | Notes |
|---|---|---|
| `id` | int64 pk | |
| `owner_id` | int64, index | organization checks, else 0 |
| `repo_id` | int64, index | repository checks, else 0 |
| `name` | string(100) | unique with (`owner_id`, `repo_id`), lower-cased; `[a-z0-9][a-z0-9._-]*` |
| `url` | text | absolute `http` / `https` |
| `secret_encrypted` | text | never returned |
| `timeout_seconds` | int | 0 = instance default; 1–60 |
| `created_unix`, `updated_unix` | timestamp | |

**Validation**: URL host must pass the instance outbound-request policy when saved. A repository check may not use the name of a check of its owning organization, and an organization check may not use a name already used by one of its repositories. A check referenced by a ruleset cannot be deleted until the reference is removed.

## ruleset_check_run

| Field | Type | Notes |
|---|---|---|
| `id` | int64 pk | |
| `check_id` | int64 | index (`check_id`, `repo_id`, `commit_sha`) |
| `repo_id` | int64 | |
| `commit_sha` | string(64) | |
| `ref_name` | string | |
| `pull_request_id` | int64 | 0 for pushes |
| `state` | string | `pending`, `success`, `failure` |
| `description` | string(255) | plain text from the service, or a fixed reason |
| `target_url` | text | http(s) only |
| `response_status` | int | |
| `response_excerpt` | text | ≤ 1024 bytes, failed runs only; managers only |
| `attempts` | int | |
| `duration_ms` | int64 | |
| `created_unix`, `updated_unix` | timestamp | |

The newest run per (`check_id`, `repo_id`, `commit_sha`) is authoritative for *Require status checks*. It is mirrored to a commit status with context `ruleset/<name>`.

## Changed existing table

**notification**: new column `bypass_request_id` int64 default 0, used with the new source `NotificationSourceRulesetBypassRequest`.

## Settings (not persisted in the database)

`[rulesets]`: `ENABLED`, `BUILTIN_SECRET_PATTERNS_ENABLED`, `EXTERNAL_CHECK_TIMEOUT`, `INSIGHTS_RETENTION_DAYS`, `MAX_PER_OWNER`. Cron sections `[cron.delete_old_ruleset_evaluations]` and `[cron.expire_ruleset_bypass_requests]`.

## Retention and deletion

- Evaluations, their findings and check runs older than the retention period are removed by cron, except evaluations attached to a request that is pending or still valid.
- Bypass requests are kept as long as any of their evaluations, then removed.
- Deleting a repository removes all rows with its `repo_id`.

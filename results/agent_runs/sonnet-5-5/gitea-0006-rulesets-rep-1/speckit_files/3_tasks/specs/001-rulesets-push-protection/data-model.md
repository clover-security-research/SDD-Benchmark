# Data Model: Rulesets & Push Protection

Package `models/ruleset`. Migration `343` creates all tables (`Sync` with new structs only). Unique tiebreaker `id` on all.

## Ruleset (`ruleset`)
| Field | Notes |
|-------|-------|
| id | PK |
| owner_id (index) | org or user id |
| repo_id (index, 0 for org rulesets) | repository rulesets have owner_id + repo_id |
| name | 1–100 chars, unique per (owner_id, repo_id) |
| enforcement | `active` / `evaluate` / `disabled`; org default `evaluate` (FR-005) |
| rules (text JSON) | list of typed rules, see Rule |
| created_unix, updated_unix | |

Validation: count per owner ≤ `[ruleset] MAX_PER_OWNER` (75); repo rulesets cannot reference teams; org-ruleset rows are immutable from repo scope (permission check at router/service level).

## RulesetTarget (`ruleset_target`)
ruleset_id (index), kind (`repo`/`ref`), include bool, pattern. `repo` kind only for org rulesets. Sentinels `~DEFAULT_BRANCH`, `~ALL` allowed for refs. Ref patterns apply to branches and tags (`refs/heads/`, `refs/tags/` prefix in pattern or a `ref_type` column: `branch`/`tag`).

## Rule (JSON element of `ruleset.rules`)
`type` ∈ `restrict_deletions`, `block_force_push`, `restrict_creations`, `require_pull_request` {`approvals` int ≥0}, `require_status_checks` {`contexts` []string, `external_checks` []name}, `require_verified_signatures`, `push_protection` {`custom_patterns` [] {`name`,`regex`}} (≤20 patterns, each ≤500 chars, RE2-valid).

## RulesetBypassActor (`ruleset_bypass_actor`)
ruleset_id, kind (`user`/`team`/`repo_admin_role`/`deploy_key`/`actions`), ref_id (user/team id, 0 otherwise). Team only on org rulesets.

## RulesetBypassReviewer (`ruleset_bypass_reviewer`)
ruleset_id, team_id (org rulesets) or user_id (repo rulesets, repo admins/owner). Unique per (ruleset_id, team_id, user_id).

## BypassRequest (`ruleset_bypass_request`)
id, ruleset_id (index), repo_id (index), ref_name, requester_id (index), reason (≤1000), finding_summary (masked), blocking_rule, status (`pending`/`approved`/`denied`/`expired`/`closed`), decider_id, decision_comment, created_unix, decided_unix, valid_until_unix (decided+24h for approved).
State: pending → approved | denied | expired(7d) | closed (ruleset deleted/retargeted). Transition by conditional update `WHERE id=? AND status='pending'`.

## Evaluation (`ruleset_evaluation`)
id, repo_id (index), ruleset_id (index; ruleset name snapshot), actor_id (index), actor_kind, ref_name, old_commit, new_commit, outcome (`pass`/`fail`/`bypassed`/`evaluate_fail`), bypass_request_id, details (text JSON: per-rule result, failing commit/check, signature details with signing-key owner + author + committer, findings), created_unix (index for retention).

## Finding (inside Evaluation.details; and `ruleset_blocked_push`)
type, file, line, commit, masked_match. `ruleset_blocked_push` (id, repo_id, pusher_id, evaluation_id, raw findings text, expires_unix) holds unmasked values only for the pusher page, deleted at expiry (24 h).

## ExternalCheck (`ruleset_external_check`)
id, repo_id (index), name (unique per repo), url, secret_encrypted, created_unix. Timeout is global setting. Results are `commit_status` rows with context `ruleset/<name>` (existing table), details in Evaluation.

## Relationships
Owner 1—* Ruleset 1—* Target/BypassActor/BypassReviewer; Ruleset 1—* BypassRequest, Evaluation; Repository 1—* ExternalCheck. Deleting a ruleset removes children and closes pending requests; deleting a repo/org/team/user cleans related rows via existing deletion hooks.

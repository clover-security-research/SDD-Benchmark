# Data Model: Rulesets & Push Protection

All tables in one migration. Times are unix seconds (Gitea convention, `TimeStamp`).

## ruleset
| Field | Notes |
|---|---|
| id | PK |
| owner_id | org or user id; with `repo_id` scope |
| repo_id | 0 for organization rulesets, repo id for repository rulesets |
| name | unique per (owner_id, repo_id), ≤255 |
| enforcement | `active` / `evaluate` / `disabled`; default `evaluate` |
| ref_kinds | branch, tag or both |
| ref_include / ref_exclude | JSON string lists (globs, `~DEFAULT_BRANCH`, `~ALL`) |
| repo_include / repo_exclude | JSON string lists, org rulesets only |
| rules | JSON: `{deletion, non_fast_forward, creation, pull_request{approvals}, status_checks{names[], external_check_ids[]}, signed_commits, push_protection{custom_patterns[]}}` |
| bypass_actors | JSON list: `{type: user|team|repo_admin|deploy_key|actions, id}` |
| bypass_reviewer_team_ids | JSON list (or owner for personal repos) |
| created_unix / updated_unix | |

Validation: name required; at least one ref pattern; custom patterns compile as RE2 (≤20 patterns, ≤500 chars); team actors only for org rulesets; org owner creation count ≤ `MAX_PER_OWNER`. Org ruleset enforcement is changeable only by org owners (FR-004).

## ruleset_evaluation (immutable)
id, ruleset_id, ruleset_name (snapshot), repo_id, repo_full_name (snapshot), owner_id, actor_id, actor_name, ref, old_commit, new_commit, outcome (`pass|fail|bypassed|evaluate-fail`), bypass_via (`actor:<type>`, `request:<id>`, `actions:<run id>`), details JSON (per rule: status, failing commit, failing check, signature info {key owner id, author, committer, mismatch}, findings[{type, file, line, commit, masked, fingerprint}], partially_scanned), block_token_hash, created_unix.
Indexes: (repo_id, created_unix), (owner_id, created_unix), ruleset_id, outcome.

## ruleset_bypass_request
id, ruleset_id, ruleset_name, repo_id, repo_full_name, requester_id, branch, reason, scope JSON {rules[], fingerprints[]}, masked_finding, status (`pending|approved|denied|expired|invalid`), decider_id, decision_comment, decided_unix, grant_expires_unix, expires_unix (created+7d), evaluation_id, created_unix.
State transitions: pending → approved | denied | expired (conditional update, first decision wins); approved → grant ends (time, write access lost, ruleset deleted/disabled) ; any → invalid when ruleset/repo removed or transferred out. Unique: one pending per (ruleset_id, requester_id, branch).

## ruleset_external_check
id, repo_id, name (unique per repo), url, secret (encrypted, write-only), created_by, created_unix.

## Entities not persisted
Finding (full value is re-read from git for authorized viewers), Rule, Target, Bypass actor (embedded JSON above).

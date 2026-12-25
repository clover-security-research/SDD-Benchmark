# Data Model: Rulesets & Push Protection

All tables are created by one migration in `modelmigration/v1_27`. Timestamps use `timeutil.TimeStamp`. Package: `models/ruleset`.

## ruleset
| Field | Notes |
|---|---|
| id | PK |
| owner_id | organization or user ID (always set) |
| repo_id | 0 for organization rulesets, else the repository |
| name | unique per (owner_id, repo_id); required |
| enforcement | `active`, `evaluate`, `disabled`; new org rulesets default `evaluate` (FR-005) |
| allow_repo_evaluate | org rulesets only, default false (FR-023) |
| repo_include / repo_exclude | JSON string lists of name patterns (org rulesets) |
| ref_include / ref_exclude | JSON string lists; `~DEFAULT_BRANCH`, `~ALL` tokens; branches and tags |
| rules | JSON, see Rules |
| created_unix / updated_unix | |

Validation: name 1-100 chars; at least one ref include; custom secret patterns must compile (RE2), max 20 per ruleset, 256 chars each; per-owner count ≤ `MAX_RULESETS_PER_OWNER`; repository rulesets cannot set repo targets or `allow_repo_evaluate`.

### Rules (JSON)
`restrict_deletions`, `block_force_push`, `restrict_creations` (booleans); `require_pull_request {approvals:int ≥ 0}`; `require_status_checks {contexts:[string]}` (external checks appear as `ruleset/<name>`); `require_verified_signatures` (bool); `push_protection {custom_patterns:[{name, regex}]}`.

## ruleset_bypass_actor
`id`, `ruleset_id`, `actor_type` (`user`, `team`, `repo_admin`, `deploy_key`, `actions`), `actor_id` (user/team/deploy key ID, 0 for role types). `team` only for org rulesets. Stale IDs stop matching and need no cleanup.

## ruleset_bypass_reviewer
`id`, `ruleset_id`, `team_id`. Org rulesets use org teams; repository rulesets use teams of the owning organization (personal repos have none, so no requests).

## ruleset_override
Repository-level Evaluate downgrade: `id`, `ruleset_id`, `repo_id`, `set_by_id`, `created_unix`. Unique (ruleset_id, repo_id). Removing it restores the ruleset enforcement.

## ruleset_bypass_request
| Field | Notes |
|---|---|
| id | the `#N` shown in Insights |
| ruleset_id, repo_id | |
| requester_id | |
| branch | ref name without prefix |
| reason | text |
| finding_summary | JSON: rule and redacted findings only |
| status | `pending`, `approved`, `denied`, `expired`, `inapplicable` |
| decided_by_id, comment, decided_unix | |
| expires_unix | created + 7 days while pending |
| valid_until_unix | decided + 24 h when approved |

Transitions: `pending → approved | denied | expired | inapplicable`; terminal afterwards. Decision update is `UPDATE … WHERE status='pending'` so the first decision wins. Decider must not equal requester and must be in a reviewer team. Ruleset disable/delete marks pending ones `inapplicable`.

## ruleset_evaluation
`id`, `repo_id`, `ruleset_id` (kept after deletion; `ruleset_name` copy), `actor_id`, `ref`, `old_commit`, `new_commit`, `outcome` (`pass`, `fail`, `bypassed`, `evaluate-fail`), `bypass_kind` (`actor:<type>`, `request`), `bypass_request_id`, `details` JSON, `created_unix`.
Indexes: (repo_id, created_unix), (ruleset_id), (outcome), (actor_id).
`details`: per rule `{rule, ok, commit, check, message}`; findings `{type, path, line, commit, preview}` (redacted only); signature results `{commit, author, committer, key_owner_id, verified}`; override events use outcome `pass` with `kind: override`.

## ruleset_external_check
`id`, `repo_id`, `name` (unique per repo, used as `ruleset/<name>`), `url`, `secret_encrypted` (via `modules/secret`, never returned), `created_by_id`, `created_unix`. Timeout is the instance setting.

## ruleset_blocked_push
Holds the full detected value for the blocked-push page: `id`, `token` (random, unique), `repo_id`, `pusher_id`, `findings` JSON (including full values, encrypted with `SECRET_KEY`), `created_unix`. Deleted after 24 h by cron. Readable by pusher and site admins only.

## Relationships
Ruleset 1—N bypass actors, reviewers, overrides, evaluations, requests. Repository 1—N external checks. Evaluation N—1 ruleset (soft reference). Request N—1 ruleset, requester, decider.

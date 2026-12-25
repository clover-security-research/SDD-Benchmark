# Data Model: Rulesets & Push Protection

**Feature**: [spec.md](spec.md) | **Research**: [research.md](research.md)

Table names follow the model package convention in `models/git` and `models/repo`. Field types are
logical; the implementation uses XORM tags and the migration in `modelmigration/v30`.

## Ruleset

A named set of rules with an enforcement mode. Belongs to one owner: an organization (applies to its
matching repositories) or a single repository.

| Field | Type | Notes |
| --- | --- | --- |
| id | int | primary key |
| owner_id | int | organization ID for org rulesets |
| repo_id | int, nullable | set for repository rulesets; null for org rulesets |
| name | string | unique per owner or repository |
| mode | enum | `active`, `evaluate`, `disabled`; default `evaluate` for org rulesets, `active` for repository rulesets created by an admin |
| created_by, created_unix, updated_unix | | audit fields |

**Validation**

- Exactly one of `owner_id` (org) or `repo_id` (repository) scope must describe it. A repository ruleset always has a `repo_id`.
- `name` is required, unique within its scope.
- Creation is refused when the owner already has the operator-configured maximum (default 75) (FR-041).

**State transitions**: `evaluate` ⇄ `active` ⇄ `disabled`. Repository admins cannot move an inherited
organization ruleset to `evaluate` or `disabled` for their repository (FR-007).

## Ruleset target

Pattern that selects where a ruleset applies.

| Field | Type | Notes |
| --- | --- | --- |
| id | int | |
| ruleset_id | int | |
| kind | enum | `repository` (org rulesets only), `ref` |
| pattern | string | repository name glob, or branch/tag glob; special values `default-branch` and `all-refs` |
| exclude | bool | true for exclude entries |

**Validation**: `repository` targets are only valid on organization rulesets. A ruleset needs at least one
`ref` target. Exclusions are applied after inclusions.

## Rule

One enforcement rule of a ruleset, with parameters.

| Field | Type | Notes |
| --- | --- | --- |
| id | int | |
| ruleset_id | int | |
| type | enum | `restrict_deletion`, `block_force_push`, `restrict_creation`, `require_pull_request`, `require_status_checks`, `require_verified_signatures`, `push_protection` |
| params | JSON | per type: pull request approvals count; required status check contexts; push protection custom patterns; none for the others |

**Validation**

- `require_status_checks` contexts may name a commit status or an external check as `ruleset/<name>`.
- `push_protection` custom patterns must compile. Invalid patterns are refused at save time.

## Bypass actor

Who may skip a ruleset's rules.

| Field | Type | Notes |
| --- | --- | --- |
| id | int | |
| ruleset_id | int | |
| actor_type | enum | `user`, `team` (org rulesets only), `repo_admin`, `deploy_key`, `deploy_token`, `gitea_actions` |
| actor_id | int, nullable | user, team, deploy key or deploy token ID; null for `repo_admin` and `gitea_actions` |

**Validation**: `team` is refused on repository rulesets (FR-016). `gitea_actions` matches only pushes whose
pusher is `user_model.ActionsUserID` (FR-018).

## Bypass reviewer team

Stored as `reviewer_team_id` on the ruleset (nullable, organization rulesets only). Members of that team may
approve or deny requests for the ruleset (FR-021). One team per ruleset keeps the notification and decision
rules simple; a second team is a later change if teams ask for it.

## External check

A named policy service of one repository.

| Field | Type | Notes |
| --- | --- | --- |
| id | int | |
| repo_id | int | |
| name | string | unique per repository; used in status context `ruleset/<name>` |
| url | string | HTTP or HTTPS |
| timeout_seconds | int | defaults to the operator setting (10 s) |
| secret_encrypted | string | encrypted with `modules/secret`; never returned by the API (FR-025) |
| created_by, created_unix, updated_unix | | |

**Validation**: name is a valid commit status context segment. URL must parse with an HTTP or HTTPS scheme.
Test connection does not change any commit status (FR-031).

**State**: none stored. Results live in commit statuses and Insights.

## Ruleset evaluation (Rule Insights entry)

One evaluation of one ruleset against one ref update or merge.

| Field | Type | Notes |
| --- | --- | --- |
| id | int | |
| repo_id | int | |
| ruleset_id | int | kept after ruleset deletion as a snapshot of the name in `ruleset_name` |
| ruleset_name | string | snapshot |
| actor_id | int | pusher or merger; workflow pushes record the Gitea Actions user |
| ref | string | full ref name |
| old_commit, new_commit | string | object IDs |
| outcome | enum | `pass`, `fail`, `bypassed`, `evaluate_fail` |
| bypass_request_id | int, nullable | set when outcome is `bypassed` through an approved request |
| rule_results | JSON | per-rule `{type, passed, message}` |
| skipped_files | int | binary and over-1 MB files not scanned (FR-014) |
| created_unix | | retention is 180 days (FR-035) |

**Validation**: `evaluate_fail` only when the ruleset is in `evaluate` mode. `bypassed` only when the actor is on
the bypass list or holds an approved request.

## Ruleset finding

A push-protection match inside an evaluation.

| Field | Type | Notes |
| --- | --- | --- |
| id | int | |
| evaluation_id | int | |
| secret_type | string | for example, `AWS secret access key` |
| file, line | string, int | |
| commit | string | object ID |
| masked_value | string | first 4 characters then asterisks (FR-015) |
| full_value_encrypted | string | shown only to the pusher on the blocked push page |

## Bypass request

A contributor's request for a one-off exception to a ruleset on one branch.

| Field | Type | Notes |
| --- | --- | --- |
| id | int | the request number shown in notifications |
| evaluation_id | int | the rejected push; only its pusher may file (FR-024) |
| ruleset_id | int | |
| repo_id | int | |
| branch | string | exception applies to this ref only (edge case, FR-022) |
| requester_id | int | |
| reason | text | required |
| status | enum | `pending`, `approved`, `denied`, `expired`, `closed` |
| decided_by | int, nullable | must not equal `requester_id` (FR-021) |
| decided_unix | timestamp, nullable | |
| approved_until | timestamp, nullable | `decided_unix + 24 h`; set only when approved |
| expires_unix | timestamp | `created_unix + 7 days` for pending requests (FR-023) |

**State transitions**

```text
pending ──approve──▶ approved ──(approved_until passes)──▶ (no longer applies; status stays approved)
   │
   ├──deny──────────▶ denied
   ├──7 days────────▶ expired
   └──ruleset deleted, or repo removed from targets──▶ closed
```

- The first decision is final. A later reviewer sees the recorded decision and cannot change it (spec User Story 4, scenario 6).
- A pending request is not approvable after `expires_unix`.
- An approved request grants a push to `branch` for `requester_id` while `now < approved_until`. Each push that uses it is recorded as `bypassed`.

## Relationships

- Organization → many Rulesets (owner_id). Ruleset → many Targets, Rules, Bypass actors.
- Repository → many Repository rulesets, External checks, Evaluations.
- Ruleset → many Evaluations. Evaluation → many Findings, optionally one Bypass request.
- Bypass request → one Evaluation (the rejected push) and one Ruleset.
- Organization ruleset effective set for a repository = org rulesets whose repository targets match the repository name, plus the repository's own rulesets. Resolved at evaluation time, not stored (research R3).

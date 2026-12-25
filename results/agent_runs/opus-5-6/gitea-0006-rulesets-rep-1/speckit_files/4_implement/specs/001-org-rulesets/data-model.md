# Data Model: Organization Rulesets & Push Protection

New package `models/ruleset`. Decisions referenced as R*n* are in [research.md](research.md). All tables have `id` (pk autoincr); `*_unix` columns are `timeutil.TimeStamp`.

## `ruleset`

| Field | Type | Notes |
|---|---|---|
| `owner_id` | int64, index | organization ID; 0 for repository rulesets |
| `repo_id` | int64, index | repository ID; 0 for organization rulesets |
| `name` | varchar(255) | required; unique per owner, checked on save |
| `target` | varchar(10) | `branch` \| `tag` |
| `enforcement` | varchar(10) | `active` \| `evaluate` \| `disabled` |
| `config` | JSON longtext | `Conditions`, `Rules`, `BypassActors`, `ReviewerTeamIDs` |
| `created_unix`, `updated_unix` | | |

**Config**

- `Conditions`: `RefInclude`, `RefExclude`, `RepoInclude`, `RepoExclude` (`[]string`).
- `Rules`: at most one of each type; a nil pointer means off.

| Rule | Options |
|---|---|
| `Creation`, `Deletion`, `NonFastForward` | none |
| `PullRequest` | `RequiredApprovals` (0–100, default 1), `AllowStaleApprovals` (default false) |
| `StatusChecks` | `Contexts []string`, `ExternalCheckIDs []int64` |
| `Signatures` | `SignerMustMatchAuthor` (default false) |
| `PushProtection` | `CustomPatterns []{Name, Regex}` |

- `BypassActors []`: `Type` (`user`, `team`, `repo_admin`, `deploy_key`, `actions_workflow`), `ID`, `Workflows []string`.

**Validation**

- Exactly one of `owner_id`, `repo_id` is set. Organization default enforcement is `evaluate`; the API requires repository rulesets to state it, the form preselects `active`.
- At least one ref include. Organization rulesets need at least one repository include; repository rulesets must have none.
- All globs compile. `~DEFAULT_BRANCH` only with target `branch`. `PullRequest` only with target `branch`.
- `StatusChecks` names at least one context or check. Contexts must not start with `ruleset/`. External checks must have the same owner or repository as the ruleset.
- Teams belong to the ruleset's organization; for repository rulesets, to the repository's organization. Personal repositories have no teams and no reviewers.
- `deploy_key` only for repository rulesets and only keys of that repository. Workflows are plain file names.
- Custom patterns: R10 limits.
- Count per owner or repository ≤ `MAX_RULESETS_PER_OWNER`, checked under `globallock`.

**Lifecycle**: any enforcement may change to any other. Deleting a ruleset closes its pending requests and keeps its evaluations. Deleting an organization or repository deletes its rulesets and checks; deleting a repository also deletes its evaluations, requests, check runs and signed-commit rows. Transfer removes entries for the old organization's teams from repository rulesets and closes requests against the old organization's rulesets.

## `ruleset_evaluation`

One ref change checked against one ruleset.

| Field | Type | Notes |
|---|---|---|
| `push_id` | char(36), index | random; groups rows of one batch; used in the blocked page URL |
| `repo_id` | int64, index (`repo_id`, `created_unix`) | |
| `ruleset_id` | int64, index | may refer to a deleted ruleset |
| `ruleset_name`, `ruleset_owner_id` | | snapshot |
| `enforcement` | varchar(10) | at evaluation time |
| `actor_id`, `actor_name` | int64 index, varchar | system users keep negative IDs |
| `actions_run_id`, `deploy_key_id` | int64 | 0 if not applicable |
| `ref` | varchar(255), index | full ref name |
| `old_commit_id`, `new_commit_id` | varchar(64) | |
| `pull_request_id` | int64 | 0 if none |
| `outcome` | varchar(20), index | `pass` \| `fail` \| `bypassed` \| `evaluate-fail` |
| `bypass` | JSON text | matched entry, or approved request ID |
| `details` | JSON longtext | per rule: type, passed, reason code, options hash, findings, signatures, unscanned files |
| `applied` | bool | R8 |
| `incomplete` | bool | evaluation stopped early for a bypass actor |
| `created_unix` | index | drives retention |

- **Finding** (inside `details`): type, pattern name, file, line, commit, masked preview, fingerprint. Never the value.
- **Signature** (inside `details`, one per evaluated commit): commit, signer ID and name, key fingerprint, instance-signed flag, author and committer as named on the commit, reason code.
- **Outcome**: Active + all passed → `pass`; Active + violations → `fail`, or `bypassed` if a bypass actor matched or an approval covered everything; Evaluate + violations → `evaluate-fail`. A bypass actor's row with no violations is `pass`.
- **Retention**: rows older than `INSIGHTS_RETENTION_DAYS` are deleted, except those referenced by an open request.

**Visibility** is applied by one function that turns a row into a view for a given viewer; templates and API never read `details` directly.

| Viewer | Sees |
|---|---|
| Can read code | outcome, actor, ref, rules passed/failed, signatures, request status |
| Pusher, code writers, reviewers of the ruleset who can read the code | also file, line, commit, preview, unscanned files |
| Organization members, repository admins | also repository patterns and bypass list of organization rulesets, and which entry matched |

Fingerprints are never shown to anyone.

## `ruleset_bypass_request`

| Field | Type | Notes |
|---|---|---|
| `evaluation_id` | int64, index | the rejected evaluation |
| `ruleset_id`, `repo_id` | int64, index | |
| `ref` | varchar(255) | |
| `requester_id` | int64, index | real accounts only |
| `reason` | text | required, scanned for credentials |
| `items` | JSON longtext | rules and findings covered (R9) |
| `status` | varchar(10), index | `pending` \| `approved` \| `denied` \| `expired` \| `closed` |
| `decider_id`, `decided_unix`, `comment` | | |
| `reserved_push_id`, `reserved_commit_id`, `reserved_unix`, `used_unix` | | single-use part |
| `created_unix` | | |

```text
pending ──approve──> approved ──24 h──> expired
   ├────deny───────> denied
   ├────7 days─────> expired
   └────ruleset deleted / repository transferred──> closed (also from approved)
```

- Creation requires: the evaluation is `fail`, belongs to the requester, its ruleset is still Active and has reviewer teams, the requester has write access, and no pending request exists for the same requester, ruleset, repository and ref.
- `used_unix` ends the single-use items; push protection items stay valid until 24 hours after `decided_unix`.

## `ruleset_check`

| Field | Type | Notes |
|---|---|---|
| `owner_id`, `repo_id` | int64, unique with `lower_name` | exactly one set |
| `name`, `lower_name` | varchar(50) | `[A-Za-z0-9._-]+` |
| `url` | text | http(s), no user info, passes the outbound policy |
| `secret_encrypted` | text | write-only |
| `timeout_seconds` | int | 1–60; 0 means `EXTERNAL_CHECK_TIMEOUT` |
| `created_unix`, `updated_unix` | | |

A check used by a ruleset cannot be deleted (409).

## `ruleset_check_run`

| Field | Type | Notes |
|---|---|---|
| `check_id`, `repo_id`, `commit_id`, `target_ref` | unique together | what the result is valid for |
| `payload` | JSON longtext | request body, fixed when triggered |
| `state` | varchar(10) | `pending` \| `success` \| `failure` |
| `description` (255), `target_url` | | plain text; http(s) only |
| `failure_reason` | varchar(255) | generic, public |
| `response_excerpt` | text | at most 1 KB, check managers only |
| `attempts`, `next_attempt_unix` (index), `lease_until_unix` | | scheduling |
| `started_unix`, `finished_unix` | | 24 h limit, latency metric |

Re-run resets the row to `pending`. The unique index uses `commit_id` varchar(64) and `target_ref` varchar(255) to stay within MySQL index limits.

## `ruleset_signed_commit`

`repo_id`, `commit_id` (unique together), `user_id`, `created_unix`: which account performed the action that made Gitea sign a commit (R11).

## Changes to existing tables

`notification`: add `ruleset_bypass_request_id` (int64, not null, default 0, indexed) and source `NotificationSourceRulesetBypass`.

## Migration

`modelmigration/v29/v370.go`, `AddRulesetTables`: creates the six tables and the notification column with `SyncWithOptions(IgnoreDropIndices, IgnoreConstrains)`. No data is changed.

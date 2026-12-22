# Data Model: Rulesets & Push Protection

All tables live in the new package `models/ruleset` (registered with `db.RegisterModel` in `init()`), created by migration 370 (`modelmigration/v29/v370.go`). Timestamps are `timeutil.TimeStamp` with `created`/`updated` tags. IDs are `int64 pk autoincr`. Column types avoid `TEXT` in struct conditions (MSSQL restriction): filterable fields are `VARCHAR` or integers.

## Ruleset (`ruleset`)

| Field | Type | Notes |
|---|---|---|
| ID | int64 | PK |
| OwnerID | int64 INDEX | Organization ID for org rulesets; repository owner ID for repo rulesets |
| RepoID | int64 INDEX | 0 = organization ruleset; otherwise repository ruleset |
| Name | VARCHAR(100) NOT NULL | Unique per `(owner_id, repo_id)` (`UQE`, case-insensitive check in service) |
| Target | VARCHAR(10) NOT NULL | `branch` or `tag` |
| Enforcement | VARCHAR(10) NOT NULL | `active`, `evaluate`, `disabled`; org default `evaluate` (FR-004), repo default `active` |
| Conditions | JSON TEXT | `RulesetConditions` (below) |
| Rules | JSON TEXT | `[]Rule` (below) |
| CreatorID | int64 | |
| UpdaterID | int64 | |
| CreatedUnix / UpdatedUnix | TimeStamp | |

**RulesetConditions** (JSON)
- `RefName { Include []string; Exclude []string }`: full ref patterns (`refs/heads/…` for branch target, `refs/tags/…` for tag target), or `~DEFAULT_BRANCH` (branch target only), `~ALL`. At least one include required.
- `RepositoryName { Include []string; Exclude []string }`: org rulesets only; required non-empty include; patterns are globs on repository name, case-insensitive. Must be absent on repo rulesets.

**Rule** (JSON element) — `Type` plus type-specific `Parameters`; each type at most once:

| Type | Parameters | Applies to |
|---|---|---|
| `deletion` | — | ref deletions |
| `creation` | — | ref creations |
| `non_fast_forward` | — | non-fast-forward updates |
| `pull_request` | `RequiredApprovingReviewCount int` (0–10) | branch target only |
| `required_status_checks` | `Contexts []string`, `ExternalCheckIDs []int64` | branch target only; merges only |
| `required_signatures` | — | every new commit |
| `push_protection` | `CustomPatterns []{Name string; Pattern string}` (≤ 20, pattern ≤ 1024 chars, valid RE2, must not match `""`) | every new commit |

**Validation**
- Name 1–100 chars, no leading/trailing whitespace.
- Count of rulesets for the same `(owner_id, repo_id)` scope ≤ `setting.Rulesets.MaxRulesetsPerOwner` on create.
- `ExternalCheckIDs` of an org ruleset must reference org-level checks of the same org; of a repo ruleset, checks of that repo or of its owner org (FR-025).
- Patterns compiled with `modules/glob`; invalid patterns refused with the error.

**State transitions**: `enforcement` moves freely between `active`/`evaluate`/`disabled` by users allowed to edit that ruleset (org owners for org rulesets; repo admins for repo rulesets). Repo admins can never write org rulesets (FR-005).

**Relationships**: 1–N `RulesetBypassActor`, 1–N `RulesetBypassReviewer`, 1–N `RulesetBypassRequest`, 1–N `RulesetEvaluation` (by ID, kept after deletion with name snapshot). Deleting a ruleset deletes its actors, reviewers and pending requests (marked `expired`), keeps evaluations.

## RulesetBypassActor (`ruleset_bypass_actor`)

| Field | Type | Notes |
|---|---|---|
| ID | int64 | PK |
| RulesetID | int64 INDEX | |
| ActorType | VARCHAR(20) | `user`, `team`, `repo_admin`, `deploy_key`, `actions` |
| ActorID | int64 INDEX | user/team/deploy-key ID; 0 for `repo_admin` and `actions` |

Unique `(ruleset_id, actor_type, actor_id)`. Validation: `team` only on org rulesets and must belong to that org; `deploy_key` only on repo rulesets and must belong to that repo; `user` must exist and be a real user (not an org). Removed when the referenced user, team or deploy key is deleted.

## RulesetBypassReviewer (`ruleset_bypass_reviewer`)

| Field | Type | Notes |
|---|---|---|
| ID | int64 | PK |
| RulesetID | int64 INDEX | |
| TeamID | int64 INDEX | Team of the organization owning the ruleset/repository |

Unique `(ruleset_id, team_id)`. Not allowed when the owner is a user (personal repository). Removed when the team is deleted.

## RulesetBypassRequest (`ruleset_bypass_request`)

| Field | Type | Notes |
|---|---|---|
| ID | int64 | PK; shown as `#N` |
| RepoID | int64 INDEX | |
| RulesetID | int64 INDEX | |
| RuleSuiteID | int64 | The blocked push that caused the request |
| RefName | VARCHAR(255) | Full ref name |
| RequesterID | int64 INDEX | |
| Reason | VARCHAR(1000) | Required, non-empty |
| CoveredRules | JSON TEXT | `[]string` rule types that failed |
| CoveredFindings | JSON TEXT | `[]{Fingerprint, PatternID, Redacted, Path, Line, CommitSHA}` (redacted only) |
| Status | VARCHAR(10) INDEX | `pending`, `approved`, `denied`, `expired` |
| DeciderID | int64 | |
| DecisionComment | VARCHAR(1000) | |
| DecidedUnix | TimeStamp | |
| ExpiresUnix | TimeStamp INDEX | `created + 7d` for pending; `decided + 24h` once approved |
| CreatedUnix | TimeStamp | |

Index `(repo_id, ruleset_id, ref_name, requester_id, status)` for the hook lookup.

**State machine**

```text
pending ──approve (reviewer ≠ requester, before ExpiresUnix)──▶ approved ──(ExpiresUnix passes)──▶ unusable (status stays approved)
pending ──deny──────────────────────────────────────────────▶ denied
pending ──ExpiresUnix passes (cron or lazy check)───────────▶ expired
```

Transitions out of `pending` use a conditional `UPDATE … WHERE status = 'pending' AND expires_unix > now`; zero affected rows means "already decided or expired". An approval is usable only by `RequesterID`, on `RepoID` + `RefName`, while `now < ExpiresUnix`, and only for the violations in `CoveredRules`/`CoveredFindings` (FR-022).

## RulesetRuleSuite (`ruleset_rule_suite`)

One per ref update evaluated against at least one Active or Evaluate ruleset.

| Field | Type | Notes |
|---|---|---|
| ID | int64 | PK; blocked push page ID |
| RepoID | int64 | |
| OwnerID | int64 INDEX | For org Insights |
| DoerID | int64 INDEX | Pusher/merger; system user IDs for Actions (−2) and deploy keys (−3) |
| DoerExtra | VARCHAR(50) | e.g. deploy key ID or Actions task ID, for display |
| RefName | VARCHAR(255) INDEX | |
| BeforeSHA / AfterSHA | VARCHAR(64) | |
| Source | VARCHAR(10) | `push`, `merge`, `web` |
| Result | VARCHAR(15) | `pass`, `fail`, `bypassed` (overall; `fail` if any Active ruleset failed) |
| CreatedUnix | TimeStamp | |

Index `(repo_id, created_unix)`.

## RulesetEvaluation (`ruleset_evaluation`)

| Field | Type | Notes |
|---|---|---|
| ID | int64 | PK |
| RuleSuiteID | int64 INDEX | |
| RepoID | int64 | Denormalized for filters |
| OwnerID | int64 | Denormalized for org filters |
| RulesetID | int64 INDEX | |
| RulesetName | VARCHAR(100) | Snapshot |
| RulesetOwnerType | VARCHAR(10) | `org` or `repo` |
| Enforcement | VARCHAR(10) | At evaluation time |
| Outcome | VARCHAR(15) INDEX | `pass`, `fail`, `bypassed`, `evaluate_fail` |
| BypassActorType / BypassActorID | VARCHAR(20) / int64 | When bypassed by an actor |
| BypassRequestID | int64 | When bypassed by an approved request |
| Details | JSON TEXT | `EvaluationDetails` below |
| CreatedUnix | TimeStamp | |

Indexes `(repo_id, created_unix)`, `(owner_id, created_unix)`.

**EvaluationDetails** (JSON)
- `Rules []{Type, Result (pass|fail|skipped), Message, FailingCommit, FailingChecks []string}`
- `Findings []Finding` (push protection)
- `Signers []{CommitSHA, SignerUserID, KeyFingerprint, AuthorName, AuthorEmail, CommitterName, CommitterEmail, IsInstanceKey}`
- `SkippedFiles []{CommitSHA, Path, Reason (binary|too_large)}`

**Finding**: `PatternID`, `PatternName`, `Path`, `Line`, `CommitSHA`, `Redacted`, `Fingerprint`. Never the full value (FR-014). Visibility rules in contracts/web-ui.md.

Retention: suites and their evaluations with `created_unix < now − INSIGHTS_RETENTION` are deleted by cron `cleanup_ruleset_insights`, in batches by ID.

## RulesetExternalCheck (`ruleset_external_check`)

| Field | Type | Notes |
|---|---|---|
| ID | int64 | PK |
| OwnerID | int64 INDEX | Org ID for org checks; repo owner ID for repo checks |
| RepoID | int64 INDEX | 0 = organization-level check |
| Name | VARCHAR(50) | Unique per `(owner_id, repo_id)`; `[A-Za-z0-9._-]+`; status context `ruleset/<name>` |
| URL | VARCHAR(2048) | http/https only; passes the egress policy on save |
| SecretEncrypted | TEXT | `secret.EncryptSecret(setting.SecretKey, …)`; never returned |
| TimeoutSeconds | int | 1 … `EXTERNAL_CHECK_TIMEOUT` (default) |
| CreatorID | int64 | |
| CreatedUnix / UpdatedUnix | TimeStamp | |

Removing a check also removes its ID from every ruleset's `required_status_checks.ExternalCheckIDs` in the same transaction.

## RulesetCheckResult (`ruleset_check_result`)

| Field | Type | Notes |
|---|---|---|
| ID | int64 | PK |
| CheckID | int64 | |
| RepoID | int64 | |
| CommitSHA | VARCHAR(64) | |
| State | VARCHAR(10) | `pending`, `success`, `failure` |
| Description | VARCHAR(255) | From the response (shown to readers) |
| TargetURL | VARCHAR(2048) | From the response |
| HTTPStatus | int | 0 on transport error |
| FailureDetails | TEXT | First 1 KB of the response or the error, admins only |
| Attempts | int | |
| UpdatedUnix | TimeStamp | |

Unique `(check_id, repo_id, commit_sha)`; upserted per dispatch. Merge gating reads `State` here, never commit statuses. Deleted with the same retention as Insights.

## Changes to existing models

- `models/activities/notification.go`: new `NotificationSourceBypassRequest` (no schema change; uses `RepoID`).
- `models/audit/action.go`: new actions (see research R15).
- No changes to `protected_branch`, `commit_status` or `notification` schemas.

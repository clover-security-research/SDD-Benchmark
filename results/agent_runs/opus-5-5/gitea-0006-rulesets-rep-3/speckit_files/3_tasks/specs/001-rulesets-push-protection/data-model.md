# Data Model: Rulesets & Push Protection

**Feature**: `001-rulesets-push-protection` | **Date**: 2026-12-12 | **Plan**: [plan.md](plan.md) | **Research**: [research.md](research.md)

All tables are new except `notification`, which gets one column. Models live in the new package `models/ruleset` (`db.RegisterModel` in `init()`) and are created by migration 370 (`modelmigration/v29/v370.go`, "Add ruleset tables"). The migration declares every index the models declare (`docs/guidelines-backend.md`: `SyncAllTables` drops undeclared indexes). JSON columns use `xorm:"JSON LONGTEXT"` like `ProtectedBranch.Config`. Timestamps are `timeutil.TimeStamp`.

## Ruleset (`ruleset`)

A named policy owned by an organization (applies to many repositories) or by a repository.

| Field | Type | Notes |
|---|---|---|
| `ID` | int64 pk autoincr | |
| `OwnerID` | int64 NOT NULL, index | Org ID for org rulesets; repository owner ID for repo rulesets |
| `RepoID` | int64 NOT NULL DEFAULT 0, index | `0` = organization ruleset |
| `Name` | VARCHAR(255) NOT NULL | Unique per (`OwnerID`, `RepoID`), case-insensitive (store `LowerName`) |
| `LowerName` | VARCHAR(255) NOT NULL | unique index `(owner_id, repo_id, lower_name)` |
| `Enforcement` | SMALLINT NOT NULL | `1` Active, `2` Evaluate, `3` Disabled. Default on create: Evaluate (FR-007) |
| `Conditions` | JSON | `RulesetConditions`, below |
| `Rules` | JSON | `[]RulesetRule`, below |
| `BypassActors` | JSON | `[]BypassActor`, below |
| `ReviewerTeamIDs` | JSON | `[]int64`; empty for personal repositories (admins review) |
| `CreatorID` | int64 | |
| `CreatedUnix` / `UpdatedUnix` | created / updated | |

### Ruleset validation

- `Name`: 1–100 characters, no control characters, unique per owner scope.
- At least one ref include pattern.
- `RepositoryName` conditions are only allowed when `RepoID == 0`.
- Each rule type appears at most once.
- Bypass actor kinds: `team` only for org-owned rulesets; `deploy_key` only for repo rulesets, and the key must belong to that repository.
- Creating a ruleset when `count(OwnerID) >= setting.Ruleset.MaxRulesetsPerOwner` returns `ErrRulesetLimitReached{Limit}` (FR-010). Org and repo rulesets owned by the same owner both count.
- Custom secret patterns must compile with Go `regexp` (≤ 20 patterns, ≤ 512 characters each) → `ErrInvalidSecretPattern{Pattern, Err}`.

### RulesetConditions (JSON)

```go
type RulesetConditions struct {
    RefName        PatternCondition  `json:"ref_name"`                  // full refs, "~DEFAULT_BRANCH", "~ALL"
    RepositoryName *PatternCondition `json:"repository_name,omitempty"` // org rulesets only
}
type PatternCondition struct {
    Include []string `json:"include"`
    Exclude []string `json:"exclude"` // exclude wins
}
```

Matching: ref patterns use `modules/glob` with separator `/`, case-sensitive. `~DEFAULT_BRANCH` → `refs/heads/` + `repo.DefaultBranch` at evaluation time. `~ALL` → every `refs/heads/*` and `refs/tags/*`. Repository names use `modules/glob` and are lower-cased. A nil `RepositoryName` on an org ruleset means all repositories. Compiled globs are cached on the struct (`xorm:"-"`), as in `ProtectedBranch.loadGlob`.

### RulesetRule (JSON)

```go
type RulesetRule struct {
    Type       RuleType        `json:"type"`
    Parameters *RuleParameters `json:"parameters,omitempty"`
}
```

| `RuleType` | Applies to | Parameters |
|---|---|---|
| `deletion` | branches, tags | none |
| `non_fast_forward` | branches, tags | none |
| `creation` | branches, tags | none |
| `pull_request` | branches only (ignored for tags) | `required_approving_review_count` (0–10) |
| `required_status_checks` | branches, tags | `required_status_checks []string` (exact contexts), `external_checks []string` (check names, each becomes context `ruleset/<name>`) |
| `required_signatures` | branches, tags | none |
| `push_protection` | branches, tags | `custom_patterns [{name, pattern}]` |

When a rule does not apply to a ref kind, it is skipped and does not count as a failure (edge case).

### BypassActor (JSON)

```go
type BypassActor struct {
    Kind BypassActorKind `json:"actor_type"` // "user" | "team" | "repository_role" | "deploy_key" | "gitea_actions"
    ID   int64           `json:"actor_id"`   // user/team/deploy_key ID; 0 for gitea_actions; role ID for repository_role (only 1 = admin)
}
```

Dangling references (deleted user, team or key) are ignored at match time and shown as "deleted" in the editor.

## RulesetEvaluation (`ruleset_evaluation`)

One push or merge evaluated against one ruleset. The blocked push page renders one failed evaluation.

| Field | Type | Notes |
|---|---|---|
| `ID` | int64 pk | Shown as the evaluation number |
| `RepoID` | int64 NOT NULL | index `(repo_id, created_unix)` |
| `OwnerID` | int64 NOT NULL | Repository owner at evaluation time; index `(owner_id, created_unix)` for the org view |
| `RulesetID` | int64 NOT NULL, index | |
| `RulesetName` | VARCHAR(255) | Snapshot, so records stay readable after rename or delete |
| `RulesetOwnerScope` | SMALLINT | `1` organization, `2` repository |
| `DoerID` | int64, index | Real user ID or a system user ID (`-2` Actions, `-3` deploy key) |
| `DoerName` | VARCHAR(255) | Snapshot (e.g. `gitea-actions`, deploy key name) |
| `RefName` | VARCHAR(255) NOT NULL, index | Full ref |
| `OldCommitID` / `NewCommitID` | VARCHAR(64) | Empty or zero ID for create or delete |
| `Source` | SMALLINT | `1` push, `2` pull request merge, `3` web/API branch or tag operation |
| `PullRequestID` | int64 | For merges |
| `Outcome` | SMALLINT NOT NULL, index | `1` pass, `2` fail, `3` bypassed, `4` evaluate-fail |
| `BypassActor` | JSON nullable | Matched `BypassActor`, for *bypassed by …* |
| `BypassRequestID` | int64 | When an approved request allowed it (*bypassed (request #N)*) |
| `Details` | JSON | `EvaluationDetails`, below |
| `CreatedUnix` | created, index | |

```go
type EvaluationDetails struct {
    Rules      []RuleResult         `json:"rules"`
    Signatures []CommitSignatureRec `json:"signatures,omitempty"` // FR-015
}
type RuleResult struct {
    Type          RuleType      `json:"type"`
    Passed        bool          `json:"passed"`
    Message       string        `json:"message,omitempty"`        // e.g. "direct pushes are not allowed"
    FailingCommit string        `json:"failing_commit,omitempty"`
    FailingChecks []CheckResult `json:"failing_checks,omitempty"` // context, state, description (≤ 1 KB for external checks)
    Findings      []Finding     `json:"findings,omitempty"`
}
type Finding struct {
    PatternID   string `json:"pattern_id"`  // built-in ID or "custom:<name>"
    TypeName    string `json:"type_name"`   // "AWS secret access key"
    Path        string `json:"path"`
    Line        int    `json:"line"`
    CommitID    string `json:"commit_id"`
    Preview     string `json:"preview"`     // ≤ 4 leading chars + "…" (FR-019)
    Length      int    `json:"length"`
    Fingerprint string `json:"fingerprint"` // HMAC; internal, never serialized to API/UI (research R6)
}
type CommitSignatureRec struct {
    CommitID       string `json:"commit_id"`
    SignerUserID   int64  `json:"signer_user_id,omitempty"`
    SignerName     string `json:"signer_name,omitempty"`
    InstanceKey    bool   `json:"instance_key,omitempty"`
    AuthorEmail    string `json:"author_email"`
    CommitterEmail string `json:"committer_email"`
    Result         string `json:"result"` // verified | unsigned | unknown_key | unverified_key | unrelated_account
}
```

Outcome rules:
- Every rule passes → `pass`.
- A matching bypass actor → `bypassed`. Rules are not evaluated, except that signature attribution is still recorded when the rule exists.
- Failures that are fully covered by a valid approved request → `bypassed` with `BypassRequestID`.
- Remaining failures → `fail` when Active, `evaluate-fail` when Evaluate.

Retention: rows older than `[cron.cleanup_ruleset_insights] OLDER_THAN` (default 180 days) are deleted.

## RulesetBypassRequest (`ruleset_bypass_request`)

| Field | Type | Notes |
|---|---|---|
| `ID` | int64 pk | Request number `#N` |
| `RepoID` | int64 NOT NULL | index `(repo_id, status, created_unix)` |
| `OwnerID` | int64 NOT NULL | index for the org view |
| `RulesetID` | int64 NOT NULL | |
| `EvaluationID` | int64 NOT NULL | The rejected evaluation |
| `RequesterID` | int64 NOT NULL | index `(requester_id, ruleset_id, ref_name, status)` |
| `RefName` | VARCHAR(255) NOT NULL | |
| `Reason` | TEXT NOT NULL | 1–1000 characters |
| `Status` | SMALLINT NOT NULL | `1` pending, `2` approved, `3` denied, `4` expired |
| `DeciderID` | int64 | |
| `DecisionComment` | TEXT | optional |
| `ApprovedRules` | JSON `[]RuleType` | Rule types that failed in the evaluation |
| `ApprovedFingerprints` | JSON `[]string` | Fingerprints of the evaluation's findings |
| `CreatedUnix` | created | |
| `DecidedUnix` | TimeStamp | |

### State transitions

```text
            approve (reviewer ≠ requester, < 7 days)
pending ──────────────────────────────────────────► approved ──(decided + 24h)──► (window closed; still "approved" for history)
   │ deny (reviewer ≠ requester, < 7 days)
   ├─────────────────────────────────────────────► denied
   │ created + 7 days without decision
   └─────────────────────────────────────────────► expired   (derived on read; persisted by cron)
```

- The transition from pending uses a conditional `UPDATE … WHERE status = 1 AND created_unix > now - 7d AND requester_id <> :decider`. Zero affected rows → `ErrBypassRequestNotPending` (already decided or expired) or `ErrBypassRequestSelfDecision`.
- Creation: the requester must equal `evaluation.DoerID`, the outcome must be `fail`, and the ruleset must have reviewers (or be in a personal repository). An existing pending (requester, ruleset, ref) request is returned instead, without a new notification (under a global lock).
- Use: a push by `RequesterID` to `RefName` that `RulesetID` evaluates within 24h of `DecidedUnix` (status approved) drops failures of rule types in `ApprovedRules`. For `push_protection`, only findings whose fingerprint is in `ApprovedFingerprints` are dropped. The newest valid approved request is used.

## RepoExternalCheck (`repo_external_check`)

| Field | Type | Notes |
|---|---|---|
| `ID` | int64 pk | |
| `RepoID` | int64 NOT NULL | unique `(repo_id, lower_name)` |
| `Name` | VARCHAR(100) NOT NULL | `[A-Za-z0-9._-]+`; context = `ruleset/<name>` |
| `LowerName` | VARCHAR(100) NOT NULL | |
| `URL` | TEXT NOT NULL | http(s) only; host checked against the egress policy on save |
| `SecretEncrypted` | TEXT NOT NULL | `secret.EncryptSecret(setting.SecretKey, …)`; never returned |
| `CreatorID` | int64 | |
| `CreatedUnix` / `UpdatedUnix` | | |

Removing a check leaves existing `ruleset/<name>` statuses in place. Rulesets that still require it treat it as not satisfied (FR-037).

## Notification (existing `notification`, changed)

- New source `NotificationSourceRulesetBypassRequest = 5`.
- New column `RulesetBypassRequestID int64 NOT NULL DEFAULT 0`.
- Rows are created for reviewers on request creation (FR-025) and for the requester on decision (FR-028). `IssueID` stays `0`.

## System user (existing `models/user/user_system.go`, extended)

- `RulesetUserID = -6`, name `gitea-rulesets`. `NewRulesetUser()` is the creator of `ruleset/<name>` commit statuses. It is not persisted, like `ActionsUserID`.

## Relationships

```text
User/Org 1─* Ruleset (OwnerID) ── RepoID=0 → org ruleset; else Repository 1─* Ruleset
Ruleset  1─* RulesetEvaluation (RulesetID; snapshot name, survives delete)
RulesetEvaluation 1─0..1 RulesetBypassRequest (EvaluationID)
Ruleset  1─* RulesetBypassRequest
Repository 1─* RepoExternalCheck ── referenced by name from RulesetRule.Parameters.ExternalChecks
Team *─* Ruleset (BypassActors / ReviewerTeamIDs, JSON IDs)
RulesetBypassRequest 1─* Notification (RulesetBypassRequestID)
```

## Deletion cascades

| Deleted | Effect |
|---|---|
| Repository | Delete its repo rulesets, evaluations, bypass requests and external checks (add to `services/repository/delete.go` bean list) |
| Organization or user | Delete owned rulesets (add to the org/user deletion bean lists). Evaluations go with their repositories |
| Ruleset | Pending requests become denied with the comment "ruleset deleted". Evaluations stay until retention |
| Team | Ignored at match time. Org owners can still decide requests |
| Repository transferred | Org rulesets of the old owner stop applying on the next push. Repo rulesets move with the repository, and their `OwnerID` is updated in the transfer transaction |

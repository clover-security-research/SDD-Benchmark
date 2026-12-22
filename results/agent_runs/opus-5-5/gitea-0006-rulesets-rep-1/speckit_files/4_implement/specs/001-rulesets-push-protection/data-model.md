# Data Model: Rulesets & Push Protection

**Feature**: `001-rulesets-push-protection` | **Plan**: [plan.md](plan.md) | **Research**: [research.md](research.md)

All new models live in `models/ruleset/` (package `ruleset`, imported as `ruleset_model`), are registered
with `db.RegisterModel` and created by migration `modelmigration/v29/v370.go` (`AddRulesetTables`).
JSON columns use `xorm:"TEXT JSON"`. Timestamps are `timeutil.TimeStamp`.

## Entity overview

```text
Organization (user) 1─* Ruleset (repo_id = 0)          Repository 1─* Ruleset (repo_id > 0)
Organization 1─* ExternalCheck (repo_id = 0)           Repository 1─* ExternalCheck (repo_id > 0)
Ruleset 1─* Evaluation ─* (push_uuid groups one hook call)
Ruleset 1─* BypassRequest *─1 Evaluation (the rejected one)   BypassRequest 1─* Evaluation (bypassed by it)
Team *─* Ruleset (bypass actors, reviewer teams; by ID inside JSON)
Notification *─1 BypassRequest (ruleset_bypass_request_id)
```

## Ruleset — table `ruleset`

| Field | Type | Notes |
|---|---|---|
| ID | int64 pk autoincr | |
| OwnerID | int64 INDEX NOT NULL | organization ID for org rulesets; repository owner ID for repo rulesets |
| RepoID | int64 INDEX NOT NULL DEFAULT 0 | 0 = organization ruleset |
| Name | VARCHAR(100) NOT NULL | unique per (OwnerID, RepoID) — `UNIQUE(owner_repo_name)` |
| Enforcement | SMALLINT NOT NULL | `0 disabled`, `1 active`, `2 evaluate` |
| Conditions | TEXT JSON | `RulesetConditions` below |
| Rules | TEXT JSON | `[]Rule` below |
| BypassActors | TEXT JSON | `[]BypassActor` below |
| ReviewerTeamIDs | TEXT JSON | `[]int64` bypass reviewer teams |
| CreatorID | int64 NOT NULL | |
| UpdaterID | int64 NOT NULL | last editor |
| CreatedUnix / UpdatedUnix | created / updated INDEX | |

```go
type RefConditions struct {
	Include []string `json:"include"` // full ref globs ("refs/heads/release/*", "refs/tags/v*") or "~DEFAULT_BRANCH", "~ALL"
	Exclude []string `json:"exclude"`
}
type RepoNameConditions struct {
	Include []string `json:"include"` // repository name globs, "~ALL"
	Exclude []string `json:"exclude"`
}
type RulesetConditions struct {
	RefName        RefConditions       `json:"ref_name"`
	RepositoryName *RepoNameConditions `json:"repository_name,omitempty"` // org rulesets only (required there)
}

type RuleType string // "deletion" | "non_fast_forward" | "creation" | "pull_request" | "required_status_checks" | "required_signatures" | "push_protection"
type Rule struct {
	Type       RuleType        `json:"type"`
	Parameters *RuleParameters `json:"parameters,omitempty"`
}
type RuleParameters struct {
	RequiredApprovingReviewCount int             `json:"required_approving_review_count,omitempty"` // pull_request, 0..10
	RequiredStatusChecks         []string        `json:"required_status_checks,omitempty"`          // contexts, globs allowed; "ruleset/<name>" = external check
	CustomPatterns               []SecretPattern `json:"custom_patterns,omitempty"`                 // push_protection
}
type SecretPattern struct {
	Name    string `json:"name"`    // shown as the secret type
	Pattern string `json:"pattern"` // Go RE2 syntax
}

type BypassActorType string // "User" | "Team" | "RepositoryRole" | "DeployKey" | "GiteaActions"
type BypassActor struct {
	ActorType BypassActorType `json:"actor_type"`
	ActorID   int64           `json:"actor_id,omitempty"` // user/team/deploy key ID; RepositoryRole: 1 = admin; GiteaActions: 0
}
```

**Validation** (service layer, same for UI and API):

- Name: 1–100 chars, trimmed, unique per owner+repo.
- Count per owner (org or repo) ≤ `setting.Rulesets.MaxRulesetsPerOwner` (default 75) on create.
- `ref_name.include` non-empty; every glob compiles with `modules/glob` (separator `/`); patterns must
  start with `refs/heads/` or `refs/tags/` unless one of the `~` tokens.
- `repository_name` required for org rulesets, forbidden for repo rulesets; globs compile.
- Rules: no duplicate types; `pull_request` count 0–10; `required_status_checks` 1–50 non-empty
  contexts; for org rulesets every `ruleset/<name>` context must name an existing **organization**
  external check; for repo rulesets it must name an existing repo or owner-org check;
  `push_protection` ≤ 20 custom patterns, each compiles, ≤ 512 chars, does not match `""`.
- Bypass actors: `Team` only for organization-owned scopes and only teams of that organization;
  `DeployKey` only on repo rulesets and only keys with `RepoID == ruleset.RepoID`; `RepositoryRole`
  only `1`; `User` must exist and not be an organization; no duplicates.
- Reviewer teams: same team rule as bypass `Team`; empty for personal repositories.
- New org ruleset without explicit enforcement → `evaluate` (FR-004); new repo ruleset → `active`
  (spec only mandates the org default; GitHub's default for both is UI-chosen — repo admins asked for
  enforcement explicitly).

**Matching (`ruleset.Matches(repo, refName) bool`)**:
repo name (org only, case-insensitive) matches some include and no exclude; ref matches some include and
no exclude, where `~ALL` = every `refs/heads/*` and `refs/tags/*` ref, `~DEFAULT_BRANCH` =
`refs/heads/<repo.DefaultBranch>` evaluated at push time. Rule types `pull_request` and
`required_status_checks` are skipped for `refs/tags/*` refs.

**Deletion cascade**: deleted with their repository (repo deletion bean list) or organization; team or
user deletion leaves IDs in JSON that are ignored at match time (no cascade, R7).

## Evaluation — table `ruleset_evaluation`

| Field | Type | Notes |
|---|---|---|
| ID | int64 pk autoincr | |
| PushUUID | VARCHAR(36) INDEX NOT NULL | groups all evaluations of one hook call / ref change; blocked push page key |
| OwnerID | int64 INDEX NOT NULL | repository owner (org Insights filter) |
| RepoID | int64 INDEX NOT NULL | |
| RulesetID | int64 INDEX NOT NULL | |
| RulesetName | VARCHAR(100) | snapshot, ruleset may be renamed/deleted later |
| RulesetSource | SMALLINT | `1 repository`, `2 organization` |
| Enforcement | SMALLINT | snapshot at evaluation |
| DoerID | int64 INDEX | real user ID, or system user ID (`-2` Actions, `-3` deploy key) |
| DoerName | VARCHAR(255) | display snapshot ("Gitea Actions", deploy key name, user name) |
| RefName | VARCHAR(255) INDEX | full ref name |
| OldCommitID / NewCommitID | VARCHAR(64) | empty-object ID for creation/deletion |
| PullRequestID | int64 | merges |
| Outcome | SMALLINT INDEX | `1 pass`, `2 fail`, `3 bypassed`, `4 evaluate_fail` |
| BypassActorType | VARCHAR(20) | set when bypassed by an actor |
| BypassRequestID | int64 INDEX | set when bypassed by request |
| Details | TEXT JSON | `EvaluationDetails` |
| CreatedUnix | created INDEX | retention + ordering |

```go
type EvaluationDetails struct {
	Rules []RuleResult `json:"rules"`
}
type RuleResult struct {
	Type     RuleType          `json:"type"`
	Passed   bool              `json:"passed"`
	Message  string            `json:"message,omitempty"`  // e.g. "1 of 2 required approvals", "push too large to evaluate"
	Commits  []CommitResult    `json:"commits,omitempty"`  // required_signatures: every new commit
	Checks   []CheckResult     `json:"checks,omitempty"`   // required_status_checks
	Findings []SecretFinding   `json:"findings,omitempty"` // push_protection
}
type CommitResult struct {
	CommitID, AuthorName, AuthorEmail, CommitterName, CommitterEmail string
	SignerID int64; SignerName string // SignerName "instance key" for Gitea-signed commits
	Passed bool; Reason string
}
type CheckResult struct{ Context, State, Description string }
type SecretFinding struct {
	PatternID, PatternName, Path string; Line int; CommitID, Redacted, Fingerprint string
}
```

**Rules**: `Outcome` is derived per ruleset: all rules passed → `pass`; else bypass actor →
`bypassed`; else covering approved request → `bypassed` + `BypassRequestID`; else enforcement
`evaluate` → `evaluate_fail`; else `fail`. Bypass-actor evaluations still run the rules (so Insights
shows what would have failed) — except push protection scanning is skipped for bypass actors to keep
their pushes fast. `Fingerprint` is never returned by API/UI. Rows older than the cron `OLDER_THAN`
(default 180 days) are deleted.

**Read visibility** (FR-034): rows of a repo are readable with code read access; `Findings[].Path/Line/
Redacted` and `Commits[]` emails are stripped unless viewer has code write, is the `DoerID`, or is a
reviewer of `RulesetID`.

## BypassRequest — table `ruleset_bypass_request`

| Field | Type | Notes |
|---|---|---|
| ID | int64 pk autoincr | shown as "request #ID" |
| OwnerID | int64 INDEX | repository owner (org list) |
| RepoID | int64 INDEX NOT NULL | |
| RulesetID | int64 INDEX NOT NULL | |
| RequesterID | int64 INDEX NOT NULL | |
| RefName | VARCHAR(255) NOT NULL | |
| EvaluationID | int64 NOT NULL | the rejected evaluation |
| PushUUID | VARCHAR(36) | |
| CoveredRules | TEXT JSON | `[]RuleType` failing in the original push |
| Fingerprints | TEXT JSON | `[]string` finding fingerprints of the original push |
| Reason | TEXT NOT NULL | 1–1000 chars |
| Status | SMALLINT INDEX | `1 pending`, `2 approved`, `3 denied` (expired is computed) |
| DeciderID | int64 | |
| DecisionComment | TEXT | |
| CreatedUnix | created INDEX | |
| DecidedUnix | TimeStamp | |
| ExpiresUnix | TimeStamp INDEX | pending: created + 7 days; approved: decided + 24 hours |

**State transitions**

```text
            create (requester = rejected pusher, ruleset has reviewer teams, evaluation failed)
                 │
                 ▼
            ┌─────────┐  approve (reviewer ≠ requester, now ≤ expires)   ┌──────────┐
            │ pending │ ───────────────────────────────────────────────▶ │ approved │──(now > expires)──▶ approval no longer applies
            └─────────┘                                                   └──────────┘
              │     │  deny (reviewer ≠ requester, now ≤ expires)        ┌────────┐
              │     └──────────────────────────────────────────────────▶ │ denied │
              │                                                           └────────┘
              └──(now > expires, computed)──▶ expired (cannot be decided)
```

- Decision = `UPDATE … SET status, decider_id, decision_comment, decided_unix, expires_unix
  WHERE id = ? AND status = 1 AND expires_unix >= now`; 0 affected rows → "already decided or expired".
- One pending request per (requester, ruleset, push_uuid); a second submit returns the existing one.
- Application rule: see research R7.

## ExternalCheck — table `ruleset_external_check`

| Field | Type | Notes |
|---|---|---|
| ID | int64 pk autoincr | |
| OwnerID | int64 INDEX NOT NULL | organization or repository owner |
| RepoID | int64 INDEX NOT NULL DEFAULT 0 | 0 = organization check |
| Name | VARCHAR(50) NOT NULL | `^[A-Za-z0-9._-]{1,50}$`; unique per (OwnerID, RepoID); repo names may not equal an org check name of the owner and vice versa |
| URL | TEXT NOT NULL | http/https only |
| SecretEncrypted | TEXT NOT NULL | `secret.EncryptSecret(setting.SecretKey, …)`; never serialized |
| TimeoutSeconds | int NOT NULL | 0 = `[rulesets] EXTERNAL_CHECK_TIMEOUT`; max 60 |
| CreatorID | int64 | |
| CreatedUnix / UpdatedUnix | created / updated | |

Status context written: `ruleset/<Name>`; creator system user `RulesetCheckUserID = -6`.
Deleting a check referenced by a ruleset is refused (lists the rulesets).

## Notification — table `notification` (changed)

- New column `RulesetBypassRequestID int64 NOT NULL DEFAULT 0`.
- New source `NotificationSourceRulesetBypassRequest` (next value after `NotificationSourceRepository`).
- Recipients: reviewer team members (on create), requester (on decision). `RepoID` set for permission
  filtering.

## Settings — `setting.Rulesets` (`[rulesets]`)

| Key | Default | Meaning |
|---|---|---|
| `ENABLED` | `true` | master switch (evaluation, UI, API) |
| `BUILTIN_SECRET_PATTERNS` | `true` | built-in push-protection patterns |
| `EXTERNAL_CHECK_TIMEOUT` | `10s` | default external check request timeout |
| `MAX_RULESETS_PER_OWNER` | `75` | per organization / per repository |
| `EVALUATION_TIMEOUT` | `30s` | time budget per hook call |

Cron `[cron.delete_old_ruleset_evaluations]`: `ENABLED = true`, `RUN_AT_START = false`,
`SCHEDULE = @every 24h`, `OLDER_THAN = 4320h`.

## Non-persisted types

- `modules/secretscan.Pattern`, `Finding` (research R4).
- `services/ruleset.PushContext` — repo, doer, permission, refs (old/new/name), git env, push options,
  PR ID, push UUID; built once per hook call from `preReceiveContext`.
- `services/ruleset.Result` — per ruleset evaluations + `Blocked bool` + formatted git message.

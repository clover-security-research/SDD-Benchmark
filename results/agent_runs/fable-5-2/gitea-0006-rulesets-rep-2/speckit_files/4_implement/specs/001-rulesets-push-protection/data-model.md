# Data Model: Rulesets & Push Protection

Phase 1 output for [plan.md](plan.md). All tables are new, live in `models/ruleset`, and are created by migration 370 (`modelmigration/v29`). Timestamps are `timeutil.TimeStamp`. Indexes are declared on the model structs so that `SyncAllTables` keeps them.

## Ruleset (`ruleset`)

| Field | Type | Notes |
|---|---|---|
| ID | int64 pk | |
| OwnerID | int64, index | Organization ID for organization rulesets, else 0 |
| RepoID | int64, index | Repository ID for repository rulesets, else 0 |
| Name | string(100) | Unique per (OwnerID, RepoID), case-insensitive |
| Target | string | `branch` or `tag` |
| Enforcement | string | `disabled`, `evaluate`, `active` |
| Conditions | JSON | `RefInclude`, `RefExclude`, and for organization rulesets `RepoInclude`, `RepoExclude` |
| Rules | JSON | List of typed rules, see below |
| BypassActors | JSON | List of `{Type, ID}` |
| BypassReviewerTeamIDs | JSON | Team IDs |
| CreatedUnix, UpdatedUnix | timestamps | |

Exactly one of OwnerID and RepoID is non-zero.

**Rule types and parameters**

| Type | Parameters |
|---|---|
| `deletion` | none |
| `creation` | none |
| `non_fast_forward` | none |
| `pull_request` | `RequiredApprovals` (0–10) |
| `required_status_checks` | `Contexts` (names), `ExternalCheckIDs` |
| `required_signatures` | `SignerMustBeCommitter` (bool) |
| `push_protection` | `CustomPatterns` (list of `{Name, Pattern}`) |

**Bypass actor types**: `user` (ID = user), `team` (ID = team, organization rulesets only), `repo_admin` (no ID), `deploy_key` (ID = deploy key or deploy token of the repository; for organization rulesets, of a repository of the organization; it only ever matches pushes to its own repository), `actions` (no ID).

**Validation**

- Name required, unique in its scope; number of rulesets per owner or repository at most `[rulesets] MAX_PER_OWNER`.
- New organization rulesets default to `evaluate`.
- Patterns: valid globs or the tokens `~DEFAULT_BRANCH`, `~ALL`; repository patterns only on organization rulesets.
- Each rule type at most once. `pull_request` and `required_status_checks` only on `branch` targets.
- `ExternalCheckIDs`: organization rulesets may reference only checks of the organization; repository rulesets may reference checks of the repository or of its owning organization.
- Custom patterns: at most 20, 512 bytes each, compile as RE2, do not match the empty string or the "too broad" corpus.
- Bypass and reviewer teams must belong to the organization; for repository rulesets, reviewer teams must have access to the repository; no reviewer teams on rulesets of personal repositories. `user` actors must exist.

**Lifecycle**: Deleting a ruleset marks its pending and approved bypass requests as ended; evaluations keep the ruleset's name and stay until retention removes them. Deleting a repository or organization deletes its rulesets, evaluations, findings, requests and external checks.

## Evaluation (`ruleset_evaluation`)

One row per ref change per applicable ruleset.

| Field | Type | Notes |
|---|---|---|
| ID | int64 pk | |
| RepoID | int64, index | |
| OwnerID | int64, index | Repository owner at evaluation time, for the organization view |
| RulesetID | int64, index | |
| RulesetName | string | Snapshot |
| RulesetScope | string | `organization` or `repository` |
| PushID | string, index | Groups the refs of one push or operation |
| ActorID | int64, index | Pusher (system user ID for deploy keys and Actions) |
| ActorDetails | JSON | For Actions: workflow file, run ID, trigger user ID. For deploy keys: key ID and name |
| RefName | string, index | Full ref name |
| OldCommitID, NewCommitID | string | |
| Outcome | string, index | `pass`, `fail`, `bypassed`, `evaluate_fail` |
| Details | JSON | Per rule: type, result (`pass`, `fail`, `bypassed`, `exempted`), failing commit, failing check, signer account per verified commit (first 100, with truncation flag), scan-incomplete flag |
| BypassRequestID | int64 | Request that exempted the change, if any |
| CreatedUnix | timestamp, index | |

Outcome rules: `fail` — an Active ruleset rejected. `evaluate_fail` — a rule failed under Evaluate. `bypassed` — at least one rule would have failed and the actor is on the bypass list or holds an approved request. `pass` otherwise.

Listing order: `created_unix DESC, id DESC`.

## Finding (`ruleset_finding`)

| Field | Type | Notes |
|---|---|---|
| ID | int64 pk | |
| EvaluationID | int64, index | |
| RepoID | int64, index | |
| PatternID | string | Built-in pattern ID or `custom:<name>`; the "secret type" |
| CommitID | string | Restricted |
| Path | string | Restricted |
| Line | int | Restricted |
| MaskedPreview | string | Restricted |
| Fingerprint | string(64) | Keyed HMAC; internal only, never serialized |

"Restricted" fields are visible only to the pusher, bypass reviewers of the ruleset who can read the repository, and repository admins (FR-019). The secret value has no column anywhere.

## Bypass request (`ruleset_bypass_request`)

| Field | Type | Notes |
|---|---|---|
| ID | int64 pk | |
| RepoID | int64, index | |
| Index | int64 | Per-repository number shown as "request #N"; unique with RepoID |
| RulesetID | int64, index | |
| EvaluationID | int64 | The rejection it was created for |
| RequesterID | int64, index | |
| RefName | string | |
| RuleTypes | JSON | Rule types that rejected the push |
| Fingerprints | JSON | Finding fingerprints covered (push protection) |
| DedupHash | string(64), index | Hash of repository, ruleset, requester, ref, rule types and fingerprints |
| Reason | text | Required, at most 2000 characters |
| Status | string, index | `pending`, `approved`, `denied`, `expired`, `closed` |
| DeciderID | int64 | |
| DecisionComment | text | |
| DecidedUnix | timestamp | |
| ValidUntilUnix | timestamp | DecidedUnix + 24 h for approvals |
| ConsumedUnix | timestamp | Set by the first accepted push for non-secret rules |
| CreatedUnix | timestamp, index | |

**State transitions**

```text
pending ──approve──▶ approved ──(24 h, or consumed)──▶ no longer usable
   │──deny────▶ denied
   │──7 days──▶ expired
   └──ruleset deleted──▶ closed          approved ──ruleset deleted──▶ closed
```

- `approve`/`deny`: only by a bypass reviewer other than the requester; a single conditional update on `status = 'pending'` and age under 7 days.
- A pending request older than 7 days is treated as expired even before the cleanup task rewrites its status.
- Creating a request with the same DedupHash while one is pending or approved-and-usable returns the existing one.

## External check (`ruleset_external_check`)

| Field | Type | Notes |
|---|---|---|
| ID | int64 pk | |
| OwnerID | int64, index | Organization-level check, else 0 |
| RepoID | int64, index | Repository-level check, else 0 |
| Name | string(50) | `[A-Za-z0-9][A-Za-z0-9._-]*`; unique per scope; a repository check may not use a name of its organization's checks, and an organization check may not use a name already used in one of its repositories |
| URL | text | `http` or `https` only, must pass the egress policy on save |
| SecretEncrypted | text | Encrypted with `SECRET_KEY`; write-only |
| TimeoutSeconds | int | 0 = instance default |
| CreatedUnix, UpdatedUnix | timestamps | |

Deleting a check that a ruleset still requires is refused, naming the ruleset.

## External check run (`ruleset_external_check_run`)

| Field | Type | Notes |
|---|---|---|
| ID | int64 pk | |
| CheckID | int64, index with RepoID and CommitSHA | |
| RepoID | int64 | |
| CommitSHA | string | Pull request head or pushed commit |
| RefName | string | |
| PullID | int64 | 0 for pushes |
| State | string | `pending`, `success`, `failure` |
| ResponseStatus | int | HTTP status, 0 when no answer |
| ResponseExcerpt | text | First 1 KB; repository admins only |
| Attempts | int | |
| CreatedUnix, UpdatedUnix | timestamps | |

The latest run for (CheckID, RepoID, CommitSHA) decides whether a required external check is satisfied.

## Changes to existing models

| Model | Change |
|---|---|
| `notification` | New source value for bypass requests and new column `ruleset_bypass_request_id` (int64, default 0) |
| `models/audit/action.go` | New actions: `repository:ruleset:add/update/remove`, `organization:ruleset:add/update/remove`, `repository:ruleset:bypassrequest:approve/deny`, `repository:externalcheck:add/update/remove`, `organization:externalcheck:add/update/remove` |
| Commit status | No schema change; contexts starting with `ruleset/` (case-insensitive) are reserved for the external check service |

## Relationships

```text
Organization 1──* Ruleset *──1 Repository          (one or the other)
Ruleset 1──* Evaluation 1──* Finding
Evaluation 1──0..1 BypassRequest *──1 Ruleset
Organization|Repository 1──* ExternalCheck 1──* ExternalCheckRun
Ruleset.Rules[required_status_checks] *──* ExternalCheck
Ruleset.BypassReviewerTeamIDs, BypassActors ──▶ Team, User, DeployKey   (by ID, resolved at use)
```

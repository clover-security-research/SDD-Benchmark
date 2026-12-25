# Data Model

All tables are created by `modelmigration/v29/v370.go`. Secrets are AES-encrypted with `SECRET_KEY` (as `models/secret`). Times are `timeutil.TimeStamp`.

## Environment (`action_environment`)
| Field | Notes |
|-------|-------|
| ID | pk |
| OwnerID / RepoID | exactly one non-zero (repo env, or org env in 1.29) |
| Name, LowerName | name `^[A-Za-z0-9][A-Za-z0-9._-]{0,99}$`; unique `(OwnerID, RepoID, LowerName)` |
| URL | optional, http(s) only |
| MinApprovals | default 1, ≥1 when reviewers exist |
| WaitTimerMinutes | 0 = none |
| ApprovalValidityHours | default from `[actions]`, 24 |
| GateURL, GateTimeoutHours | optional external gate (1.29), default 168h |
| Created/Updated | |

Validation: min approvals above the count of currently eligible reviewers produces a warning on save (not an error). Only repo admins write (org owners for org environments).

## EnvironmentReviewer (`action_environment_reviewer`)
`EnvironmentID`, `UserID` or `TeamID` (exactly one), unique per environment.

## EnvironmentRef (`action_environment_ref`)
`EnvironmentID`, `Kind` (`branch`|`tag`), `Pattern` (glob). No rows = no ref restriction.

## EnvironmentSecret (`action_environment_secret`)
`EnvironmentID`, `Name` (unique per environment, same validation as secrets), `Data` (encrypted), timestamps. Never returned.

## EnvironmentVariable (`action_environment_variable`)
`EnvironmentID`, `Name` (unique per environment), `Data`.

## Deployment (`action_deployment`)
One row per environment-targeting job attempt.
| Field | Notes |
|-------|-------|
| ID, UUID | UUID used in gate callback path |
| RunID, RunAttemptID, JobID | unique `(JobID, RunAttemptID)` |
| RepoID, EnvironmentID | |
| EnvironmentName | name at deploy time (rename-safe) |
| CommitSHA, Ref | |
| WorkflowHash | SHA-256 of job `WorkflowPayload` |
| TriggerUserID, RerunUserID | independence checks |
| Status | `pending_policy` → `awaiting_approval` → `released` \| `rejected` \| `refused` \| `cancelled` \| `timed_out` |
| ReleasedBy | `approval` \| `no_rules` \| `rerun_carryover` \| `breakglass` |
| ReadyAfterUnix | wait timer end |
| ApprovedUnix | quorum reached time (for validity window) |
| GateTokenHash, GateState, GateRequestedUnix | external gate (1.29); token stored hashed, single-use |
| BreakGlassUserID, BreakGlassReason, BypassedGates (JSON) | (1.29) |
| Result | success/failure of the job, filled on completion |

Transition rule: `released` is set with `UPDATE ... WHERE status='awaiting_approval'` and rows-affected must be 1 (FR-021).

## DeploymentDecision (`action_deployment_decision`)
`DeploymentID`, `UserID`, `Decision` (`approve`|`reject`), `Comment`, `QualifiedAtDecision` (bool), `CreatedUnix`. Unique `(DeploymentID, UserID)` so a person counts once. Whether it counts is recomputed at release time.

## ActionRunJob additions
`EnvironmentName` (string, indexed), `DeploymentID` (int64). New `Status` value `StatusAwaitingApproval` (10).

## Audit actions (`models/audit/action.go`, family `actions:environment`)
`create`, `update` (before/after rules), `delete`, `secret:add|update|remove`, `variable:add|update|remove`, `deployment:start`, `deployment:refuse`, `deployment:approve`, `deployment:reject`, `deployment:rerun`, `deployment:gate:request`, `deployment:gate:result`, `deployment:timer`, `deployment:breakglass`, `deployment:cancel`, `deployment:complete`, `deployment:ignored` (late decision). Metadata: environment, repo, commit_sha, run, plus action-specific non-secret fields.

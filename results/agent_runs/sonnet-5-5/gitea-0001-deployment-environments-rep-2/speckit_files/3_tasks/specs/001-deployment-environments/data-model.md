# Data Model

All tables in `modelmigration/v29`; Go models in `models/actions`. Timestamps use `timeutil.TimeStamp`.

## ActionEnvironment (`action_environment`)
| Field | Notes |
|---|---|
| ID | pk |
| OwnerID, RepoID | scope: repo env has RepoID>0; org env has RepoID=0 and OwnerID=org |
| Name | unique per scope (`UNIQUE(owner_id, repo_id, name)`), case-insensitive compare, ≤255 |
| URL | optional |
| WaitMinutes | int ≥0 |
| RequiredApprovals | 1–6, default 1 |
| GateURL, GateDeadlineSeconds | optional external gate |
| BranchPolicy | JSON list of ref patterns (branch/tag globs); empty = all refs |
| CreatedUnix, UpdatedUnix | |

## ActionEnvironmentReviewer
`EnvironmentID`, `UserID` or `TeamID` (exactly one non-zero). Unique per (env, user/team).

## Environment secrets / variables
Existing `secret` and `action_variable` tables gain nullable-defaulted `environment_id` (0 = none), included in their uniqueness. Secret values encrypted as today and never returned.

## ActionDeployment (`action_deployment`)
| Field | Notes |
|---|---|
| ID, RepoID, RunID, RunAttemptID, JobID | job link |
| EnvironmentID, EnvironmentName | name snapshot |
| CommitSHA, WorkflowHash | binding for approvals/re-run |
| RequesterID | user who triggered the run |
| Ref | ref evaluated by branch policy |
| Status | `pending`, `released`, `rejected`, `expired`, `cancelled`, `failed`(gate/policy refused), `succeeded`/`failed_run` mirrored on completion |
| WaitUntilUnix | timer end |
| ReleasedBy | `rules`, `rerun`, `breakglass` |
| BreakGlassUserID, BreakGlassReason, BypassedGates (JSON) | only for break-glass |
| ExpiresUnix | creation + expiry setting |
| RerunOfDeploymentID | link to original approvals |

State transitions: `pending → released | rejected | expired | cancelled`; released/terminal states are final. Rule re-evaluation on rule change keeps `pending`.

## ActionDeploymentApproval
`ID, DeploymentID, ReviewerID, Decision (approve|reject), Comment, CreatedUnix`; unique (DeploymentID, ReviewerID). Counted once per user regardless of team/direct listing.

## ActionDeploymentGate
`ID, DeploymentID, Status (requested|approved|rejected|failed|timed_out), CredentialHash, ExpiresUnix, RequestedUnix, DecidedUnix, Detail`. Credential plaintext never stored.

## ActionRunJob additions
`EnvironmentName string`, `DeploymentID int64` (default 0).

## Audit actions (`models/audit/action.go`, family `environment:`)
`environment:create|update|delete`; `environment:secret:add|update|remove`; `environment:variable:add|update|remove`; `environment:rule:update`; `environment:deployment:start|approve|reject|complete|expire|cancel|rerun`; `environment:gate:request|result|refused`; `environment:breakglass`.
Metadata keys: environment, repository, commit_sha, outcome, reason, bypassed_gates. Never secrets/credentials.

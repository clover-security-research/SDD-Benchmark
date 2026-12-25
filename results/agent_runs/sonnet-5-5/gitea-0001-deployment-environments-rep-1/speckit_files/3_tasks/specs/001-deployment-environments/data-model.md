# Data Model

New tables are registered with `db.RegisterModel` and created by migration `v370` in `modelmigration/v29`. All times are `timeutil.TimeStamp`.

## Environment (`action_environment`)
| Field | Notes |
|---|---|
| ID | pk |
| RepoID / OwnerID | exactly one non-zero (repo-level or org-level, same convention as `ActionVariable`) |
| Name, LowerName | `LowerName` unique with scope. Immutable (FR-002) |
| URL | optional, `http(s)` only, display-only |
| RequiredApprovals | default 1, at least 1 when reviewers exist |
| WaitTimerMinutes | 0 means none |
| RefPolicies | JSON list of `{kind: branch\|tag, pattern}`. Empty means any ref |
| GateURL | optional, checked against the webhook egress policy on save |
| CreatedUnix, UpdatedUnix | |

## EnvironmentReviewer (`action_environment_reviewer`)
`EnvironmentID`, `UserID` or `TeamID` (exactly one non-zero). Unique per environment and principal.

## Secret and variable scoping
`secret` and `action_variable` gain `environment_id` (default 0, indexed). The unique key becomes (`owner_id`, `repo_id`, `environment_id`, `name`). All existing finders must filter `environment_id = 0`. Environment rows hold `repo_id` or `owner_id` of the environment's own scope.

## Deployment (`action_deployment`)
One per (run attempt, job) that declares an environment.
| Field | Notes |
|---|---|
| ID, RepoID, RunID, AttemptID, JobID | |
| EnvironmentID, EnvironmentName | name copied at creation |
| Ref, CommitSHA, WorkflowHash | bound values (FR-028) |
| TriggerUserID, TriggerUserName | |
| Status | `refused`, `awaiting`, `released`, `released_override`, `rejected`, `cancelled`, `expired`, then `in_progress`, `succeeded`, `failed` follow the job result |
| TimerEndsUnix | set at creation |
| ReusedFromID | earlier deployment whose approvals were reused |
| StatusReason | short message, for example the policy name |
| CreatedUnix, UpdatedUnix, ClosedUnix | |

State transitions:
```
(create) → refused                     branch/tag policy violation (terminal)
         → awaiting → released         all rules satisfied
                    → released_override break-glass
                    → rejected         one eligible rejection
                    → cancelled        run cancelled, superseded, or environment deleted
                    → expired          30 days pending
released* → in_progress → succeeded | failed   (mirrors the job)
```

## DeploymentDecision (`action_deployment_decision`)
`DeploymentID`, `UserID`, `UserName`, `Kind` (`approve`/`reject`), `CommitSHA`, `WorkflowHash`, `Counted` (bool, cleared when the approver stops being eligible), `ReusedInto` (deployment IDs, via a link table or JSON), `CreatedUnix`. Unique on (`DeploymentID`, `UserID`) for counting decisions. Break-glass is **not** stored here.

## DeploymentOverride (`action_deployment_override`)
`DeploymentID`, `ActorID`, `ActorName`, `Reason` (non-empty), `BypassedGates` (JSON list), `CreatedUnix`.

## GateRequest (`action_deployment_gate`)
`DeploymentID`, `TokenHash`, `ExpiresUnix`, `SentUnix`, `SendError`, `Decision` (`none`/`approved`/`rejected`), `DecidedUnix`, `FailedAttempts`. The plain token is never stored.

## AuditEvent
Uses the existing `audit_event` table. See [contracts/audit-events.md](contracts/audit-events.md).

## Validation rules
- Names: `^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$`. Unique case-insensitively per repository. A repository name cannot equal an organisation environment name of its owner, and the reverse is checked when an org environment is created.
- `RequiredApprovals` ≤ number of distinct reviewer users (teams expanded).
- Gate URL and environment URL: scheme `http` or `https`.
- Secret values: write-only and never serialised in any response.

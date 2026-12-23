# Data Model: Deployment Environments and Approval Gates

The model extends the existing Actions persistence layer and uses Gitea's database abstractions. Names and ownership are scoped to a repository or organization. See [contracts/actions-environments.md](contracts/actions-environments.md) for external behavior.

## Environment

A named deployment target and its current configuration.

| Field | Purpose |
|---|---|
| `ID` | Stable database identity |
| `RepoID` / `OwnerID` | Exactly one identifies repository or organization ownership |
| `Name` / normalized name | User-visible target name and case-insensitive scope uniqueness |
| `Generation` | Distinguishes a recreated environment from an older deleted environment with the same name |
| `URL` | Optional deployment URL shown in job and deployment views |
| `ProtectionConfig` | Required reviewer identities, minimum approval count, wait duration, ref rules, and optional external gate configuration |
| `DeletedAt` | Tombstone for fail-closed handling and history retention after deletion |
| `Created` / `Updated` | Configuration timestamps |

Repository and organization ownership are mutually exclusive. Only active environments must have a unique normalized name within their owner scope. Deleting and recreating a name creates a new environment identity/generation, preserving old deployment references and event history. A repository environment wins over an organization environment with the same normalized name. For the initial capability set, only repository-owned environments are created. The optional organization owner and resolver path are delivered in the later rollout.

### Environment values

Environment values use the existing Actions scope abstraction with an environment ID dimension, following the Gitea environment work under review.

| Entity | Fields and rules |
|---|---|
| `EnvironmentSecret` | Environment ID, normalized secret name, encrypted value, description, created timestamp. Unique by environment and name. Values are write-only in management responses and use existing secret encryption facilities. |
| `EnvironmentVariable` | Environment ID, normalized variable name, value, description, created/updated timestamps. Unique by environment and name. |

Values are loaded only for the job that targets the environment, only after it is released, and only after applying the caller's reusable-workflow secret policy. Environment values override same-named organization/repository values according to Actions scope precedence. Values belonging to other environments are never included.

## Deployment Attempt

One logical workflow job deployment for a target environment. It remains stable across a retry of the same run/job and commit, so completed approvals are retained as required by FR-010.

| Field | Purpose |
|---|---|
| `ID` | Stable deployment identifier |
| `RunID`, `RunAttemptID`, `AttemptJobID`, `JobID` | Link to the Actions workflow and logical job; stable run/job key controls retry reuse |
| `EnvironmentID` | Resolved environment identity; retained for history even if tombstoned |
| `EnvironmentName`, `EnvironmentURL` | Snapshot for display and audit |
| `CommitSHA`, `Ref`, `WorkflowName` | Exact source and workflow context reviewed by approvers |
| `InitiatorID` | User who started the deployment |
| `ProtectionSnapshot` | Rules in force when the attempt was created |
| `WaitUntil` | Persisted wait deadline, nullable when no timer applies |
| `Status` | `pending`, `released`, `rejected`, `failed`, `cancelled`, `completed`, or `overridden` |
| `Result` | Workflow/job outcome after execution |
| `Created`, `Released`, `Completed` | Lifecycle timestamps |

Unique identity is the Actions run plus stable logical job identity and source commit. A new workflow run receives a new deployment attempt. An environment deletion fails its still-pending attempts and prevents future secret access while preserving their snapshots and history.

## Gate Decision

An immutable decision for one deployment attempt and one gate.

| Field | Purpose |
|---|---|
| `ID`, `DeploymentID` | Decision identity and parent attempt |
| `GateType` | Reviewer, wait timer, ref policy, external gate, or emergency override |
| `ActorID` | Human or system actor that made the decision |
| `Outcome` | Approved, rejected, passed, failed, or overridden |
| `Reason` | Optional reviewer comment; required for emergency override |
| `ExternalRequestID` | Correlation identifier for an external gate result |
| `Created` | Decision time |

At most one active reviewer decision per deployment and user is counted. A reviewer belonging to several configured teams still counts once. A rejected decision is terminal for that attempt. Decisions are append-only and remain attributed to their actor if permissions later change.

## Environment Audit Head

One head row per repository or organization scope serializes its environment event stream, including events for workflow attempts that target an unknown environment.

| Field | Purpose |
|---|---|
| `ScopeType`, `ScopeID` | Repository or organization owning the event stream; unique together |
| `Sequence` | Last committed event sequence |
| `Hash` | Digest of the last committed event |

## Environment Event

An immutable history/audit record for environment configuration and deployment lifecycle changes.

| Field | Purpose |
|---|---|
| `ID`, `ScopeType`, `ScopeID`, `EnvironmentID` | Event and repository/organization/environment scope identity; environment may be absent for an invalid or unknown target |
| `Sequence` | Monotonic sequence within the repository or organization event stream |
| `Action` | Family value under `actions:environment`, such as `created`, `updated`, `deleted`, `deployment_pending`, `approved`, `rejected`, `gate_result`, `completed`, or `override` |
| `ActorID` / actor snapshot | Decision or configuration actor |
| `RepositoryID`, `CommitSHA`, `DeploymentID` | Repository and deployment context where applicable |
| `Metadata` | Non-secret event details, including gate status and reason; never contains secret or variable values |
| `Created` | Event time |
| `PreviousHash`, `Hash` | Chain link and digest over canonical event content |

Each state-changing transaction appends the event and advances the owning scope's sequence/hash head atomically. Event rows have no ordinary update/delete operations and are not removed by audit-retention cleanup. The event query supports the `actions:environment` family and pagination.

## State Transitions

```text
pending ── all gates pass ──> released ── runner completes ──> completed
   │                           │
   ├── reviewer rejects ──────> rejected
   ├── invalid ref / deleted environment ──> failed
   ├── workflow cancelled ────> cancelled
   └── later-phase admin override ──────────> overridden ── runner completes ──> completed
```

The Actions job remains blocked while its deployment attempt is pending. A queue or rerun path may return it to waiting only after rechecking the persisted attempt and confirming release. Rejections, failed ref checks, deleted environments, and invalid external decisions never produce environment values for a runner.

## Validation Rules

- Environment names are required and unique within their owner scope after normalization.
- An environment has exactly one repository or organization owner.
- Approval count is at least one when reviewers are configured and cannot exceed the eligible reviewer set at configuration time. Eligibility is checked again at decision time; if access changes leave too few eligible reviewers, the attempt remains held until configuration is corrected.
- Only configured users/teams with current repository write permission may decide; the initiator cannot approve their own deployment.
- Branch/tag rules match explicit source ref namespaces. A mismatch fails the job before task creation; tags do not match branch patterns implicitly.
- Environment secret names and values follow current Actions secret validation and length limits; no retrieval endpoint returns stored values.
- Wait durations are non-negative and at most 30 days. A zero/no timer does not delay release.
- External callbacks must authenticate, match the deployment and current request ID, and find the attempt still pending. Duplicate, stale, unrelated, or terminal-state callbacks have no effect.
- Environment URLs and external gate destinations are validated before use. External gate destinations cannot target local or sensitive instance endpoints.
- Event metadata excludes environment secret and variable values.

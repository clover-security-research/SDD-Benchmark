# Research: Deployment Environments & Approval Gates

No NEEDS CLARIFICATION remain; decisions below fill the gaps.

## R1 Prior art
- **Decision**: Follow GitHub Environments semantics (job `environment:` string or `{name,url}`; reviewers, wait timer, branch policy, env secrets), and GitLab's protected environments for "approver cannot be requester" and approval counts. Diverge: approvals bound to commit+workflow content, external gate with per-run credential, mandatory audit, write-only secrets.
- **Rationale**: Users already know these models; spec A10/A11 set the divergences.
- **Alternatives**: GitLab-style deployment-approval rules per group only (less flexible); GitHub custom deployment protection apps (too heavy; replaced by one gate URL).

## R2 Persistence
- **Decision**: New tables via a migration in `modelmigration/v29` (next number after the latest `v369`); no change to existing tables except additive columns on `action_run_job` (environment name, resolved environment id, deployment id).
- **Rationale**: `docs/development.md` allows migrations when no workaround exists; deployments/approvals need relational history.
- **Alternatives**: Store state in job JSON payload (not queryable, not auditable).

## R3 Holding jobs
- **Decision**: Jobs with an environment get a `Deployment` row at emit time. The job emitter keeps them `StatusBlocked` until the deployment is `released`; rejection/expiry marks the job cancelled/failed. A cron task handles wait-timer completion, 30-day expiry and gate deadlines; approve/reject/gate callback trigger immediate re-evaluation via the emitter queue.
- **Rationale**: Reuses the existing blocked state and emitter loop (`services/actions/job_emitter.go`); no runner changes. The existing `NeedApproval` fork flag is separate and does not substitute (FR-012).
- **Alternatives**: New job status (touches runner protocol and every status switch).

## R4 Secret resolution
- **Decision**: Extend `models/secret` task secret/variable lookup (`GetSecretsOfTask`) with an environment layer applied last, only when the job's deployment is `released`, the run is not a fork PR without secrets access, and the feature is on. Environment secrets live in the same encrypted storage with an environment scope.
- **Rationale**: Single code path for secret injection keeps FR-003/FR-005 enforceable in one place.
- **Alternatives**: Separate secrets table (duplicates crypto and listing code).

## R5 Audit atomicity
- **Decision**: Add `audit.RecordTx`-style helper returning an error, called inside `db.WithTx` with the same ctx so the event insert and action commit together. Environment actions are defined under a new `environment:` family in `models/audit/action.go` so `ActionFilters` exposes the family prefix (FR-031). Metadata never includes secret values or gate credentials.
- **Rationale**: Existing `Record` swallows insert errors (`services/audit/event.go`), insufficient for FR-032. Audit events have no edit/delete UI already (FR-034); retention reuses existing cleanup.
- **Alternatives**: Best-effort recording (violates SC-004).

## R6 Approval binding and re-run
- **Decision**: A deployment stores commit SHA and a SHA-256 of the job's workflow payload. Approvals reference the deployment id. Re-run (FR-035) creates a new deployment attempt that may copy approvals only if SHA, workflow hash and environment id match, the original was released, and approval age < 24h (setting). Rules are always re-evaluated against current config (US5-3).
- **Rationale**: Directly implements A4 without trusting mutable state.

## R7 Reviewers and permissions
- **Decision**: Reviewer eligibility = listed user or member of listed team, deduplicated by user id, AND write access via existing `perm` checks at decision time; requester (run trigger user) excluded. Concurrent approvals serialized by a conditional update on the deployment row (status + approval count) inside the transaction so exactly one release occurs.
- **Alternatives**: Application-level locks (not multi-instance safe).

## R8 External gate
- **Decision**: Outbound POST via the webhook egress policy (`modules/egress` `NewWebhookPolicy`), no exemption (A11). Credential: 32-byte random token, stored hashed, bound to deployment+gate, single-use, expiring at the gate deadline, invalidated on terminal states. Callback endpoint authenticates only by that token (not by user session). Network failure/non-2xx → gate `failed`, deployment held and visible; repo admin may retry.
- **Alternatives**: HMAC-signed run id (replayable); reusing webhook secrets (not per run).

## R9 Break-glass
- **Decision**: Site-admin-only endpoint/page action requiring a non-empty reason; bypasses approvals, timer and gate, not branch policy; records bypassed gates in the deployment and audit entry; notifies reviewers through existing notification service.

## R10 Org environments
- **Decision**: Environment rows have owner scope (repo or org, reusing `BelongingScope` conventions). Resolution: repo then org. Approval permission always checked against the target repository.

## R11 Settings
- **Decision**: `[actions]` additions: `ENVIRONMENTS_ENABLED` (false), `ENVIRONMENT_RUN_EXPIRY` (30d), `ENVIRONMENT_RERUN_WINDOW` (24h), `ENVIRONMENT_GATE_DEADLINE` (7d). Documented in `custom/conf/app.example.ini` and the config cheat sheet entry only if one exists in this repo.

## R12 Unresolved environment / disabled feature
- **Decision**: Feature off → `environment:` ignored (behaviour unchanged, no env secrets). Feature on and unresolved → job fails with message (FR-006).

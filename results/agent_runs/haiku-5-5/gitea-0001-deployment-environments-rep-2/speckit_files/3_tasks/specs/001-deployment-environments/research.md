# Research: Deployment Environments & Approval Gates

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Date**: 2026-12-24

Each decision below resolves a question the plan would otherwise leave open. Where the
codebase already does something, the decision reuses it.

## Findings from the codebase

- **Run and job states.** `models/actions/status.go` defines `StatusBlocked` (7), used for
  jobs held by fork-PR approval. `ActionRun.NeedApproval` and `ActionRun.ApprovedBy` already
  carry run-level approval (`models/actions/run.go:46-48`). `services/actions/approve.go`
  `ApproveRuns` releases blocked jobs, respects concurrency groups and `max-parallel`, and is
  already used by the web approve endpoint and the API `ApproveWorkflowRun`.
- **Current approval has no reviewer rules.** `ApproveRuns` does not check the trigger user,
  does not count approvals, and does not check reviewer identity beyond the route middleware
  `reqRepoActionsWriter`. Self-approval and N-of-M quorum are therefore new behaviour.
- **Batch approval partly exists.** `ApproveAllChecks` (`routers/web/repo/actions/view.go:1282`)
  and `ApproveRuns` accepts a slice of run IDs.
- **Secret delivery.** `models/secret/secret.go` `GetSecretsOfTask` loads owner and repo
  secrets, decrypts them with `secret_module.DecryptSecret(setting.SecretKey, ...)`, and
  returns only the base tokens for fork PR runs (except `pull_request_target`). Secret values
  are encrypted at rest.
- **Variables.** `models/actions/variable.go` has `InsertVariable`, `FindVariables`,
  `GetVariablesOfRun`, all keyed by `BelongingScope`.
- **Attempts and re-runs.** `ActionRunAttempt` and `LatestAttemptID` (`models/actions/run.go`,
  `run_attempt.go`) model re-runs. A re-run creates a new attempt on the same run.
- **Job model.** `ActionRunJob` (`models/actions/run_job.go`) has `IsForkPullRequest`,
  `CommitSHA`, `WorkflowPayload` (the parsed job YAML), `RunsOn`, `Needs`. The `environment:`
  key is not a field today; it must be read from `WorkflowPayload`.
- **Audit.** `models/audit/action.go` registers actions through `define(id, message)` and
  filters by `:`-separated prefixes (`ActionFilters`). Scopes are in
  `models/audit/scopes.go` and `services/audit`. The `actions:environment` family does not
  exist yet. `DeleteOldEvents` (`models/audit/audit_event.go:146`) is run by a cron task
  (`services/cron/tasks_extended.go:154`), so a retention cleanup can delete audit rows.
- **Outbound allow-list.** `[webhook] ALLOWED_HOST_LIST` (`modules/setting/webhook.go:38-41`)
  is the instance host allow-list used for outbound webhooks.
- **Migrations.** Migrations live in `modelmigration/` and the latest version directory is
  `v29`. The plan assumes the next one is `v30`; this must be confirmed when the migration
  is written.
- **Actions settings.** `modules/setting/actions.go` holds the `Actions` struct. A new
  `ENVIRONMENTS` key belongs there, plus `custom/conf/app.example.ini`.
- **Web and API routes.** Run approve is `POST .../approve` under `routers/web/web.go:1564`
  and `POST .../approve` in `routers/api/v1/api.go:1384`.
- **Constitution.** `.specify/memory/constitution.md` is still the unfilled template with
  placeholders such as `[PRINCIPLE_1_NAME]`. No principle can be checked, so no gate can
  fail on it. The repository's `AGENTS.md` and `docs/` guides are used as the governing rules
  instead.

## Decisions

### D1. Reuse `StatusBlocked` for `awaiting_approval`
- **Decision**: A held job keeps `ActionRunJob.Status = StatusBlocked`. The "awaiting approval"
  state is derived from the environment deployment record, not a new status value.
- **Rationale**: `ApproveRuns` and the job emitter already release blocked jobs. A new status
  would require changes to every status switch and the runner protocol.
- **Alternatives considered**: A new `StatusAwaitingApproval` value. Rejected because the
  status enum maps to the runner protocol and would need a migration of every status consumer.

### D2. Deployment record per (job, environment)
- **Decision**: A new table `action_deployment` holds one row per job that targets an
  environment. It stores the environment ID, run ID, job ID, commit SHA, status, the time the
  wait timer ends, and a reference to the approval history.
- **Rationale**: The spec's "Deployment" entity and the history API need a stable record that
  survives re-runs, and the job row is replaced per attempt.
- **Alternatives considered**: Storing the environment on `ActionRunJob`. Rejected because
  the history API and re-run rule (FR-022) need the record to outlive attempts.

### D3. Approvals in their own table, revocable
- **Decision**: `action_deployment_approval` stores reviewer, decision, time, commit SHA and a
  `revoked` flag. Quorum counts non-revoked approvals from users who are currently eligible.
- **Rationale**: FR-014 (distinct reviewers), FR-016 (recording) and the edge case for lost
  access (revoke and audit) need per-reviewer rows.
- **Alternatives considered**: A count column on the deployment. Rejected because it cannot
  answer "who approved" and cannot de-duplicate.

### D4. Environment-scoped secrets and variables
- **Decision**: Add an `environment_id` column to the existing secret and variable tables
  instead of creating new tables. Name uniqueness is per (owner, repo, environment, name).
  `GetSecretsOfTask` and `GetVariablesOfRun` overlay environment values last, so the
  environment value wins (FR-006) and is only loaded for a job that targets that environment
  (FR-005).
- **Rationale**: Reuses the encryption path (`DecryptSecret`), the API, and the write-only
  behaviour already in place.
- **Alternatives considered**: Separate `action_environment_secret` table. Rejected because it
  duplicates encryption, listing and API code.

### D5. Gate checked in the job emitter before dispatch
- **Decision**: When a job with `environment:` becomes eligible, the job emitter creates or
  reuses the deployment record, evaluates rules in order (existence, fork, branch policy,
  approvals, timer), and only then makes the job runnable. Secrets are read only at task
  creation for a job whose deployment is released.
- **Rationale**: SC-001 requires no step start and no secret delivered before rules pass.
  Evaluating once, in one place, keeps the rules in one function.
- **Alternatives considered**: Checking at task pickup on the runner endpoint. Rejected
  because the runner would see the job and the check could be bypassed by a faulty runner
  path.

### D6. Fork runs with an environment fail, including `pull_request_target`
- **Decision**: Any job with `environment:` in a run where `IsForkPullRequest` is true fails
  before any step starts. This includes `pull_request_target`.
- **Rationale**: FR-025 says "triggered from a fork pull request" with no exception. The
  existing `pull_request_target` exception for secrets (`models/secret/secret.go`) is the
  broader path G6 forbids. Strict reading is the safer default; the exception can be added
  later with sign-off.
- **Alternatives considered**: Allowing `pull_request_target` as the existing secret code
  does. Rejected, see Rationale.

### D7. Self-approval and eligibility checked in one function
- **Decision**: A new function in `services/actions` (`CheckDeploymentApproval`) is the only
  path that counts an approval. It refuses the trigger user (FR-013), users without write
  access (FR-012), and approvals for runs no longer `awaiting_approval`. Both the web and API
  approve paths call it; batch approval calls it per run and skips refused runs.
- **Rationale**: FR-041 requires the API and product to match. One function avoids drift.
- **Alternatives considered**: Adding checks in each handler. Rejected for drift risk.

### D8. Re-run rule
- **Decision**: A new attempt of a run skips approval and the timer if an approved deployment
  exists for the same environment and commit SHA. The branch policy is still evaluated.
- **Rationale**: FR-022 and FR-023 and the spec's Assumptions.
- **Alternatives considered**: Carrying approval across commits. Rejected because the spec
  binds approval to the commit.

### D9. Wait timer as a stored deadline
- **Decision**: The deployment stores `wait_until` at the moment it enters `awaiting_approval`.
  A periodic check (existing cron mechanism in `services/cron`) releases deployments whose
  deadline has passed and whose approvals are satisfied.
- **Rationale**: SC-007 allows up to 1 minute of lag, which a cron tick can meet without new
  infrastructure. A stored deadline survives restarts.
- **Alternatives considered**: An in-memory timer. Rejected because it does not survive
  restarts.

### D10. Audit events in an `actions:environment` family
- **Decision**: Register the FR-036 events with `define` under `actions:environment:*` in
  `models/audit/action.go`. Each event records the environment, repository, commit SHA and
  actor. Secret and variable events record names only.
- **Rationale**: `ActionFilters` already derives the family filter from the prefix, which
  matches FR-038.
- **Alternatives considered**: A new audit table. Rejected because the audit package already
  provides storage, filtering and export.

### D11. Audit retention is an explicit exception to "no delete"
- **Decision**: The existing retention cron may delete audit rows older than its configured
  age. FR-039 covers product and API interfaces only. This is recorded for the security review.
- **Rationale**: The retention task is an operator setting, not a product path, and the
  existing behaviour applies to all audit events.
- **Alternatives considered**: Exempting `actions:environment` from retention. Rejected
  because it would create a second retention rule without a stated need. Flagged in the plan.

### D12. External gate uses the existing outbound allow-list
- **Decision**: The gate URL is checked against `[webhook] ALLOWED_HOST_LIST` using the same
  host-matching used for webhooks. A refusal is audited (FR-032).
- **Rationale**: Spec deviation accepted; reuses the existing allow-list rather than a new
  one. Operators add the gate host to the list.
- **Alternatives considered**: A separate `[actions]` allow-list. Rejected as a new setting
  without need.

### D13. Gate credential encrypted at rest and checked in constant time
- **Decision**: The gate credential is stored with `secret_module.EncryptSecret` and compared
  with `subtle.ConstantTimeCompare` on callbacks. It is shown once at creation (FR-027).
- **Rationale**: Matches how other Actions secrets are stored.
- **Alternatives considered**: Storing a hash only. Rejected because the outbound request
  must send the credential in a header, which needs the plaintext.

### D14. Feature flag
- **Decision**: `[actions] ENVIRONMENTS`, default `false` in 1.28. The job emitter fails any
  job naming an environment when the flag is off (FR-043). The web and API environment routes
  return not found when off.
- **Rationale**: Spec FR-043. Default-off keeps the 1.28 risk contained.
- **Alternatives considered**: A feature-gated template only. Rejected because the API must
  also be off.

### D15. Release split
- **Decision**: 1.28 implements US1 to US6 and the 1.28 parts of FR-001 to FR-026 and
  FR-036 to FR-042, FR-043 to FR-045. 1.29 implements US7 to US9 and FR-027 to FR-035 and
  FR-046. The 1.29 items are designed in data-model.md and contracts so 1.28 schema does not
  need a second migration.
- **Rationale**: The spec states the split. Designing 1.29 tables now avoids a second
  migration of the same tables.
- **Alternatives considered**: Deferring the 1.29 tables. Rejected for the migration reason.

## Open items carried forward

- **Tracking issue mismatch.** The spec cites go-gitea/gitea#19700 as the tracking issue. That
  issue is a closed high-availability request (duplicate of #13791). The correct tracking
  issue must be supplied by the product owner. No design decision here depends on it.
- **Feature freeze risk.** The spec notes that 1.28 scope is large for four weeks. Not resolved
  here; the plan lists the work so the team can cut scope.
- **Constitution unfilled.** The constitution is a placeholder. Gate evaluation was skipped,
  and this is recorded in plan.md.

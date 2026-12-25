# Research: Deployment Environments & Approval Gates

All decisions were made without a human available. Prior art: GitHub Actions environments and GitLab protected environments and deployment approvals.

## R1. Where gates are enforced
- **Decision**: In the job emitter, where a `StatusBlocked` job is promoted to `StatusWaiting` (`services/actions/job_emitter.go`, `jobStatusResolver`). A job with an environment is promoted only when `environment.Evaluate()` returns "released". Runners only pick `StatusWaiting` jobs, so they never see secrets earlier.
- **Rationale**: One chokepoint independent of workflow content (FR-011, FR-012). It also covers re-runs, since they create new blocked jobs.
- **Alternatives**: Checking at task pick-up (`PickTask`). Rejected because the job would show as waiting and the check would be duplicated. Workflow-level checks were rejected because they depend on workflow content.

## R2. Secret delivery
- **Decision**: Extend `secret.GetSecretsOfTask` and the variable loader. If the task's job holds a resolved deployment whose state is `released`, merge environment secrets/variables last, so they override repo and org values (FR-005). Skip entirely when `Run.IsForkPullRequest` (no exception for `pull_request_target`) or when the trigger actor lacks write access (FR-020).
- **Rationale**: The existing code already blocks fork secrets. The environment case must be stricter than that existing `pull_request_target` allowance. Non-environment jobs never read environment rows (FR-004).
- **Alternatives**: A separate secrets table. Rejected in favour of an `environment_id` scope column on `secret` and `action_variable`, reusing encryption, validation and UI.
- **Note**: `BelongingScope` has repo and owner scopes only. Existing queries must filter `environment_id = 0` so that environment rows never leak into repo-level lists or merges. This is a required test.

## R3. Environment resolution and unresolvable names
- **Decision**: Resolve case-insensitively: repository first, then organisation (FR-010). Org names are reserved against repo names at create time (FR-055). When nothing resolves, or the feature is disabled, the job is marked failed with a message and no task is created (FR-006, FR-007).
- **Rationale**: Prevents a typo from silently producing an unprotected environment.

## R4. Parsing `environment:`
- **Decision**: Extend `jobparser.Job` to read `environment` as a string or a `{name, url}` map and store the evaluated name on `ActionRunJob`. Expressions are evaluated using the existing evaluator with `github`/`inputs`/`vars` only. The result is stored on the job at creation. `validate.go` already lists `environment` as a known key.
- **Rationale**: Name resolved at run creation is stable, so later edits to the workflow cannot change it (FR-012). The URL is display-only and must be `http` or `https` (never fetched).

## R5. Branch/tag policy
- **Decision**: Evaluated first, against `run.Ref` (the ref the run executes on), using glob matching. Gitea's existing glob library for protected branches is reused. A mismatch fails the deployment immediately as `refused` and no approval request is created (FR-013). Break-glass cannot bypass it (FR-051).
- **Alternatives**: Evaluating the policy at approval time. Rejected, since a reviewer could then approve a run that can never start.

## R6. Reviewer eligibility
- **Decision**: One function `EligibleReviewer(ctx, deployment, user)` used by web, API, and threshold evaluation. It checks: the user is in the reviewer list directly or through a team; has write access to the repository now; is not `run.TriggerUserID`; has no existing counting decision. Eligibility is re-checked when the threshold is evaluated, and ineligible decisions are flagged `counted=false` and audited (FR-022, FR-023, Edge Cases).
- **Rationale**: One function prevents the web path and the API path from diverging (US10 scenario 2).
- **Detail**: Dedupe by user ID, so a user in both lists counts once. The required count is validated against the number of distinct eligible users, excluding none (the trigger user is run-specific). The run page reports when it cannot be met.

## R7. Approvals bound to commit and workflow
- **Decision**: Each decision stores the run's commit SHA and a SHA-256 of the workflow definition payload (`ActionRun.WorkflowContent` or its equivalent). A decision counts only if both match the deployment's current values (FR-028). Batch approval iterates runs and calls the single-run function, collecting skip reasons (FR-027).

## R8. Wait timer
- **Decision**: Store `timer_ends_unix` on the deployment when it is created. The evaluator treats the timer as satisfied when `now >= timer_ends_unix`. A cron task (every minute) re-queues the emitter for deployments whose timer just ended (FR-014, SC-008).
- **Alternatives**: Per-deployment delayed queue items. Rejected, since they are not durable across restarts.

## R9. Re-runs
- **Decision**: On re-run of a failed environment job, look for the latest released deployment of the same run and environment. Reuse its counting approvals only if the commit SHA and the workflow hash match, the approvals are at most 24 h old, and the previous deployment was not rejected or expired (FR-031). Then re-run the gates: branch policy, reviewer eligibility (R6) and timer/gate (FR-032). A reuse writes an audit entry naming the approvers. The re-run actor still cannot approve (US6.6). The cutoff of 24 h is measured from the decision time.
- **Alternatives**: Never reusing approvals. Rejected, since the spec requires reuse in the unchanged case.

## R10. External gate
- **Decision**: On reaching the environment, POST a JSON notification through `egress.NewWebhookPolicy().NewHTTPTransport()`, so it follows `[webhook] ALLOWED_HOST_LIST` and the blocked-address rules (FR-036). The address is also validated when saved, using the policy's host check. A per-run credential is a 32-byte random token, stored as a hash, with an expiry of 24 h and a single-use flag (FR-037). The token is sent only in the notification body and never logged or audited (FR-043). The callback endpoint answers 404 for any failure, so it reveals nothing about the run's existence. The first valid decision wins and further ones are refused (FR-038). A failed notification is recorded as a gate result and the run stays held (FR-039). See [contracts/external-gate.md](contracts/external-gate.md).
- **Decision (retry)**: One automatic send and no retries. An admin can resend from the run page. This keeps to "one notification" (US7.1).
- **Alternatives**: Signing the notification with an HMAC and a shared secret. Left out of scope, as it would be a second credential to store.

## R11. Break-glass
- **Decision**: Site-admin only (`IsAdmin`), a non-empty reason is required. It marks the deployment `released_by_override`, records unsatisfied reviewer/timer/gate rules, and does not create a counted decision (FR-050, FR-051). It refuses if the branch policy refused the deployment, or the run is untrusted. Repository admins and the run owner get a notification using the existing notifier path.
- **Rationale**: Treating an override as a decision type separate from approvals guarantees it can never be counted towards later runs (US9.3).

## R12. Audit
- **Decision**: New actions in `models/audit/action.go` under `environment:` (see [contracts/audit-events.md](contracts/audit-events.md)). Events use `audit.RecordScopedByID` or `RecordAs` with repository scope. Names, SHAs and user names are copied into the event's message/metadata at the time of writing, so history survives later deletion (FR-042, US3.3). `ActionFilters()` already derives family prefixes, so `environment` filtering needs no new code.
- **Immutability**: The product exposes no edit or delete path for events. The one existing path is the instance-level retention cron (`DeleteOldEvents`). Decision: it remains an operator-level setting, outside "repository admins, organisation owners or reviewers", so it is allowed. This is documented as an assumption, not changed.

## R13. Expiry, cancellation, supersession
- **Decision**: The cron task closes deployments pending for 30 days as `expired` (FR-065). `CancelRun` and `CancelPreviousJobs` close pending deployments of the cancelled run. Environment deletion cancels pending deployments before deleting rows.
- **Rationale**: Hooks into existing cancel paths instead of a separate sweeper, apart from expiry.

## R14. Immutable names and validation
- **Decision**: Names must match `^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$` and are stored with a lower-cased `lower_name` column that is unique per scope. No rename endpoint exists (FR-002).

## R15. API surface and authorization
- **Decision**: Routes under `/repos/{owner}/{repo}/environments` (repo admin to write, repo read to read) and `/orgs/{org}/environments` (org owner). Deployment decisions need `write:repository` token scope, and the same eligibility function (R6). Read-only tokens are refused (US10.4). Non-readers get 404. Break-glass is under `/admin/...` with `write:admin`. Swagger is regenerated. See [contracts/rest-api.md](contracts/rest-api.md).

## R16. Notifications
- **Decision**: Reuse the existing notification mechanisms. A "review requested" notification is created for each eligible reviewer through the existing notifier interface and the mail service. No new channel (spec decision).

## R17. Organisation environments
- **Decision**: Environment rows have `owner_id` XOR `repo_id`. Org environments are resolved for any repo whose owner is that org. Reviewers must still hold write access to the specific repository (US8.4). Changes apply to pending runs because rules are read at evaluation time (Edge Cases).
- **Phasing**: The data model supports this from the beginning, but the UI, API and tests for it come last (P3).

## R18. Testing strategy
- **Decision**: Unit tests for eligibility, policy glob matching, credential handling, and the evaluator as a pure function over a loaded struct. Integration tests for the end-to-end paths that carry the SC-002 "unauthorised attempts" matrix, and a secrets-isolation test (SC-001). Reuse the existing `actions_approve_test.go` fixtures as the pattern.

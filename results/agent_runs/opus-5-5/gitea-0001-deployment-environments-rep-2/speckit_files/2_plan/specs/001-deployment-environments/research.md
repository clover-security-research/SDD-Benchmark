# Research: Deployment Environments & Approval Gates

Phase 0 output for [plan.md](plan.md). Every decision was made without a human to ask (see the plan's Technical Context). Decisions that change security behaviour are marked **[security review]** so they can be confirmed together with the spec's Deviations D1–D7.

Code references are to the current tree (module `gitea.dev`).

## R1. Prior art

- **Decision**: Follow GitHub Actions environments for terms, limits and REST shapes. Follow GitLab protected environments for "repository cannot weaken organisation rules".
  - GitHub REST: `GET/PUT/DELETE /repos/{o}/{r}/environments/{name}`, `.../deployment-branch-policies`, `.../environments/{name}/secrets|variables`, `GET/POST /repos/{o}/{r}/actions/runs/{id}/pending_deployments`, `GET .../approvals`.
  - GitHub limits: 6 reviewers, 30-day wait timer, 30-day expiry, `prevent_self_review`.
  - GitLab: `required_approval_count`, approval rules, and group-level protected environments that apply to all projects.
- **Rationale**: `docs/guidelines-backend.md` says the API follows GitHub where possible. The spec already adopts GitHub's limits.
- **Differences from GitHub**: the spec allows 10 reviewers. Self-review prevention is always on. Unknown names are not auto-created. Re-runs need approval again. Callbacks are per attempt and signed. Gitea-only fields are added without colliding with GitHub fields.

## R2. Reading `environment:` from workflows

- **Facts**:
  - The in-repo jobparser struct `jobparser.Job` (`modules/actions/jobparser/model.go:94`) has no environment field.
  - `validate.go:121` already accepts the `environment` key.
  - `insertRunJob` (`services/actions/run.go:197`) re-marshals each job, so today the key is silently dropped from `ActionRunJob.WorkflowPayload`.
- **Decision**: Add `RawEnvironment yaml.Node \`yaml:"environment,omitempty"\`` to `jobparser.Job` and copy it in `Clone()`. Add a decoder that accepts both GitHub forms: `environment: name` and `environment: {name, url}`. Store the resolved name in a new `ActionRunJob.EnvironmentName` column, filled by the job emitter (see R5).
- **Rationale**: Using `yaml.Node` matches `RawConcurrency` and `RawPermissions`. Keeping the raw value in the payload lets expressions be evaluated late, when `needs` outputs are known.
- **Alternatives**: Evaluating at insert time was rejected because GitHub allows `needs`, `matrix`, `vars` and `inputs` contexts in the name, and `needs` outputs do not exist yet at insert time.

## R3. Holding a job

- **Facts**:
  - Runners only pick `Waiting` jobs with `task_id = 0` (`models/actions/run_job_queue.go`, `claimJobForRunner` in `models/actions/task.go:392`, conditional update).
  - `Blocked` already means "needs done, held by something else" (approval, concurrency, max-parallel).
- **Decision**: A job that is gated by an environment stays `Blocked`. No new job status is added. The UI tells "awaiting approval" or "waiting for timer" apart from other holds by reading the job's deployment.
- **Rationale**: FR-009 is met with no change to the runner protocol or the pick query. A new status would affect every status switch, aggregation (`AggregateJobStatus`) and the runner API.
- **Alternatives**: A new `StatusAwaitingApproval` was rejected for its wide blast radius and no functional gain.

## R4. Deployment record

- **Decision**: Add a new table `action_deployment`, keyed by `(run_attempt_id, environment_id)`. Unique per attempt and environment, so one approval covers every job of that attempt targeting that environment (Edge Case "multiple jobs"). Jobs reference it through a new column, `ActionRunJob.DeploymentID`.
- **Rationale**: `ActionRunAttempt` already exists (`models/actions/run_attempt.go:21`) and has its own `TriggerUserID`. A re-run creates a new attempt and clones jobs (`services/actions/rerun.go` `execRerunPlan` / `cloneRunJobForAttempt`). Binding to the attempt gives FR-017 and FR-023 for free: a re-run gets a new deployment. `PreviousDeploymentID` links to the latest earlier deployment for the same run and environment.
- **Rerun detail**: `cloneRunJobForAttempt` must reset `DeploymentID` to 0 on re-run jobs. Pass-through (not re-run) jobs keep their original `DeploymentID`, because they do not run again.

## R5. Where gates are evaluated

- **Facts**: `jobStatusResolver.resolve` (`services/actions/job_emitter.go:554`) checks needs, `if`, deferred matrix, max-parallel, runs-on and concurrency, then calls `PrepareToStartJobWithConcurrency` (~:640).
- **Decision**: Add an environment step just before `PrepareToStartJobWithConcurrency`. It runs only when `setting.Actions.Environments` is on and the job has a raw environment.
  1. Evaluate the name with the job's expression context (same inputs as `EvaluateJobConcurrencyFillModel`). Store `EnvironmentName`.
  2. Resolve the environment (R7). If it does not exist, fail the job with "environment not found".
  3. Get or create the attempt's deployment. On creation, check the fork and branch policy. On failure, set the deployment `rejected` and fail the job, without ever entering `held`.
  4. If the deployment is not `released`, evaluate gates (R9). If they pass, release it with a conditional update `WHERE status='held'`. If not, `continue` (the job stays `Blocked`).
  5. On a terminal state (rejected, cancelled or expired), fail the job. The existing needs logic skips its dependents (FR-018).
- **Re-evaluation triggers**: Gates are re-evaluated by calling `EmitJobsIfReadyByRun(runID)` on approve, reject, cancel, settings change (FR-017 "rules tightened") and timer cron ticks.
- **Rationale**: This is the single choke point that already owns the Blocked→Waiting transition. Release happens inside the same evaluation, so "re-check at release" (FR-017) is structural, not an extra pass.

## R6. Secret and variable delivery

- **Facts**:
  - `buildRunnerTask` (`services/actions/task.go:139`) calls `secret_model.GetSecretsOfTask` (owner secrets, then repo secrets on top; fork runs get tokens only) and `actions_model.GetVariablesOfRun` (per run).
- **Decision**: In `buildRunnerTask`, if `job.DeploymentID != 0`, load the deployment and check all of the following:
  - its status is `released`;
  - it belongs to the job's `RunAttemptID`;
  - the run is not a fork PR or untrusted.

  Only then overlay that environment's secrets and variables, giving environment > repository > organisation (FR-008). The overlay goes after `getScopedSecretsForJob`'s reusable-workflow filter is applied to inherited secrets. Environment secrets always belong to the job that names the environment. If any check fails, the task build fails and the claim is released through the existing `ReleaseTaskForRunner` path.
- **Rationale**: This is defence in depth. Even if a job reaches `Waiting` by mistake (another code path, rerun or approval bug), secrets are only placed in the payload when the deployment is released (G1, SC-001). Log masking (FR-010) comes for free, because the runner masks every secret in `task.Secrets`.

## R7. Storing environment secrets and variables

- **Facts**: `secret` and `action_variable` both use `UNIQUE(owner_repo_name)`. `FindSecretsOptions.ToConds` is the shared query path, and `BelongingScope` is used by all CRUD paths.
- **Decision**: Add `EnvironmentID int64 NOT NULL DEFAULT 0` to both tables and include it in the unique index `UNIQUE(owner_repo_env_name)`. `FindSecretsOptions` and `FindVariablesOpts` get an `EnvironmentID optional.Option[int64]`. When it is unset, `ToConds` adds `environment_id = 0`, so every existing caller (repo and org settings pages, API list, `GetSecretsOfTask`, `GetVariablesOfRun`) keeps excluding environment values without changes.
  - One migration rebuilds both unique indexes.
  - A unit test asserts that `GetSecretsOfTask` for a job with no environment never returns an environment secret.
- **Rationale**: This reuses encryption (`secret_module.EncryptSecret`), name validation, the write-only UI and audit hooks. Users get one model for secrets.
- **Alternatives**: Separate `action_environment_secret` and `..._variable` tables would make leaks impossible by construction, but duplicate the encryption and CRUD code. Rejected because the default-filter guard plus a regression test covers the same risk. **[security review]**

## R8. Environment lookup, name rules, organisation scope

- **Decision**: Add a table `action_environment` with `OwnerID` and `RepoID`. Exactly one of them is non-zero, the same convention as `secret`. Columns: `Name`, `LowerName UNIQUE(owner_repo_lower_name)`, and `URL`.
  - Lookup order: repo by `lower_name`, then the repo's owner if the owner is an organisation and either the repo is allowed or no repo list is set (`action_environment_repo`, 1.29).
  - Name validation: regex `^[A-Za-z0-9._-]{1,255}$` (FR-003).
- **Organisation rules always apply (US8.3)**: When a repo environment shadows an org environment, the deployment evaluates both rule sets. It needs the union of branch policies to pass (both must allow), both reviewer quorums, the maximum wait timer and both external gates.
- **Phasing**: The org tables and columns ship in 1.28's migration so 1.29 needs no migration, but the org UI, routes and lookup are gated to 1.29.

## R9. Gate evaluation details

- **Reviewers (FR-013–FR-017)**:
  - Store them in `action_environment_reviewer` (`environment_id`, `user_id` or `team_id`). Up to 10 rows. `RequiredApprovals` is an int with 1 ≤ N ≤ count of rows.
  - An approval counts if all of these hold now:
    - the user is still listed directly or through a listed team (`organization.IsUserInTeams`);
    - `GetDoerRepoPermission(...).CanRead(unit.TypeActions)` is true;
    - the user is not the attempt's `TriggerUserID`;
    - the user is not a system user.
  - Count distinct user IDs.
  - Decisions are kept, never deleted, so the history stays complete. "Counts" is computed at evaluation time and frozen into `Counted=true` only when the deployment is released.
- **Self-review (FR-016)**: The attempt's `TriggerUserID` is used, not the run's, so for a re-run the user who triggered the re-run cannot approve it. Scheduled runs and Actions-user triggers have a system trigger user, so no human is excluded.
- **Wait timer (FR-022)**: `WaitUntil = HeldAt + timer`, fixed when the deployment is created. A cron task (R10) re-emits runs whose `WaitUntil` passed.
- **Branch policy (FR-011, FR-012)**:
  - Stored in `action_environment_branch_policy` (`environment_id`, `type` = branch|tag, `pattern`).
  - Matched against `run.Ref`:
    - only `refs/heads/*` against branch rules;
    - only `refs/tags/*` against tag rules;
    - anything else (for example `refs/pull/N/head`, which Gitea stores for PR runs through `pr.GetGitHeadRefName()`) never matches. This gives US4.2 and US4.3.
  - Matching reuses `modules/glob` `Compile(pattern, '/')`, the same as protected branches (`models/git/protected_branch.go:96`).
  - No policy rows means all refs are allowed. The settings page warns when an environment has secrets but no policy (D1).
- **Fork / untrusted (Edge Cases)**:
  - A run is untrusted if `run.IsForkPullRequest` is set, regardless of event (including `pull_request_target`), or if the run ever required approval (`run.ApprovedBy != 0`).
  - Untrusted run, protected environment: the deployment is rejected with "fork runs cannot deploy to protected environments".
  - Untrusted run, unprotected environment: the job runs without environment secrets or variables.
  - This is stricter than `GetSecretsOfTask`, which gives repo secrets to `pull_request_target`. **[security review]**
- **"Protected"** means the environment has at least one reviewer, a wait timer, a branch policy or an external gate.

## R10. Timers, expiry and abandoned-job cleanup

- **Facts**: `CancelAbandonedJobs` (`services/actions/clear_tasks.go:196`) cancels `Waiting`, `Blocked` and `Pending` jobs not updated for `ABANDONED_JOB_TIMEOUT` (default 24h). Without a change, it would kill held deployments after one day.
- **Decision**:
  - Exclude jobs with `deployment_id != 0` whose deployment is `held` from `CancelAbandonedJobs`.
  - Add the cron task `actions_environment_deployments`, `@every 1m`, registered next to the existing actions tasks in `services/cron/tasks_actions.go`. It does two things:
    1. Calls `EmitJobsIfReadyByRun` for held deployments with `wait_until <= now`, and stamps `timer_passed`.
    2. Expires held deployments older than `[actions] PENDING_DEPLOYMENT_TIMEOUT` (default `720h`), with the conditional update `held → expired`, then fails their jobs.
- **Rationale**: SC-006 needs a start within 1 minute after the timer, and the minimum cron granularity in use is `@every 1m` (schedule tasks).

## R11. Audit

- **Facts**:
  - `models/audit/action.go` registers actions with `define(id, template)`.
  - An `actions:` family already exists (`actions:workflow:enable|disable|dispatch`).
  - `ActionFilters()` auto-creates family prefixes, so `actions:environment` becomes a filter.
  - Recording uses `services/audit.Record` / `RecordAs`, and is a no-op when audit is disabled.
  - There is no edit or delete API. Rows are only pruned by `delete_old_audit_events`.
- **Decision**:
  - Define `actions:environment:create|update|delete`, `actions:environment:rule:update`, `actions:environment:secret:add|update|remove`, `actions:environment:variable:add|update|remove`, and `actions:environment:deployment:request|hold|approve|reject|cancel|expire|start|complete|bypass`.
  - 1.29 adds `actions:environment:gate:request|decide|reject_callback`.
  - Scope is the repo, or the org for org environments. Metadata always carries `environment`, `run`, `attempt`, `sha` and `workflow`.
  - System actors (cron expiry, emitter "hold/start") are recorded with `RecordAs(ctx, user_model.NewActionsUser(), ...)`. External gate decisions are recorded with a gate actor ref.
  - No secret value or credential is ever passed as metadata (FR-034).
- **FR-035**: Already met, because no edit or delete path exists. The plan adds no new one.
- **FR-036**: `action_deployment` and `action_deployment_decision` are the deployment history. They are retained with the run, not with audit retention.
  - When the run is deleted by `RUN_RETENTION_DAYS`, its deployments go with it. This is accepted: the spec only requires independence from *audit* retention, and run retention is an explicit operator choice.
- **FR-037**: The warning reads `setting.AuditRecordEnabled()` and `setting.AuditRetentionPeriod()` (`modules/setting/audit.go`). Retention 0 means "keep forever" and does not warn.

## R12. Notifications

- **Facts**:
  - The notify interface has `WorkflowRunStatusUpdate` and `WorkflowJobStatusUpdate`.
  - In-app notifications only support Issue, PR, Commit and Repository sources.
  - Team expansion follows `teamReviewRequestNotify` (`services/issue/review_request.go:215`).
- **Decision**:
  - Add the notifier method `DeploymentReviewRequested(ctx, repo, deployment, reviewers []*user_model.User)` and `DeploymentBypassed` (1.29).
  - Implement email in `services/mailer` with a new template `mail/actions/deployment_review.tmpl`. It respects the user's general email preference (`EmailNotificationsPreference != disabled`), not the Actions-results setting.
  - Add in-app notifications as a new source `NotificationSourceDeployment` with a new `notification.deployment_id` column. The API converts it to subject type `Deployment`, linking to the run.
  - Team members are expanded and de-duplicated. The triggering user is excluded, because they cannot approve.
- **Alternatives**: Email only was rejected, because the spec's Assumptions name "web and email".

## R13. Outbound gate calls (1.29)

- **Facts**: `modules/hostmatcher` is gone. Outbound policy is `modules/egress`, and `NewWebhookPolicy()` uses `setting.Webhook.AllowedHostList` and the webhook proxy. Webhook signing is HMAC-SHA256 in `services/webhook/deliver.go:94`.
- **Decision**:
  - The gate HTTP client uses `egress.NewWebhookPolicy().NewHTTPTransport()`, the same controls as webhooks (FR-027).
  - On save, call `policy.CheckHost(url)` and resolve the host for `CheckHostIPs`, refusing hosts that are not allowed.
  - Sign the body with `X-Gitea-Signature-256: sha256=<hmac>` and include `X-Gitea-Delivery`.
  - The callback credential is 32 random bytes, sent once. Only a salted SHA-256 hash is stored (`TokenHash`/`TokenSalt`, like `ActionTask`), bound to the `gate_request` row (deployment, attempt, environment). The row is consumed with a conditional update `WHERE used=false AND deployment.status='held'`.
  - Delivery is retried 3 times with backoff through a queue (`modules/queue`). After that the deployment stays held until expiry.

## R14. Job token and API permissions

- **Facts**:
  - The task token authenticates as the synthetic user `ActionsUserID = -2` (`models/user/user_system.go:50`).
  - `reqRepoAdmin()` (`routers/api/v1/api.go:393`) checks `IsUserRepoAdmin || IsUserSiteAdmin`.
  - The `deployments` token-permission scope is "not supported" (`services/actions/permission_parser.go:120`).
- **Decision**: Add the API middleware `reqNotActionsUser()`, which returns 403 if `ctx.Doer.ID == user_model.ActionsUserID`. Apply it to every environment write, every deployment decision endpoint, and the environment secret and variable routes (FR-039, US10.2). Reviewer eligibility also rejects system users, so the rule holds even if the middleware were missed.
- **Token scope**: Personal access tokens need `write:repository` for decisions and management, and `read:repository` for lists.

## R15. Feature flag and settings

- **Decision**: Add to `modules/setting/actions.go`:
  - `Environments bool` (`ENVIRONMENTS`, default `false`).
  - `PendingDeploymentTimeout time.Duration` (`PENDING_DEPLOYMENT_TIMEOUT`, default `720h`).

  Document both in `custom/conf/app.example.ini` under `[actions]`.
- **When the flag is off**:
  - The emitter skips the environment step, as today.
  - Settings routes, nav entries and API routes are not registered or return 404.
  - Environment secrets are never delivered, because no deployment exists.
- **Flag turned off with deployments still held**: their jobs stay `Blocked` until expiry or cancellation. Re-enabling the flag resumes them. Acceptable for an experimental flag, and documented.

## R16. Reviewer context page (FR-019)

- **Decision**: Add the endpoint `GET /{owner}/{repo}/actions/runs/{run}/deployments/{id}` (web) with an approval panel in `RepoActionView.vue`. The data comes from:
  - the run and attempt (commit and trigger user);
  - the job's `WorkflowPayload`, rendered as YAML (the workflow "as it will run");
  - jobs where `deployment_id = id`;
  - a compare link and inline diff between the last `released` and `success` deployment's commit for the same environment and this commit, through the existing compare service (`/compare/{base}...{head}`), with the workflow file diff shown first.
  - If there is no earlier deployment, the panel shows the text "first deployment to this environment".
- **Rationale**: This reuses the compare page rather than building a new diff view, so SC-005's single page means "panel with summary plus embedded workflow diff, with a link to the full compare".

## R17. Remaining choices recorded

| Topic | Decision |
|---|---|
| Max reviewers | 10 (spec), validated server-side |
| Wait timer range | 1–43200 minutes |
| Rejection comment | required, ≤ 1000 chars; approval comment optional |
| Batch approval | `POST .../environments/{name}/deployments/decide` with a list of deployment IDs; each one runs the single-decision service in its own transaction; returns per-ID result |
| Cancel held deployment | Existing run cancel (write access) cancels the deployment too (`held → cancelled`, audited) |
| Environment deleted or renamed while held | Deletion sets held deployments to `rejected` with reason `environment_deleted`. Renames are not allowed (name is the identity), so there is no rename edge case. Delete and recreate is the rename path |
| OIDC `environment` claim | Deferred to 1.29 (spec Assumption) |
| Metrics (SC-008) | Median held duration per environment shown on the environment page from `action_deployment` (`released_at - held_at`). No new metrics backend |

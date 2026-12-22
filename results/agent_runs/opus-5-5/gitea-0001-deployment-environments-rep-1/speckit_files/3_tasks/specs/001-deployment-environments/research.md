# Research: Deployment Environments & Approval Gates

Phase 0 output for [plan.md](plan.md). Each entry records a decision, why it was made and what else was considered. Code references are to the current tree; they were checked during planning.

## R1. Where a job is held

- **Decision**: Reuse `StatusBlocked`. When the feature is on, a job that declares an environment is always created as Blocked (or Pending while it has `needs`). The **job emitter** is the only place that moves an environment job from Blocked to Waiting. The other three paths that set Waiting directly hand environment jobs to the emitter by leaving them Blocked: `insertRunJob` (`services/actions/run.go:207-291`), `ApproveRuns` (`services/actions/approve.go:103-127`) and rerun (`services/actions/rerun.go:287-322`). In the emitter, `jobStatusResolver.resolve()` (`services/actions/job_emitter.go:554-680`) calls a new `evaluateEnvironmentGate` after the runs-on/concurrency failure checks (`:633-647`) and before `PrepareToStartJobWithConcurrency` (`:657`).
- **Rationale**: Runners only pick `status=Waiting AND task_id=0` (`models/actions/run_job_queue.go:25-50`), so a Blocked job can never reach a runner (FR-011). With a single check point, the four creation and release paths cannot drift apart. The emitter already runs in a transaction, guards updates with `status=<old>` and notifies afterwards.
- **Alternatives considered**: (a) A new `StatusAwaitingDeployment` status. It would touch every switch over `Status`, `AggregateJobStatus`, the API converters and commit-status text, without improving safety. (b) Checking the gate in all four paths. That duplicates logic, and one path missing it would mean a bypass.
- **Defense in depth**: `buildRunnerTask` (`services/actions/task.go:140-179`) loads environment secrets and variables only when the job's `ActionDeployment` is in state `released`. If a job with an environment has no released deployment, the task is released back and the job fails. A bug elsewhere therefore cannot hand out secrets for an unreleased job.

## R2. Parsing `environment:` in workflows

- **Decision**: Add `RawEnvironment yaml.Node \`yaml:"environment,omitempty"\`` to `jobparser.Job` (`modules/actions/jobparser/model.go:94-113`) and to `Clone()`. Accept the GitHub forms `environment: name` and `environment: {name: ..., url: ...}`. The name is interpolated where `runs-on` already is, using the github, inputs, vars and matrix contexts. The evaluated name is stored in a new column `ActionRunJob.EnvironmentName`. `url` is parsed and ignored; the environment's configured URL is shown instead.
- **Rationale**: The validator already accepts the key (`validate.go:121`), but the parser drops it today. Matrix-driven environment names (`environment: ${{ matrix.env }}`) are common in GitHub workflows.
- **Alternatives considered**: Names that depend on `needs.*.outputs` would require deferring like `IsMatrixDeferred` does. That is rare in practice, so if an expression is still unresolved the job fails as an undefined environment (FR-007). This can be lifted later.
- **Reusable workflows**: A caller job that declares `environment:` is not run by a runner (`IsReusableCaller`), so a caller-level environment is rejected with a clear error, as on GitHub. Environments are declared on the called workflow's jobs, and those child jobs go through the normal gate.

## R3. Storage of environment secrets and variables

- **Decision**: Use dedicated tables `action_environment_secret` and `action_environment_variable`, keyed by `environment_id`. Encryption (`modules/secret` with `setting.SecretKey`), name validation (`services/secrets/validation.go:24-36`) and the size limits are reused.
- **Rationale**: The existing `secret` and `action_variable` queries (`models/secret/secret.go:110-189`, `models/actions/variable.go:80-169`) feed every non-environment job. Adding an `environment_id` column to those tables would mean every existing query must exclude environment rows, and any query that missed it would leak production secrets to every job (SC-001). Separate tables are safe by default: no existing code path can read them. They also avoid changing existing unique indexes, which would require a migration across 4 databases.
- **Alternatives considered**: Extending `BelongingScope` with an environment dimension. That was rejected for the reason above.

## R4. Precedence and injection

- **Decision**: In `buildRunnerTask`, after `GetSecretsOfTask`, merge the released environment's secrets over the result. Do the same for variables over a per-job copy of `GetVariablesOfRun`. Environment values win (FR-009). Fork pull request jobs never get here because the gate fails them first (R6). The runner masks every value in `Task.Secrets`; the server does no masking itself (verified: no server-side masking exists), so environment secrets are masked the same way as other secrets.
- **Reusable workflows**: Environment secrets belong to the child job's own environment. `CallSecrets` (`secrets: inherit` or a mapping) passes repository and organisation secrets only, never another job's environment secrets.
- **Variables in expressions**: `vars` used in `if:` and `runs-on` evaluation stays run-scoped, as it is today. Environment variables are injected only into the released job's task. This matches GitHub, where environment variables are available once the job is running.

## R5. Deployment attempt and binding approvals

- **Decision**: Create one `ActionDeployment` row per `ActionRunJob` row (unique `job_id`), when the emitter first reaches the job. Reruns clone the job into a new row (`cloneRunJobForAttempt`, `rerun.go:537-578`), which yields a new deployment with no approvals (FR-020, FR-023). The triggering user is `ActionRunAttempt.TriggerUserID`, which is the rerun requester on reruns (`rerun.go:201-207`).
- **Rationale**: The job row is already the unit a runner executes, so binding to it is exact. The commit SHA and ref are copied onto the deployment for history and audit.

## R6. Fork pull requests and `pull_request_target`

- **Decision**: If `job.IsForkPullRequest` is true and the event is not `pull_request_target`, the gate fails the job with "fork pull requests cannot deploy to environments". The deployment is recorded as `policy_failed` for history and audit. Reviewers are never notified, and no secret is loaded. `pull_request_target` runs base-repository code, so it is treated as same-repository and goes through all rules.
- **Rationale**: This mirrors `GetSecretsOfTask` (`models/secret/secret.go:161-166`) and FR-010. Note: AGit and unknown flows count as forks (`notifier_helper.go:729-745`), which keeps this fail-safe.

## R7. Reviewer eligibility

- **Decision**: A user is eligible for a deployment when **all** of the following hold:
  - the user is a configured reviewer, listed directly or through a team on the environment;
  - the user has read permission on the Actions unit of the repository (`access_model.GetUserRepoPermission`);
  - the user is not the attempt's trigger user;
  - the user is active, not prohibited from logging in, and not blocked by the repository owner.

  Eligibility is evaluated when the decision is made and again when the deployment is released. The release count is the number of distinct user IDs among the approve decisions whose user is still eligible (FR-014 to FR-016).
- **Teams**: Teams come only from the environment's owning organisation. For repository environments in user-owned repositories, only user reviewers are allowed.
- **Rationale**: Write access alone must not be enough (spec deviation 1), and recounting at release time handles removed and deleted reviewers.

## R8. Concurrency of decisions

- **Decision**: All terminal transitions are conditional updates of the form `UPDATE action_deployment SET status=? WHERE id=? AND status='awaiting'`, inside `db.WithTx`. A decision row is inserted only when that update, or an awaiting-check update that bumps `version`, affects 1 row. A unique index `(deployment_id, kind, user_id)` deduplicates repeated approvals. When an update affects 0 rows, the decision is refused, and the refusal is audited.
- **Rationale**: `docs/guidelines-backend.md` requires conditional `UPDATE` rather than read-then-write. `ForUpdate` does not work on SQLite or MSSQL.

## R9. Wait timer, expiry and the abandoned-job cron

- **Decision**: Store `wait_until` on the deployment when it is created. A new cron task `actions_environment_timers` runs `@every 15s` (gocron with seconds, `services/cron/tasks.go:231`). It (1) calls `EmitJobsIfReadyByRun` for awaiting deployments whose `wait_until <= now`, and (2) expires awaiting deployments older than 30 days. The 30 days is a fixed constant, matching GitHub. **`CancelAbandonedJobs`** (`services/actions/clear_tasks.go:196-214`, default 24h) **must skip jobs with an awaiting deployment**; otherwise every held deployment would be cancelled after a day.
- **Rationale**: Release after the last rule is satisfied must happen within 30s (SC-006). Decisions trigger the emitter immediately; only timer elapse depends on polling, and 15s polling stays within the target. The query uses an index on `(status, wait_until)`.
- **Alternatives considered**: In-process `time.AfterFunc`. It is not durable across restarts or multiple instances.

## R10. Branch and tag policy

- **Decision**: Store separate `branch_patterns` and `tag_patterns` (JSON string lists) and match them with `modules/glob`, the same matcher protected branches use. The ref matched is `run.Ref`:
  - `refs/heads/x` is matched against branch patterns;
  - `refs/tags/x` is matched against tag patterns;
  - pull request refs (`refs/pull/N/head`) match neither.

  A `ref_policy_enabled` flag switches the policy on. When it is off, any ref is allowed. When it is on, a ref must match one of the lists, so an empty list means none of that ref type is allowed (for example, tags only). A mismatch fails the job immediately with a summary naming the policy. No reviewers are notified and no break-glass is possible, because the deployment ends as `policy_failed` and is never awaiting.
- **Rationale**: FR-022, plus acceptance scenarios US4-2, US4-3 and US7-2. For workflow dispatch, `run.Ref` is already the dispatched ref.

## R11. External gate delivery

- **Decision**:
  - **Delivery**: A new unique queue `actions_environment_gate` (pattern: `actions_ready_job`, `services/actions/init.go:63`) delivers a JSON POST through `egress.NewWebhookPolicy().NewHTTPTransport()` (`modules/egress/policies.go:86-105`). That transport is the webhook allow-list, enforced at dial time, so DNS rebinding is covered. Save-time validation uses `policy.CheckHostIPs` (`modules/egress/policy/policy.go:178`).
  - **Signing**: HMAC-SHA256 over the raw body, sent as `X-Gitea-Signature-256: sha256=<hex>`, keyed with the per-environment secret. The secret is stored encrypted with `setting.SecretKey`. The body carries a `timestamp` and a `delivery` UUID so receivers can reject replays.
  - **Retries**: 3 attempts, with 10s and 60s backoff and the webhook `DELIVER_TIMEOUT`. A non-2xx response or a transport error counts as a failure. After the last failure, the deployment fails with `gate_delivery_failed`, and that is audited (FR-029).
- **Rationale**: FR-026 and FR-028. Webhook delivery has no retries (verified), so the gate needs its own small retry loop.
- **Alternatives considered**: Reusing `webhook.HookTask`. Its payload, event types and UI assume webhooks, and its manual replay would re-send tokens.

## R12. Gate callback token

- **Decision**:
  - **Token**: Generated per deployment with `generateSaltedToken()` (`models/actions/utils.go:21-27`). Only the hash, salt and last eight characters are stored, on the deployment row. The token expires with the deployment (30 days) and is consumed by the first accepted callback, which sets `gate_token_used`.
  - **Callback endpoint**: `POST /api/v1/actions/deployment-gates/callback`, with body `{token, state, comment}`. The token goes in the body, not the URL, to keep it out of access logs. The endpoint needs no user authentication.
  - **Lookup**: by last eight characters, then a constant-time hash compare, following `GetRunningTaskByToken` (`models/actions/task.go:188-235`).
  - **Refusals**: Every refused call is audited as `gate_refused`. If the token matched a deployment, the entry is scoped to that repository; otherwise it is system-scoped. The response is the same 404 for every refusal.
- **Rationale**: The callback cannot be forged from the run ID alone (spec deviation 3, FR-027, SC-004). Not using a repository-scoped URL avoids revealing private repository names.

## R13. Break-glass

- **Decision**: Allowed only for `doer.IsAdmin` (site admin), with a required justification of 1 to 1000 characters. It is available from the run page and from `POST /repos/{o}/{r}/actions/deployments/{id}/break-glass`. It marks the deployment `released` with `release_reason=break_glass` through the same conditional update, writes a `break_glass` decision and an audit entry, mails the reviewers, and emits the job. Only deployments in state `awaiting` qualify; policy failures are terminal, so the branch policy cannot be bypassed.

## R14. Audit events

- **Decision**: Define the actions under `actions:environment:*` in `models/audit/action.go`, so `actions:environment` appears automatically as a family filter (`ActionFilters()`, `:42-57`). Events are recorded with `audit.RecordScopedByID` (`services/audit/scoped.go`), scoped to the repository or organisation that owns the environment. Run, job, attempt, commit, ref, environment and deployment IDs go into `Metadata`. Secret values, gate secrets and tokens are never passed (FR-033).
- **Actors**: Timers and expiry use `user_model.NewActionsUser()` with `OriginSystem`. External gate callbacks use a new system user `-6 gitea-environment-gate`, following `NewAuthSourceUser` (`models/user/user_system.go:100`).
- **Operator note**: Audit recording is off unless `[audit] RECORD_OUTPUT=database`, and retention defaults to 30 days. Answering quarterly audits (US3) needs `RETENTION_DAYS >= 92`. The quickstart and the settings page state this; no default is changed.
- See [contracts/audit-events.md](contracts/audit-events.md).

## R15. Notifications

- **Decision**: Mail reviewers when a deployment starts awaiting, and when break-glass is used. This follows `SendRepoTransferNotifyMail` (`services/mailer/mail_repo.go:27-99`): one render per language, recipients filtered by `IsMailable()` and by the existing Actions email preference. It uses the new template `templates/mail/repo/actions/deployment_review.tmpl` with a `.devtest.yml` preview. Recipients are the reviewers eligible at that moment; the trigger user is excluded.
- **Rationale**: FR-013. In-app notifications only support Issue, PR, Commit and Repository sources (`models/activities/notification.go:41-49`). Adding a source type is a larger cross-cutting change; pending reviews are already visible on the run and environment pages. In-app notification is deferred.

## R16. "Changes since last deployment"

- **Decision**: The review panel shows the commit, workflow, trigger user, the previous successful deployment's commit for the same environment and repository, and a compare link `/{owner}/{repo}/compare/{prev}...{sha}`, with the ahead/behind commit count. When the commit being deployed is older than the deployed one (a rollback, US5-3), the panel labels it a rollback and links the reverse comparison. With no previous successful deployment, it says so.
- **Rationale**: FR-018. This reuses the existing compare page instead of embedding diffs.

## R17. Feature flag

- **Decision**: Add `[actions] ENABLE_ENVIRONMENTS = false` (`modules/setting/actions.go`; documented in `custom/conf/app.example.ini`, `[actions]` section). When it is off:
  - routes are not registered (404);
  - settings links are hidden;
  - `EnvironmentName` is ignored by the emitter, insert, approve and rerun paths, so jobs run as before;
  - no environment secrets are injected;
  - the timer cron is not registered.
- A docs-repo companion PR is required (per `docs/development.md`).

## R18. API shape (prior art)

- **GitHub**:
  - environments: `GET/PUT/DELETE /repos/{o}/{r}/environments/{name}`;
  - environment secrets and variables: `/repos/{o}/{r}/environments/{name}/secrets|variables`;
  - pending deployments: `GET/POST /repos/{o}/{r}/actions/runs/{run_id}/pending_deployments`, where the POST takes `{environment_ids, state, comment}`;
  - gates: `deployment_protection_rule` webhooks plus a callback.

  GitLab exposes protected environments and per-deployment approvals (`POST /projects/:id/deployments/:id/approval`).
- **Decision**: Follow GitHub paths and field names where they exist, per the API guidelines. Gitea-specific additions:
  - `GET /repos/{o}/{r}/actions/deployments` for history. It sits under `actions` so it does not collide with GitHub's separate Deployments API.
  - `POST .../actions/deployments/{id}/review` for per-job review.
  - `POST .../actions/deployments/{id}/break-glass`.
  - Organisation environments under `/orgs/{org}/environments`.
  - The token-authenticated gate callback (R12).

  `PUT` creates or updates and returns 200, as on GitHub. This is a documented deviation from the generic Gitea "PUT returns 204" rule, made for compatibility.
- See [contracts/rest-api.md](contracts/rest-api.md).

## R19. Organisation environments

- **Decision**: An organisation environment is a row with `owner_id=org.ID, repo_id=0`. Lookup for a job: the repository row with matching `lower_name` first, then the organisation row. When a repository environment exists, the organisation environment is never consulted, so none of its secrets can leak (US8-2). Organisation environments are managed by organisation owners under org settings → Actions → Environments.

## R20. Recording completion

- **Decision**: Add a notifier in `services/actions` that implements `WorkflowJobStatusUpdate` (`services/notify/notifier.go:86`). Every job status change already reaches that hook through the helpers in `services/actions/notify.go:16-152`.
  - When a job with a deployment reaches a done status, the notifier sets the deployment's final state with a conditional update and audits `deployment:complete` with the result:
    - `succeeded` or `failed` for a released deployment;
    - `cancelled` for one still awaiting, for example after a run cancel (US4-5).
  - Notifications are not transactional with the status change. If one is missed, the timer cron (R9) also reconciles deployments whose job is done but whose state is still `released` or `awaiting`.
- **Alternatives considered**: Hooking `UpdateRunJob` in `models`. That has no access to the audit service, because dependencies flow only from services to models.

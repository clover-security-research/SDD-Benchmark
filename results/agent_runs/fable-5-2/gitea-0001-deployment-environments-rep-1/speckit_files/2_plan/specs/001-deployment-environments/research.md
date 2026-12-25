# Phase 0 Research: Deployment Environments & Approval Gates

Findings come from reading this repository at commit `23836eb610` and from the GitHub and GitLab documentation linked under each decision. Nobody was available to answer questions; every choice below was made by the planning agent and the ones that need a human are repeated in [Open decisions for humans](#open-decisions-for-humans).

## Repository facts the design depends on

| Area | What exists today | Where |
|------|-------------------|-------|
| Job lifecycle | A job row is `Pending` while its `needs` are unfinished, `Blocked` while held, `Waiting` once a runner may take it. Jobs become `Waiting` in four places: `insertRunJob`, `ApproveRuns`, `jobStatusResolver.resolve`, `execRerunPlan` | `services/actions/run.go`, `approve.go`, `job_emitter.go`, `rerun.go` |
| Runner pickup | `claimJobForRunner` claims a `Waiting` job inside one transaction and already parses its payload (`job.ParseJob()`) | `models/actions/task.go` |
| Secrets for a task | `GetSecretsOfTask` returns only the auto tokens for fork pull requests (unless `pull_request_target`), otherwise owner + repo secrets, then narrows them for reusable-workflow children | `models/secret/secret.go` |
| Variables for a task | `GetVariablesOfRun` (global < owner < repo) is used both server-side for expressions and for the runner payload | `models/actions/variable.go`, `services/actions/task.go` |
| Workflow parsing | `environment` is an accepted job key (`validate.go`) but `jobparser.Job` has no field for it, so the value is dropped when the single-job payload is re-marshalled | `modules/actions/jobparser/model.go` |
| Fork approval | Run-level `NeedApproval` / `ApprovedBy`, released by `ApproveRuns` (needs Actions write access) | `models/actions/run.go`, `services/actions/approve.go` |
| Run attempts | Every re-run creates an `ActionRunAttempt` with its own `TriggerUserID`; jobs are cloned per attempt | `models/actions/run_attempt.go`, `services/actions/rerun.go` |
| Audit log | `audit_event` table, actions registered with `define("a:b:c", template)`, family filter is `LIKE 'prefix:%'`, prefixes of two or more segments are selectable. `audit.Record` is **best effort**: it logs and swallows insert errors, and writes nothing unless `[audit] RECORD_OUTPUT = database` (default `disabled`). Events older than `[audit] RETENTION_DAYS` (default 30) are pruned by cron | `models/audit`, `services/audit`, `modules/setting/audit.go` |
| Outbound restrictions | `egress.NewWebhookPolicy()` builds the transport used for webhook delivery from `[security] EGRESS_MODE` and `[webhook] ALLOWED_HOST_LIST`; the policy also offers `CheckHost` | `modules/egress`, `services/webhook/deliver.go` |
| Job tokens | A request authenticated with a job token carries the `gitea-actions` system user; `user_model.GetActionsUserTaskID` identifies it. Such tokens pass `reqRepoWriter(unit.TypeActions)` when the job has `actions: write` | `models/user/user_system.go`, `services/auth/oauth2.go`, `routers/api/v1/api.go` |
| API layout | Repo Actions secrets/variables/runners are registered through `addActionsRoutes` behind `reqRepoAdmin()`; run endpoints live under `/repos/{owner}/{repo}/actions/runs/{run}` | `routers/api/v1/api.go` |
| Migrations | Latest is 369 in `modelmigration/v29` | `modelmigration/migrations.go` |
| Cron | Actions tasks are registered in `services/cron/tasks_actions.go`; the schedule starter already runs `@every 1m` | same |
| Mail | Workflow-run mails exist | `services/mailer/mail_workflow_run.go` |

## Decisions

### D1. Where environment secrets and variables are stored

- **Decision**: Two new tables, `action_environment_secret` and `action_environment_variable`, keyed by `environment_id`. The existing `secret` and `action_variable` tables are not touched.
- **Rationale**: Every existing query on `secret` selects by `owner_id`/`repo_id` only. Adding an `environment_id` column there would hand environment secrets to every job of the repository unless each existing query were changed, a fail-open hazard for SC-001. Separate tables make "no environment, no environment secret" the default.
- **Alternatives considered**: `environment_id` column on `secret`/`action_variable` (less code, rejected for the reason above and because it needs the unique index rebuilt); a third `BelongingScope` kind (same hazard).

### D2. Where the gate is enforced

- **Decision**: One function, `evaluateEnvironmentGate`, in `services/actions`, called at each of the four places a job can become `Waiting`. A job that targets an environment stays `Blocked` until its deployment is `released`. Two independent backstops do not rely on those call sites:
  1. `claimJobForRunner` refuses to claim a job whose parsed payload declares an environment unless `deployment_id` points at a `released` deployment (FR-007).
  2. `GetSecretsOfTask` and the task's variables add environment values only from the environment of the job's own `released` deployment (FR-006).
- **Rationale**: The status transition is spread over four functions; a missed or future fifth site must leave a job stuck, never leak a secret or start ungated. Reusing `Blocked` keeps commit statuses, the job queue, cancellation and `CancelAbandonedJobs` working unchanged.
- **Alternatives considered**: A new `Status` value for "awaiting deployment approval" (touches every status switch, the runner protocol mapping and the UI for little gain; the deployment row already carries the reason); gating only at pickup (reviewers would be notified only once a runner polls).

### D3. Resolving the environment name

- **Decision**: Add `RawEnvironment yaml.Node` to `jobparser.Job`. Accept `environment: <name>` and `environment: {name, url}` as GitHub does. The name is evaluated once, when the job's `needs` are done and its `if` passed, with the same expression context used for job-level concurrency, then stored on the deployment and never re-evaluated. Lookup is case-insensitive: repository environments first, then the owning organisation's.
- **Rationale**: FR-011, the "expression" edge case, and the existing evaluation point in the resolver.
- **Alternatives considered**: Resolve at run creation (cannot use `needs` outputs or matrix values).
- **Prior art**: <https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax#jobsjob_idenvironment>

### D4. Unknown environment

- **Decision**: The job fails with a job error summary naming the environment (`upsertJobErrorSummary`, key `environment`). Nothing is created.
- **Rationale**: FR-010. GitHub auto-creates; the spec deliberately does not.

### D5. Deployment granularity

- **Decision**: One `action_deployment` row per (run, run attempt, environment). All jobs of that attempt that target the environment point at it through `action_run_job.deployment_id`, so one decision covers them. A re-run always creates a new deployment row for the new attempt; when FR-027 holds it is created already `released` with `release_reason = carried_over` and `carried_over_from_id` set.
- **Rationale**: FR-019, the "several jobs target the same environment" edge case, and the fact that the commit of a run never changes. A fresh row per attempt keeps every release explicit and auditable.
- **Alternatives considered**: One row per job (N approvals for a matrix); one row per run reused across attempts (the release state would have to be reset in place, losing history).

### D6. Who may approve, and counting

- **Decision**: Eligibility is computed at decision time and again at release time: the user is a configured reviewer (directly or through a team of the owning organisation), has write access to the repository's Actions unit, is not the run's `TriggerUserID` and not the `TriggerUserID` of any attempt of that run up to the deployment's attempt, and is a real user (not the `gitea-actions` job-token user). Reviews are unique per (deployment, user). Release requires `required_approvals` distinct currently-eligible approvers.
- **Rationale**: FR-015 to FR-018 and the "reviewer removed mid-approval" edge case.
- **Prior art**: GitHub offers this as the optional `prevent_self_review` (<https://docs.github.com/en/rest/deployments/environments>); GitLab blocks the pipeline triggerer by default and counts a user once even when in several approver groups (<https://docs.gitlab.com/ci/environments/deployment_approvals/>). GitHub allows at most six reviewers and needs one approval; the spec asks for a configurable count N, as GitLab has.

### D7. Wait timer, expiry and the one-minute promise

- **Decision**: `action_deployment.wait_until` is set when the deployment is created. A new cron task `actions_deployments` (`@every 1m`) re-evaluates held deployments whose timer has elapsed, expires those older than 30 days, and re-emits the affected runs. Approvals, gate decisions and break-glass re-evaluate immediately in their own request.
- **Rationale**: FR-023, FR-026, SC-007; the same cadence as the existing schedule starter.
- **Alternatives considered**: Per-deployment timers in memory (lost on restart, wrong in multi-instance setups).

### D8. Branch and tag policy

- **Decision**: A list of `{type: branch|tag, pattern}` rows per environment, matched with `modules/glob` using `/` as separator against the run's `Ref` (as protected branches do). An empty list allows everything. For pull-request runs the ref is `refs/pull/N/head`, which matches no branch or tag pattern, so a policy-restricted environment refuses them.
- **Rationale**: FR-024. Evaluated first, before reviewers are notified or the gate is called.
- **Prior art**: GitHub `deployment_branch_policy` with custom policies of type `branch` or `tag` (<https://docs.github.com/en/rest/deployments/branch-policies>).

### D9. Re-runs

- **Decision**: On re-run, a new deployment is created as carried over only if a previous deployment of the same run and environment exists with status `failed`, it was released no more than 24 hours ago, the environment's `rules_version` equals the one stored at that release, and no earlier deployment of this run to this environment `succeeded`. `rules_version` is an integer on the environment that is incremented by every change to reviewers, approval count, timer, branch policy or gate. Otherwise the deployment starts held.
- **Rationale**: FR-027, FR-028. A version counter is cheaper and less error-prone than comparing rule snapshots.

### D10. Audit entries that must not be lost

- **Decision**: Add `audit.RecordRequired`, which returns the insert error instead of logging it, and call it inside the same `db.WithTx` as every decision that releases or ends a deployment (approve that completes N, reject, gate result, carried-over release, break-glass, expiry, branch refusal, release with no rules). Other environment events use the existing best-effort `audit.Record`. With `[actions] ENVIRONMENTS = true` and `[audit] RECORD_OUTPUT = disabled`, Gitea refuses to start with a message naming both settings.
- **Rationale**: FR-036 and user story 3 scenario 5. The existing recorder cannot provide this: it swallows errors and is off by default.
- **Alternatives considered**: Always writing environment events even when the audit log is disabled (overrides an administrator's explicit setting and writes to a log nobody can see); silently disabling the feature (deploy jobs would run without their secrets and without any gate).

### D11. Audit event family

- **Decision**: New actions under `actions:environment:…` (see [contracts/audit-events.md](contracts/audit-events.md)). Scope is the repository for repository environments and for every deployment; the organisation for changes to organisation environments. `environment_level` (`repository` or `organization`) is always in the metadata.
- **Rationale**: FR-034, FR-035. `ActionFilters` already exposes any two-segment prefix, so `actions:environment` becomes selectable without new filter code.
- **Actor**: user events use the signed-in user. Timer, expiry and completion use the `gitea-actions` system user with origin `system`. Gate decisions use the same system user plus `via: external-gate` and the caller's IP address.

### D12. External gate

- **Decision**:
  - One gate per environment: a URL and an optional signing secret (stored encrypted, write-only).
  - The URL is checked with `egress.NewWebhookPolicy().CheckHost` when saved and the request is sent through that policy's transport, so resolution-time checks also apply (FR-030).
  - Requests are sent from a `modules/queue` worker, up to three attempts. Body and headers are in [contracts/external-gate.md](contracts/external-gate.md); the body is signed like webhooks (`X-Gitea-Signature`, HMAC-SHA256).
  - Each request carries a 256-bit random credential. Only its SHA-256 hash is stored. It is valid for one deployment, consumed by the first valid decision with a conditional `UPDATE`, and void once the deployment leaves `waiting`.
  - Callback: `POST /api/v1/actions/deployment_gates/{deployment_id}` with the credential in the `X-Gitea-Deployment-Gate-Token` header. It needs no user token, so it is registered outside `reqToken()` and outside the repository group (a private repository would otherwise answer 404 before the credential is looked at). Every refusal returns the same 401.
  - A refused attempt that names an existing held deployment is audited against it. Attempts naming no held deployment are only logged.
- **Rationale**: FR-029 to FR-033, SC-010.
- **Alternatives considered**: GitHub's shape, `POST /repos/{owner}/{repo}/actions/runs/{run_id}/deployment_protection_rule` authenticated as a GitHub App (<https://docs.github.com/en/rest/actions/workflow-runs>): Gitea has no app identity to bind the caller to, and this is exactly the run-ID-only callback the spec rejects. Credential in the `Authorization` header: the API auth middleware would try to interpret it as a user token.

### D13. Break-glass

- **Decision**: `POST …/deployments/{id}/break-glass` (web and API), allowed only when `doer.IsAdmin`, requires a non-empty reason, only for `waiting` deployments. It records which of reviewers, timer and gate were outstanding, releases, voids the gate credential, writes the audit entry in the same transaction and mails reviewers and repository admins. Branch-policy refusals are final and cannot be bypassed.
- **Rationale**: FR-037, FR-038.

### D14. Notifications

- **Decision**: Two new `notify.Notifier` methods, `DeploymentAwaitingApproval` and `DeploymentBreakGlass`, implemented by the mailer (reusing the workflow-run mail infrastructure and the user's Actions e-mail preference). The pending deployment is also shown on the run page and the environment page.
- **Rationale**: FR-020, FR-038. The in-app notification inbox is modelled around issues, pull requests and commits; extending it is a larger change than this feature needs.
- **Alternatives considered**: New notification source type for the inbox (deferred; see open decisions).

### D15. Organisation environments

- **Decision**: Same `action_environment` table with `owner_id` set and `repo_id = 0`, mirroring how `secret` distinguishes levels. Managed by organisation owners under organisation settings and `/orgs/{org}/actions/environments`. Resolution never merges: the first match by name wins and only that row's rules, secrets and variables are used. Reviewer teams must belong to the organisation that owns the repository.
- **Rationale**: FR-004, FR-011, FR-012.
- **Limit**: user-owned repositories have repository environments only.

### D16. API shape

- **Decision**: Follow GitHub's paths and field names where the behaviour matches, add Gitea-only fields where it does not. Full list in [contracts/rest-api.md](contracts/rest-api.md). Secret values are sent as plain `data`, like the existing Gitea secret endpoints, not GitHub's sealed-box format. All state-changing environment and deployment endpoints reject the job-token user explicitly.
- **Rationale**: `docs/guidelines-backend.md` (GitHub compatibility), FR-039 to FR-041.
- **Deviations from GitHub, on purpose**: `required_approvals` (GitHub: always 1); no `prevent_self_review` (always on, FR-016); the review endpoint takes `deployment_ids` for bulk approval per environment and answers per item (FR-022); the gate callback (D12).

### D17. Feature switch

- **Decision**: `[actions] ENVIRONMENTS` (bool, default `false`). When off: the `environment` key is ignored exactly as today, no deployment rows are created, no environment secret or variable is delivered, settings pages and API routes answer 404, existing rows are kept.
- **Rationale**: FR-042, SC-011, "feature switched off" edge case.

### D18. Cancellation, deletion and clean-up

- **Decision**: Cancelling a run or job ends its `waiting` deployments as `cancelled`. Deleting an environment cancels its `waiting` deployments, fails their jobs' gate and deletes its secrets, variables, reviewers and branch policies; finished deployment rows keep the denormalised environment name. Deleting a run (`DeleteRun`, `CleanupOldRuns`) deletes its deployments, reviews and gate requests with it. Deleting a repository or organisation deletes its environments.
- **Rationale**: Edge cases in the spec; consistency with how other run children are removed.

### D19. "Changes since the last successful deployment"

- **Decision**: The run page links to the existing compare view between the commit of the latest `succeeded` deployment of that environment in the repository and the deployment's commit, or says this is the first deployment.
- **Rationale**: FR-021 with no new diff code.

## Open decisions for humans

These were decided so planning could finish. Each changes behaviour that an operator or Product would notice.

1. **Startup failure when environments are enabled without the audit log (D10).** Chosen to satisfy FR-036. The alternative is to force-record environment events regardless of `RECORD_OUTPUT`.
2. **Audit retention.** `[audit] RETENTION_DAYS` defaults to 30, so by default the audit log cannot answer SC-003 for a deployment older than a month; the quarterly review in user story 3 needs a longer retention. The plan documents this next to the new setting and does not change the default. Deployment history in the feature's own tables is unaffected by audit retention but is removed with its run after `[actions] RUN_RETENTION_DAYS` (default 400).
3. **Release numbers.** The spec speaks of 1.28 and 1.29; the newest migration directory in this checkout is `modelmigration/v29`. The plan targets whatever release is current and keeps the spec's two delivery phases.
4. **Reviewer notification is e-mail only (D14).**
5. **Recording refused gate callbacks (D12).** The spec wants attempts recorded; the endpoint is unauthenticated by nature, so anyone who can guess a held deployment's ID can add audit entries to that repository. Whether to rate-limit or cap them was not decided.
6. **Pull-request runs and branch policies (D8).** A policy-restricted environment refuses every pull-request run. GitHub behaves the same way for the merge ref.

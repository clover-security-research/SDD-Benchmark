# Phase 0 Research: Deployment Environments & Approval Gates

**Date**: 2026-12-25 | **Spec**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md)

Nobody was available to answer questions, so every open point below was decided here. Each finding about the existing code was checked against this checkout; file references are given so they can be re-checked.

## 1. What already exists in the repository

| Area | Finding | Where |
|------|---------|-------|
| Workflow parsing | `environment` is an accepted job key but `jobparser.Job` has no field for it, so it is dropped from the stored job payload and ignored today. | `modules/actions/jobparser/validate.go`, `modules/actions/jobparser/model.go` |
| Job scheduling | A job becomes runnable (`StatusWaiting`) in four places: run creation, fork-PR approval, re-run, and the job emitter's resolver. Only `StatusWaiting` jobs with no task are handed to runners. | `services/actions/run.go` (`insertRunJob`), `approve.go`, `rerun.go`, `job_emitter.go`, `models/actions/task.go` |
| Re-runs | A re-run creates a new `ActionRunAttempt` and new `ActionRunJob` rows. The same logical job keeps its `AttemptJobID` across attempts. | `services/actions/rerun.go`, `models/actions/run_job.go` |
| Secrets | One `secret` table keyed by (owner, repo, name). `GetSecretsOfTask` builds the map sent to the runner and already withholds secrets from fork pull requests unless the trigger is `pull_request_target`. | `models/secret/secret.go` |
| Variables | `GetVariablesOfRun` is run-wide and is used both for server-side expression evaluation and for the runner task. | `models/actions/variable.go`, `services/actions/task.go` (`buildRunnerTask`) |
| Audit log | `audit_event` table with action, actor, credential, impersonator, scope, metadata JSON, origin, IP, time. Action names are colon-separated and every prefix of two or more parts is automatically a selectable filter family. | `models/audit/`, `services/audit/` |
| Audit writes | `audit.Record` is best effort: it logs and swallows insert errors, and writes nothing when `[audit] RECORD_OUTPUT` is `disabled` (the default). | `services/audit/event.go`, `modules/setting/audit.go` |
| Audit retention | A daily cron task deletes events older than `[audit] RETENTION_DAYS` (default 30) and leaves no trace of doing so. | `services/cron/tasks_extended.go`, `models/audit/audit_event.go` |
| Outbound restrictions | `modules/egress` builds per-usage policies. Webhooks use `egress.NewWebhookPolicy()`, which applies `[security] EGRESS_MODE` and `ALLOWED_HOST_LIST`, checks at dial time, and offers `CheckHost` for validation. | `modules/egress/policies.go`, `services/webhook/deliver.go` |
| Workflow credentials | A job's automatic token authenticates as the `gitea-actions` user (ID -2) carrying its task ID; `user_model.GetActionsUserTaskID` identifies it. | `models/user/user_system.go` |
| Impersonation | Instance admins can act as another user in the web UI and with API `sudo`; the admin is available from `audit.ImpersonatorFromContext`. | `routers/common/auth.go`, `routers/api/v1/api.go` |
| Abandoned jobs | A cron task cancels `Waiting`, `Blocked` and `Pending` jobs not updated for `ABANDONED_JOB_TIMEOUT` (default 24 hours). | `services/actions/clear_tasks.go` |
| Glob matching | Branch protection compiles rule names with `gobwas/glob` using `/` as separator. | `models/git/protected_branch.go` |
| Job errors | `upsertJobErrorSummary` attaches a markdown error to a job and is how invalid `runs-on` and `concurrency` fail a job today. | `services/actions/helper.go` |
| Migrations | Live in `modelmigration/`; the latest is 369 in `modelmigration/v29`. | `modelmigration/migrations.go` |
| Constitution | `.specify/memory/constitution.md` is the unfilled template. | — |

## 2. Prior art

Checked on 2026-12-25 against the GitHub REST documentation (`/rest/deployments/environments`, `/rest/actions/workflow-runs`) and the GitLab deployment approvals documentation.

- **GitHub**: environments are managed with `GET/PUT/DELETE /repos/{owner}/{repo}/environments/{environment_name}`. The body carries `wait_timer` (0–43200 minutes), `prevent_self_review`, `reviewers` (`type` `User`/`Team` and `id`) and `deployment_branch_policy`. Pending deployments are read with `GET .../actions/runs/{run_id}/pending_deployments` and decided with `POST` on the same path using `environment_ids`, `state` (`approved`/`rejected`) and `comment`. Custom protection rules report to `POST .../actions/runs/{run_id}/deployment_protection_rule` and are authenticated as the GitHub App that owns the rule. GitHub has no required-approval count (any one reviewer suffices) and self-review prevention is optional.
- **GitLab**: approvals are per deployment, each user approves once even when in several approver groups, rules carry a required-approval count, and the pipeline triggerer cannot approve unless a setting allows it.

The specification already follows GitLab on per-deployment approval, counting and self-approval, and GitHub on naming. The API below keeps GitHub's paths and field names where the behaviour is the same and deviates only where the specification demands it.

## 3. Decisions

### D1. Where the gate sits in the scheduler

- **Decision**: A job that declares `environment` is never started inline. Run creation, fork-PR approval and re-run leave it `StatusBlocked`; the job emitter's resolver is the only place that may move it to `StatusWaiting`, and it does so only after the environment gate reports the deployment as released. The gate runs after `needs` and `if` are resolved and before the job enters its concurrency group or takes a `max-parallel` slot.
- **Rationale**: One release point instead of four removes the risk of an unguarded path. The resolver already re-evaluates blocked jobs on every pass, already has `needs` outputs (so an environment name given by an expression can be resolved when the run reaches the job), and already fails jobs with an error summary.
- **Alternatives considered**: Guarding each of the four start sites (easy to miss one, now or in future changes). Gating only when the runner picks the task (the job would show as queued, and concurrency groups would be entered before approval).

### D2. How a held job is represented

- **Decision**: The job keeps the existing internal status `StatusBlocked`. `awaiting_approval` is the state of the job's **deployment** record and is what the run view, the environment page and the API show for that job.
- **Rationale**: `Status` values mirror runner results and feed run aggregation, queue pickup, cancellation and commit statuses. `Blocked` already means "cannot start yet" everywhere. A new status would have to be handled in all of those places for no behavioural gain.
- **Alternatives considered**: A new `StatusAwaitingApproval` constant.

### D3. Second enforcement point for secrets and variables

- **Decision**: Environment secrets and variables are added to a runner task only when the task's job has a deployment in state `proceeding` for the current attempt, and they are loaded by the deployment's stored environment ID, never by name. This check is independent of D1.
- **Rationale**: G1 must hold even if a scheduling bug lets a job start. Loading by ID enforces FR-014: a repository environment that shadows an organisation environment can never receive the organisation's values.
- **Alternatives considered**: Trusting the scheduler gate alone.

### D4. Storage of environment secrets and variables

- **Decision**: New tables `action_environment_secret` and `action_environment_variable`, encrypted and validated like existing secrets and variables.
- **Rationale**: Every existing query on `secret` and `action_variable` selects by owner and repository. Adding an environment column to those tables would make each of those queries a potential leak unless it was changed to exclude environment rows. Separate tables make that mistake impossible.
- **Alternatives considered**: An `environment_id` column on the existing tables with a widened unique index.

### D5. What a deployment is

- **Decision**: One `action_deployment` row per job row that reaches a defined environment, so one per (run, attempt, job, environment, commit). Matrix combinations are separate jobs and therefore separate deployments. Approvals, gate requests and break-glass records reference the deployment ID.
- **Rationale**: FR-011. The job row is already unique per attempt, so a decision can never be applied to another job, environment or attempt.

### D6. Self-approval and impersonation

- **Decision**: A reviewer is excluded when they are the trigger user of the run **or** of the attempt being deployed. Approving, rejecting and break-glass are refused when the request is made through an impersonated session or API `sudo`.
- **Rationale**: A re-run is triggered by whoever pressed re-run, who may differ from the original author; excluding both keeps the review independent. Without the impersonation rule an instance admin could approve as a reviewer and so bypass both FR-019 and the break-glass reason.

### D7. "Write access" for reviewers

- **Decision**: Write access to the repository's Actions unit, the same permission that today allows running, re-running, cancelling and approving workflow runs.
- **Rationale**: It is the existing meaning of "can operate workflows in this repository" (`reqRepoActionsWriter`).

### D8. Rules in force at release

- **Decision**: The gate re-reads the environment and its rules inside the releasing transaction. Approvals are re-counted against reviewers eligible at that moment, the wait timer is computed from the deployment's hold time and the current timer value, and the environment must still exist and still belong to the repository or its current owner. Each protection-rule change increments the environment's `rules_version`.
- **Rationale**: Edge cases "rules changed while held", "reviewer removed mid-approval", "environment deleted while held", and a repository transferred away from the organisation that owns the environment.

### D9. Approval reuse on re-run

- **Decision**: When the gate creates a deployment for a re-run, it looks up the deployment of the same run, `AttemptJobID`, environment ID and commit in the previous attempt. Approval is reused only if that deployment was released by rules being satisfied with at least one approval (and an approved gate decision where a gate is configured), its job ended in failure, the environment's `rules_version` is unchanged, every counted approver is still eligible, and the newest approval is at most 24 hours old. A reused deployment points at the deployment that holds the original approvals, so a chain of re-runs always measures the 24 hours from the real approval. The branch policy is evaluated first, on every re-run. The wait timer is not repeated for a reused approval.
- **Rationale**: FR-030 to FR-032.

### D10. Branch and tag policy

- **Decision**: Patterns are stored per environment with a kind (`branch` or `tag`) and matched with the same glob library and separator as branch protection. A run matches only if its ref is a branch or tag ref and its event is not a pull-request event; anything else fails the job immediately.
- **Rationale**: FR-028 and the assumption that a pull request reference never satisfies a branch policy, independent of which ref the run records.

### D11. Timers, expiry and other time-driven transitions

- **Decision**: A cron task `check_environment_deployments`, every minute, re-emits runs whose deployments have an elapsed timer, fails deployments past the 30-day holding period or past the gate's waiting period, retries undelivered gate requests, and completes deployments whose job finished without the notifier firing. Held deployments are excluded from the abandoned-job cancellation.
- **Rationale**: The emitter is event driven and nothing else wakes it when time passes. Without the exclusion, the abandoned-job task would cancel every held deployment after 24 hours.
- **Alternatives considered**: Per-deployment delayed queue items (no existing delayed-queue facility).

### D12. Audit entries that cannot be lost

- **Decision**: Add `audit.RecordStrict`, which returns an error when the entry cannot be written, including when audit recording is disabled. Every environment state change runs in one database transaction together with its audit entry. The feature switch only takes effect when `[audit] RECORD_OUTPUT = database`; otherwise the feature stays off and an error is logged at start-up. Refused attempts are recorded outside the refused transaction.
- **Rationale**: FR-048. The existing `Record` deliberately never fails the caller, which is the opposite of what is required here.

### D13. Audit action names and linking

- **Decision**: All actions are named `actions:environment:…`, which makes `actions:environment` (and `actions:environment:deployment`) selectable filter families with no change to the filter code. Entries are scoped to the repository (organisation for organisation environment definitions) and carry `environment`, `environment_id`, `deployment_id`, `run_id`, `job`, `commit` and `ref` in metadata; messages name the environment, the deployment and the short commit. The full list is in [contracts/audit-events.md](contracts/audit-events.md).
- **Rationale**: FR-043 to FR-046 with the existing event shape; `deployment_id` links one deployment's entries.

### D14. Audit retention

- **Decision**: The retention task records a `system:audit:prune` entry stating the cut-off time and the number of entries removed whenever it removes any. Deployment history is stored in the deployment tables and is not affected by audit retention. Documentation states that `RETENTION_DAYS` must cover the period auditors need (SC-003 implies at least a quarter).
- **Rationale**: FR-047 requires removal by retention to be detectable. Nothing else can remove entries: there is no edit or delete route for audit events.
- **Alternatives considered**: Exempting environment entries from retention (overrides an administrator's explicit retention choice).

### D15. External gate requests

- **Decision**: Sent with an HTTP client built from `egress.NewWebhookPolicy()`; the address is validated with the same policy when saved and is checked again at dial time. Only `http` and `https` are accepted, redirects are not followed, and the response body is discarded. The settings page shows only delivered or failed. The JSON body is signed with HMAC-SHA256 in `X-Gitea-Signature` using a per-environment signing secret that Gitea generates and shows once; the body carries a delivery ID and timestamp and no secret or variable values.
- **Rationale**: FR-033 to FR-036. Not following redirects and discarding the body prevents the gate from being used to read internal services.

### D16. External gate decision

- **Decision**: `POST /api/v1/repos/{owner}/{repo}/actions/runs/{run}/deployment_protection_rule`, authorised only by the header `X-Gitea-Gate-Token`. The token is 32 random bytes, sent once in the gate request, stored only as a SHA-256 hash, bound to one gate request (one deployment), compared in constant time, consumed by a conditional update on first valid use, and invalid after the gate's waiting period. Session cookies, access tokens and workflow tokens are not accepted on this route. Refused attempts are audited, at most once per deployment, origin address and minute.
- **Rationale**: FR-037 to FR-039. A custom header cannot be set by a link, a page load or a cross-site form, and is not written to access logs as a URL would be. The path follows GitHub's name for the same operation. The audit cap keeps an unauthenticated endpoint from being used to flood the audit log.
- **Alternatives considered**: `Authorization: Bearer` (collides with the API's own token parsing). Token in the URL (logged). Callback authenticated by a user access token (a long-lived credential in the external system, which the feature exists to remove).

### D17. Break-glass

- **Decision**: `POST .../actions/runs/{run}/pending_deployments/{deployment_id}/force` and a matching web action, for instance administrators acting as themselves, with a mandatory reason. It releases that deployment only, records release kind `break_glass` with the bypassed rules, writes its own audit action and notifies the environment's reviewers and the repository's admins. An API token must also carry the admin write scope.
- **Rationale**: FR-040 to FR-042.

### D18. API shape

- **Decision**: See [contracts/rest-api.md](contracts/rest-api.md). Environment management follows GitHub (`PUT` creates or updates). Gitea additions: `required_approvals`, `branch_patterns`, `tag_patterns`, `external_gate`. Review is `POST .../pending_deployments/{deployment_id}` rather than GitHub's `environment_ids` list.
- **Rationale**: Repository guideline to follow the GitHub API unless there is a reason. The reasons for deviating: GitHub has no approval count; one atomic save gives one audit entry per rule change; FR-011 and FR-049 require a decision to name one deployment.

### D19. Feature switch and limits

- **Decision**: One new option `[actions] ENVIRONMENTS_ENABLED = false`. The 30-day holding period, 30-day maximum timer and 24-hour reuse period are constants.
- **Rationale**: FR-001. Each new option also needs documentation in a second repository, and the specification fixes these values.

### D20. Environment names

- **Decision**: Up to 255 characters, compared case-insensitively through a stored lower-case name, not renameable. Names containing control characters or `/` are refused.
- **Rationale**: FR-002. The name is a path segment in routes; renaming would break the link between history and workflows, and GitHub does not offer it either.

### D21. Server-side expressions

- **Decision**: Environment variables are delivered to the runner task only. Expressions that Gitea evaluates itself before a job starts (`if`, `concurrency`, matrix, the environment name) see the run's ordinary variables.
- **Rationale**: Those expressions are evaluated before the deployment is released; making environment variables visible there would release them before the rules are satisfied (FR-013).

### D22. Notifications

- **Decision**: Two new notifier events, "deployment awaiting review" and "deployment released by break-glass", delivered by the mailer and the in-app notification list to the currently eligible recipients.
- **Rationale**: FR-024, FR-042; "existing notification channels" per the specification.

### D23. Fork pull requests

- **Decision**: The gate skips jobs of runs for which `GetSecretsOfTask` already withholds secrets (`IsForkPullRequest` and trigger not `pull_request_target`). No deployment row is created and the job runs as it does today.
- **Rationale**: FR-012, using the same condition as the existing secret rule so the two can never disagree.

### D24. Workflow-declared environment URL

- **Decision**: `environment: {name, url}` is accepted; only `name` is used. The URL shown for an environment is the one in its settings.
- **Rationale**: A workflow-provided URL is evaluated by the runner at the end of the job and is not needed by any requirement.

## 4. Open points for later confirmation

- The specification flags the gate address being subject to outbound restrictions as needing confirmation from Product and the security review. The plan implements the specification.
- The callback path in the PRD is not quoted in the specification; D16 defines it. If the PRD path differs, only the route changes.

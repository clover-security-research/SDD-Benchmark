# Research: Deployment Environments & Approval Gates

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Date**: 2026-11-26

Nobody was available to answer questions during planning, so each open point below was decided from the spec, the existing code, and prior art in GitHub and GitLab. Every decision follows goal G6 from the spec: the feature must give nobody new access, and approvals must be real independent reviews.

## Codebase facts the design depends on (verified)

| Fact | Where |
|------|-------|
| The job YAML model has no `environment` field. `validate.go` accepts the key, but `Job.Marshal` drops it when the single-job payload is stored, so the stored payload never contains it today. | `modules/actions/jobparser/model.go` (`type Job`), `validate.go:121` |
| A job leaves `Blocked`/`Pending` for `Waiting` in four places: run insert, the job emitter resolver, fork-run approval, and rerun. Runners only pick up `Waiting` jobs with `task_id = 0`. | `services/actions/run.go:207,283`, `job_emitter.go:657`, `approve.go:118`, `rerun.go:289,316`, `models/actions/task.go:280,393` |
| A run insert already has a post-commit `EmitJobsIfReadyByRun` hook (`needPostCommitEmit`). | `services/actions/run.go:182` |
| Secrets are built per task in `GetSecretsOfTask` (owner, then repo, then reusable-workflow scoping). Fork pull-request runs get only tokens unless the event is `pull_request_target`. Variables come from `GetVariablesOfRun` (global, then owner, then repo). | `models/secret/secret.go:155`, `models/actions/variable.go:134`, `services/actions/task.go:buildRunnerTask` |
| Repo-level `secret` rows use `OwnerID=0, RepoID=x`. Several existing query paths assume that only owner and repo scopes exist. | `models/secret/secret.go` |
| Audit actions are registered with `define("family:...")`, and every `a:b` prefix is a selectable filter. The `actions:` family already exists. The actor is a user `EntityRef`, and `ActorCredential` records the credential used. Audit logging is off by default (`[audit] RECORD_OUTPUT = disabled`). Retention is `[audit] RETENTION_DAYS`. | `models/audit/action.go`, `services/audit/event.go`, `modules/setting/audit.go` |
| Outbound HTTP egress goes through `modules/egress` policies (`EGRESS_MODE`, `ALLOWED_HOST_LIST`). Webhooks use `egress.NewWebhookPolicy().NewHTTPTransport()`, and migrations check the host at save time with `CheckHostIPs`. | `modules/egress/policies.go`, `services/webhook/deliver.go:277`, `services/migrations/migrate.go:86` |
| Runner task tokens are stored as hash + salt + last eight characters. | `models/actions/task.go` (`GenerateAndFillToken`) |
| Pull-request runs record `refs/pull/N/head` as `ActionRun.Ref`. `pull_request_target` runs record the base branch. | `services/actions/notifier.go`, `models/issues/pull.go:417` |
| Glob matching for protected tags and branches uses `gitea.dev/modules/glob`. | `models/git/protected_tag.go` |
| Actions cron jobs are registered in `services/cron/tasks_actions.go`. | — |
| Actions email preference: `SettingsKeyEmailNotificationGiteaActions`. Mail templates live under `templates/mail/repo/actions/`. | `services/mailer/mail_workflow_run.go` |
| Gitea has no deployment or environment concept yet. The next migration number is 370 (`modelmigration/v29`). | `modelmigration/migrations.go:448` |

## Prior art

- **GitHub Actions environments**: protection rules for required reviewers (up to 6, any one approves), a "prevent self-review" flag, a wait timer (up to 30 days), and deployment branch and tag policies. Environment secrets and variables take precedence over repository ones. Re-runs need approval again. Admins can "bypass protection rules". The REST API has `/repos/{o}/{r}/environments[/{name}]`, `.../deployment-branch-policies`, `.../environments/{name}/secrets|variables`, `/actions/runs/{id}/pending_deployments` (GET, and POST with `environment_ids`, `state`, `comment`) and `/actions/runs/{id}/approvals`. Custom deployment protection rules send a `deployment_protection_rule` webhook with a callback URL, and the app answers with `state` and `comment`.
- **GitLab protected environments**: deploy access levels, `required_approval_count`, and approval rules per user, group or role. The user who triggered a deployment cannot approve it by default. Deployment approvals are made with `POST /projects/:id/deployments/:deployment_id/approval {status, comment}`. Group-level protected environments are inherited by projects.

Where these products differ, the decisions below choose the stricter option, as G6 requires.

## Decisions

### D1. Feature switch

- **Decision**: Add an `[actions] ENABLE_ENVIRONMENTS = false` option in app.ini, read into `setting.Actions.EnableEnvironments`. While it is false, the `environment:` key is ignored, settings pages and API routes return 404, and stored configuration is kept.
- **Rationale**: FR-001 asks for an instance setting that is off by default. Actions options already live in the `[actions]` section, and a file option fits a feature that is not yet stable.
- **Alternatives**: A runtime admin setting in the database (`modules/setting/config`). Rejected because no other Actions feature switch works that way, and it would let the switch change while jobs are in progress.

### D2. Where environment secrets and variables are stored

- **Decision**: Use two new tables, `action_environment_secret` and `action_environment_variable`, keyed by `environment_id`. They reuse `modules/secret` encryption and the name validation in `services/secrets`.
- **Rationale**: Adding an `environment_id` column to `secret` and `action_variable` would mean every existing query (repo and org lists, `GetSecretsOfTask`, delete-by-ID handlers, doctor fixes) has to start filtering `environment_id = 0`. Any query that is missed would leak environment secrets to all jobs, which is exactly the G6 failure. With separate tables, no existing code path can read them.
- **Alternatives**: Reusing the existing tables with a new column. Rejected for the leak risk above.

### D3. Holding a job: status and chokepoint

- **Decision**: No new `Status` value is added. A job targeting an environment is held as `StatusBlocked` and has an `action_deployment` row in state `waiting`. All gating goes through one service function, `services/actions/environment_gate.go: gateJobEnvironment`, called by the job emitter resolver just before `PrepareToStartJobWithConcurrency`. The other start paths (run insert, rerun, fork-run approval) keep environment jobs `Blocked` (or `Pending` while needs are unfinished) and ask for a post-commit emit, so the emitter is the only place that gates. As a second line of defence, `claimJobForRunner` refuses to claim a job whose payload declares an environment unless its deployment is in state `approved`.
- **Rationale**: Adding a status value would ripple through the UI, API, commit statuses and runner result mapping. `Blocked` already means "ready but held by a rule" (concurrency, fork approval). One chokepoint plus a check at claim time stops any missed path from handing an ungated job to a runner (FR-011, SC-003).
- **Alternatives**: (a) A new `StatusAwaitingApproval`. Rejected for its broad impact, though the run page still shows "Waiting for approval" text taken from the deployment state. (b) Checking only at runner claim time. Rejected because a held job would then look runnable and break max-parallel accounting.

### D4. Resolving the environment name

- **Decision**: Add `RawEnvironment yaml.Node \`yaml:"environment,omitempty"\`` to `jobparser.Job`, including in `Clone`, so the stored payload keeps it. The name is accepted as a scalar or `{name, url}`. It is resolved when the gate runs, with the same expression context as job concurrency (`github`, `inputs`, `vars`, `needs`). Lookup is case-insensitive in the run's repository first, then its owner if the owner is an organisation. An unknown name, or one that evaluates to empty, fails the job with an error summary and creates no environment (FR-006, FR-007). `environment.url` from the job is parsed but not used in this version; the run page shows the environment's configured URL.
- **Rationale**: Resolving once, when the job is about to run, matches the spec's edge case. Reusing the concurrency evaluation path keeps expression handling consistent.
- **Alternatives**: Resolving when the run is created. Rejected because the name may depend on `needs` outputs.

### D5. Deployment record and "proceed exactly once"

- **Decision**: There is one `action_deployment` row per gated job row, with a unique index on `job_id`. Reruns clone a new job row, so they get a new deployment (FR-025). A deployment is released by two conditional updates in one transaction: the deployment `waiting → approved`, then the job `Blocked → Waiting`. Only the writer whose update affects one row continues. Approvals are inserted under a unique `(deployment_id, kind, actor_id)` index, so two concurrent approvals by different people are both recorded and the job is released once.
- **Rationale**: Follows the backend guideline to guard read-then-write with a conditional `UPDATE`. MSSQL has no `ForUpdate`.
- **Alternatives**: Row locks. Rejected because they don't work on MSSQL.

### D6. Reviewer eligibility and self-approval

- **Decision**: An eligible reviewer is a user listed directly, or an active member of a listed team in the environment's organisation, who currently has `CanRead(unit.TypeActions)` on the repository and is not blocked or prohibited from logging in. Eligibility is checked when the decision is submitted and again when the job is about to proceed. Approvals from users who are no longer eligible are ignored (spec edge cases, FR-012, FR-016). Self-approval prevention (on by default) excludes `run.TriggerUserID` and the latest attempt's `TriggerUserID` (the user who started the re-run) (FR-017). Saving is refused if `required_approvals` is greater than the number of users who could ever be eligible (listed users plus team members, de-duplicated) (FR-015). Any single eligible rejection rejects the deployment (FR-020).
- **Rationale**: These are the spec's G6 deviations. The access check on the Actions unit matches the read permission needed to open the run page.
- **Alternatives**: GitHub's "any one reviewer" without a count. Rejected because the spec asks for N approvals.

### D7. Branch and tag policy

- **Decision**: Each environment has a list of `{type: branch|tag, pattern}` entries, matched with `modules/glob` against `ActionRun.Ref`, but only when the ref starts with `refs/heads/` (branch) or `refs/tags/` (tag). Runs whose event is in the pull-request family (`pull_request`, `pull_request_target`, `pull_request_review*`, `pull_request_comment`) never match any branch or tag rule. When the list is empty, every ref is allowed. A refusal fails the job with the reason "branch not allowed for this environment", gives it no secrets, and is audited (FR-022, FR-023). Break-glass cannot override a refusal (FR-031).
- **Rationale**: FR-023 forbids matching on a PR's base or head name. `pull_request_target` records the base branch as its ref, but it is often used to check out untrusted head code, so it is excluded as well. That is stricter than GitHub, as G6 requires.
- **Alternatives**: GitHub's "protected branches only" mode. Not offered in this version; it can be expressed as explicit patterns.

### D8. Fork pull-request runs

- **Decision**: When `run.IsForkPullRequest` is true, environment secrets and variables are never injected, including for `pull_request_target` (FR-008). Protection rules are still evaluated as usual.
- **Rationale**: The spec requires it, and it is stricter than repository secrets, which `pull_request_target` does receive.

### D9. Injecting secrets and variables

- **Decision**: In `buildRunnerTask`, the deployment for the job is loaded. Only if its state is `approved` and the run is not a fork PR, the environment's secrets are added on top of the result of `GetSecretsOfTask`, and its variables on top of `GetVariablesOfRun`. Environment values take precedence (FR-009). Reusable-workflow `secrets:` scoping never forwards environment secrets: they apply only to the job that declares the environment. The `environment` key is not allowed on reusable-workflow caller jobs; `validate.go` already rejects it there.
- **Rationale**: Secrets are given out at the last possible moment, and only to the job that was gated (FR-008).

### D10. Wait timer, gate timeout, 30-day expiry and timely release

- **Decision**: Store `wait_until` on the deployment. Add a cron task, `actions_deployment_protection` (default `@every 15s`, configurable through the standard `[cron.*]` options), that (a) re-emits runs whose waiting deployments have reached `wait_until`, (b) rejects deployments whose gate timeout has passed, (c) rejects deployments held longer than 30 days, and (d) retries gate deliveries that are due. Each pass is a few indexed queries on `(status, wait_until)`, `(status, gate_deadline)` and `(status, created)`.
- **Rationale**: SC-005 requires a start within 30 seconds once the last rule is met. Approvals and gate decisions release the job right away (they emit synchronously). Only the timer depends on the sweep, so a 15-second interval keeps the worst case under 30 seconds.
- **Alternatives**: Delayed queue items. Rejected because Gitea's queues have no reliable delayed delivery that survives restarts.

### D11. External gate protocol

- **Decision**: When an environment has a gate URL, `gateJobEnvironment` creates an `action_deployment_gate` row with a 32-byte random decision token. Only its hash, salt and last eight characters are stored, following the runner-token pattern. The row is then pushed to a delivery queue. The outbound `POST` carries a JSON payload (repository, run, job, environment, commit, ref, triggering user, callback URL, decision token, expiry). It is signed with `X-Gitea-Deployment-Signature: sha256=<HMAC(gate_secret, body)>`, the same scheme as webhooks, and sent through `egress.NewWebhookPolicy().NewHTTPTransport()`. The gate URL is checked with `CheckHostIPs` when it is saved (FR-029). The external system answers with `POST /api/v1/actions/deployment-gates/decision`, sending `Authorization: Bearer <decision token>` and `{state: approved|rejected, comment}`. A decision is accepted only if the token's hash matches an unused, unexpired gate row whose deployment is still `waiting`. It is consumed by a conditional update (`used = false → true`). Every other attempt returns the same generic 404, is recorded as `actions:environment:gate:decision:refused`, and changes nothing (FR-027, FR-028). Delivery is retried up to 5 times with exponential backoff (1, 2, 4, 8, 16 minutes). If it still fails, or the timeout passes (default 24 hours, per environment, 1 minute to 30 days), the deployment is rejected (FR-030).
- **Rationale**: The token in the request body plus the HMAC signature together prove that the request came from this instance and that the decision belongs to this one deployment. Knowing a run ID is useless (FR-028). Reusing the webhook egress policy means a repo admin cannot use the gate to reach internal services.
- **Alternatives**: (a) The GitHub-style callback authorised by an app installation token. Gitea has no app installations. (b) A callback that includes the run ID. Rejected by the spec.

### D12. Break-glass

- **Decision**: Instance administrators (`Doer.IsAdmin`) only, from the run page (web) and nowhere else. A non-empty reason of up to 1024 characters is required. It releases a `waiting` deployment regardless of reviewers, wait timer and gate. It is refused when the job failed a branch-policy check, which is never in `waiting` state anyway. It writes a `break_glass` decision listing the rules it bypassed, plus an audit entry. The run page shows a red label on that job. When an admin is impersonating someone, the audit entry records the admin as impersonator automatically.
- **Rationale**: FR-031 and FR-032. There is no API endpoint for it, which keeps the attack surface small; Story 9 doesn't require one.

### D13. Audit trail

- **Decision**: Add actions to `models/audit/action.go` under `actions:environment:*`, as listed in [contracts/audit-events.md](contracts/audit-events.md). Deployment events use the repository as scope and carry metadata `environment`, `environment_id`, `deployment_id`, `run_id`, `job_id`, `commit_sha`, `ref` and `workflow`. Gate and system events use the existing Gitea Actions system user (ID −2) as actor, with `ActorCredential` set to `deployment-gate:<environment id>` or `system`. The audit table needs no schema change. Audit entries cannot be edited or deleted through any feature path; only `[audit] RETENTION_DAYS` removes them (FR-035). The deployment tables also keep a complete history of their own (FR-036), which still works when `[audit] RECORD_OUTPUT` is disabled. The settings page notes when audit recording is off.
- **Rationale**: Reuses the audit families from the recent `enhance(audit)` commits.
- **Alternatives**: Cryptographic hash chaining. Out of scope, as the spec states.

### D14. Notifications

- **Decision**: When a deployment enters `waiting` with reviewer rules, send an email to every eligible reviewer except the triggering user, unless the reviewer has turned Actions emails off (`SettingEmailNotificationGiteaActionsDisabled`). The email uses a new template, `templates/mail/repo/actions/deployment_review.tmpl`, and links straight to the run's review panel (SC-006: notification → run page → approve). The pending deployment is also listed on the environment page and in `GET .../pending_deployments`.
- **Rationale**: Gitea's in-app notifications only handle issues, PRs, commits and repositories. Email is the existing channel for Actions events.
- **Alternatives**: A new `NotificationSource`. Deferred because it would touch the whole notification UI.

### D15. Reviewer context (FR-019)

- **Decision**: The run page's review panel shows the commit, ref, triggering user, a link to `/runs/{run}/workflow` (the workflow file at that commit, which already exists), and a compare link `/{owner}/{repo}/compare/{last_success_sha}...{sha}`. The last success is the most recent `success` deployment in the same environment for this repository. If there is none, the panel says "No previous successful deployment". For re-runs, it lists earlier approvals for the same commit and environment (FR-025).

### D16. Organisation environments

- **Decision**: `action_environment` with `OwnerID=org, RepoID=0`. Only organisation owners can manage them, at `/org/{org}/settings/actions/environments` and `/api/v1/orgs/{org}/actions/environments`. If a repository has an environment with the same name, the repository one wins (FR-003). Repo admins can see inherited organisation environments read-only in the repository list (Story 6.3). Team reviewers must be teams of the owning organisation.

### D17. API shape

- **Decision**: Follow GitHub paths where they exist, and add Gitea endpoints where needed. See [contracts/api.md](contracts/api.md). Endpoints use the existing token scopes: `read:repository` for reads, and `write:repository` for changes and approve/reject. Approve/reject runs through the same service function as the web UI, so permissions, eligibility checks and audit entries are identical (FR-038). Deployment history is read-only at `GET /repos/{o}/{r}/deployments`. It mirrors GitHub's deployment list fields and adds Gitea fields (`state`, `run_id`, `job_id`, `decisions`).

### D18. Lifecycle and cleanup

- **Decision**: Deleting an environment rejects its waiting deployments with the reason "environment no longer exists", deletes its secrets, variables and reviewers, and keeps deployment rows (history keeps `environment_name`). Deleting a repository or organisation, or removing a user or team, removes their environment and reviewer rows through the existing delete paths (`models/repo` and `organization` deletion lists, `DeleteUser`). Run retention (`RUN_RETENTION_DAYS`) deletes deployments together with their runs. Cancelling a run moves its waiting deployments to `cancelled` and burns any unused gate token.

### D19. Edge cases deliberately not handled

- **Renaming an environment while a job is held**: the deployment references `environment_id`, so the hold continues under the new name. Nothing extra is needed.
- **Changing the feature switch while jobs are held**: if it is turned off, held deployments stay `waiting`. The 30-day expiry and run cancellation still clean them up, and nothing gets secrets because injection is skipped too. This is acceptable for an admin-only switch and is noted in the docs.

## Outstanding risks (for the security review named in the spec)

- Changing `jobparser.Job` affects stored payloads. Old payloads have no `environment`, so they behave as they do today.
- Before this feature, `environment:` was silently ignored. Repositories that already set it will see jobs fail with "environment not found" once an admin turns the feature on. The release note must mention this.

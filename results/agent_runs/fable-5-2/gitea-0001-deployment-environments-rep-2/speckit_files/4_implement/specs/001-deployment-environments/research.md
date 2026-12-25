# Phase 0 Research: Deployment Environments & Approval Gates

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

Nobody was available for clarification. Every open point below was decided here; the ones that change
product behaviour are repeated under [Decisions needing human review](#decisions-needing-human-review).

Findings marked *verified* were read in this checkout. Anything not verifiable locally is called out.

## 1. Codebase findings that shape the design

| Finding (verified) | Consequence |
|---|---|
| `modules/actions/jobparser/model.go` `Job` has no field for `environment:`; `validate.go` only accepts the key. The job payload stored in `ActionRunJob.WorkflowPayload` is re-marshalled from that struct, so the key is dropped today. | Add `RawEnvironment yaml.Node` to `jobparser.Job` (and `Clone`) so the declaration survives in every payload derived from it (rerun clones, matrix combinations, reusable-workflow children). |
| Jobs become `StatusWaiting` directly in three places (`insertRunJob` in `services/actions/run.go`, `execRerunPlan` in `services/actions/rerun.go`, `ApproveRuns` in `services/actions/approve.go`). Everything else (needs, matrix siblings, reusable children, concurrency waiters) is started by `jobStatusResolver.resolve` in `services/actions/job_emitter.go`. | Route every environment job through the resolver: the three direct sites leave such a job `StatusBlocked` and request an emitter pass. |
| `models/actions/task.go` `claimJobForRunner` is the only place a job is handed to a runner; it already parses the job payload. | Second, independent check there: a job that declares an environment is not claimable without a released deployment. |
| `services/actions/task.go` `buildRunnerTask` is the only place secrets (`secret_model.GetSecretsOfTask`) and variables (`actions_model.GetVariablesOfRun`) are assembled for a runner. | Environment secrets and variables are merged there and nowhere else. |
| `secret` and `action_variable` are unique on `(owner_id, repo_id, name)` and every existing query filters on those two columns only. | Environment values go into separate tables (see §3). |
| A rerun inserts new `ActionRunJob` rows for a new `ActionRunAttempt`; `AttemptJobID` is stable for the same logical job across attempts; `ActionRunAttempt.TriggerUserID` is who re-ran. | One deployment per job row. Carry-over looks up the previous attempt's deployment by `(run_id, attempt_job_id)`. |
| `services/actions/clear_tasks.go` `CancelAbandonedJobs` cancels `Blocked` jobs not updated for `ABANDONED_JOB_TIMEOUT` (24h default). | Jobs with a held deployment must be excluded, otherwise the 30-day pending limit is unreachable. |
| Audit: `services/audit.Record` writes to `audit_event`; action IDs are colon-hierarchical and `ActionFilters()` exposes every prefix of two or more segments; a prefix filter becomes `action LIKE 'prefix:%'`. `[audit] RECORD_OUTPUT` defaults to `disabled` and `RETENTION_DAYS` to 30. `Record` logs, and does not return, write errors. | Name every event `actions:environment:…`; the family filter then works with no audit UI change. The deployment tables, not the audit log, are the system of record (see §8). |
| Outbound policy: `modules/egress.NewWebhookPolicy().NewHTTPTransport()` enforces `[security] EGRESS_MODE` / `ALLOWED_HOST_LIST` at dial time (covers redirects and DNS rebinding). No Actions code uses it yet. | The gate client is built from exactly this policy (FR-035). |
| Webhook signing (`services/webhook/deliver.go` `addDefaultHeaders`) is unexported and tied to webhook models. | The gate request sets `X-Gitea-Signature` (hex HMAC-SHA256 of the body) itself; about ten lines. |
| Task tokens authenticate as `user_model.NewActionsUserWithTaskID` (ID −2); `GetActionsUserRepoPermission` never grants admin, and `reqToken()` lets them through. There is no "reject task token" middleware. | Service functions that approve, reject, bypass or change environments require `doer.IsIndividual()`; routes add the same check. |
| Notifications: `models/activities` has no Actions notification source; the mailer has one Actions mail (`services/mailer/mail_workflow_run.go`) sent only to the triggerer of a finished run. | See §9. |
| `services/cron.RegisterTask` fails without the locale key `admin.dashboard.<task_name>`. | Add the key with the new cron task. |
| `gitea.dev/actionslib` v1.5.2 is not extracted in the module cache here. | **Not verified**: how the runner treats an `environment:` key in the payload. The plan strips it from the runner payload (`runnerWorkflowPayload` already rewrites the job), so runner behaviour does not depend on it. |

## 2. Prior art (GitHub, GitLab)

Checked against the GitHub REST docs for
[environments](https://docs.github.com/en/rest/deployments/environments) and
[workflow runs](https://docs.github.com/en/rest/actions/workflow-runs), and the GitLab
[deployments API](https://docs.gitlab.com/api/deployments/).

| Topic | GitHub | GitLab | This feature |
|---|---|---|---|
| Environment CRUD | `GET/PUT/DELETE /repos/{owner}/{repo}/environments/{environment_name}`, `GET …/environments`; PUT creates or updates | — | Same paths and verbs |
| Wait timer | `wait_timer` minutes, 0–43,200 | — | Same field and bounds |
| Reviewers | `reviewers[] {type: User\|Team, id}`, max 6, one approval suffices; `prevent_self_review` optional | Approval rules with `required_approvals` per rule | GitHub's `reviewers` shape plus `required_approvals` (GitLab's idea); self-review always prevented |
| Branch policy | `deployment_branch_policy` + separate policy sub-resource | Protected environments | One `deployment_ref_patterns` list on the environment |
| Approve / reject | `POST …/actions/runs/{run_id}/pending_deployments` with `environment_ids`, `state`, `comment` | `POST /projects/:id/deployments/:deployment_id/approval` with `status`, `comment` | Per deployment (GitLab shape), under `environments` as FR-046 requires |
| External gate decision | `POST …/actions/runs/{run_id}/deployment_protection_rule` `{environment_name, state, comment}`, GitHub Apps only | — | Same body; authenticated by a per-deployment credential instead of an app identity |
| Unknown environment name | Created on the fly | — | Job fails (spec assumption) |

**Decision**: follow GitHub's resource paths and field names for environments, secrets and variables.
Deviate for decisions: GitHub's run-level `pending_deployments` addresses deployments by
`(run, environment)`, which cannot tell matrix jobs apart, and the spec requires per-deployment
decisions (FR-011, FR-012).

## 3. Storage of environment secrets and variables

- **Decision**: new tables `action_environment_secret` and `action_environment_variable`, keyed by `environment_id`. Secrets are encrypted with `modules/secret.EncryptSecret(setting.SecretKey, …)` like `secret.data`; names are validated with `services/secrets.ValidateName` and upper-cased.
- **Rationale**: every existing reader (`GetSecretsOfTask`, `GetVariablesOfRun`, settings lists, the API) selects by `(owner_id, repo_id)`. Adding an `environment_id` column to the shared tables would make each of those readers return environment values unless it is individually changed, which fails open. Separate tables make a leak through existing code paths impossible and need no change to existing unique indexes.
- **Alternatives considered**: `environment_id` column on `secret` / `action_variable` (rejected: fail-open, index migration on large tables); storing values as JSON on the environment row (rejected: no per-secret timestamps, large row rewrites).

## 4. Where a job is gated

- **Decision**: the gate is one function, `evaluateJobDeployment`, called from `jobStatusResolver.resolve` after the job's `if:` is true and its matrix is expanded, and before `runs-on`, max-parallel and concurrency are considered. Outcomes: *proceed*, *stay blocked*, *fail*. `insertRunJob`, `execRerunPlan` and `ApproveRuns` never set an environment job to `Waiting`; they leave it `Blocked` and trigger `EmitJobsIfReadyByRun`.
  Reviews, gate callbacks, break-glass, the timer cron and environment deletion only record their fact and emit the run; the resolver then re-evaluates against the rules in force (FR-013, FR-017).
- **Second check**: `claimJobForRunner` refuses a job whose payload declares an environment unless `action_deployment` has a `released` row for that job ID. `buildRunnerTask` adds environment secrets and variables only from that same row.
- **Rationale**: one evaluation point means "rules at the moment of release" and "approver still eligible" hold by construction, and a held job keeps the existing `blocked` status, so no new `Status` value, runner protocol change or icon mapping is needed. A held job takes no concurrency group and no max-parallel slot. The claim-time check keeps the guarantee even if a future code path sets a job to `Waiting` directly.
- **Alternatives considered**: a new job status `awaiting_approval` (rejected: `Status` is shared with the runner protocol and switched on exhaustively in Go, templates and TypeScript); gating only at claim time with the job in `Waiting` (rejected: the job would hold its concurrency group for up to 30 days and be rescanned on every runner poll); gating in each of the three start sites (rejected: three copies of a security check).
- **User-facing name**: the deployment's state is reported as `awaiting_approval`; the job's own status stays `blocked`.

## 5. Protection rules model

- **Decision**: rules are columns on `action_environment` (reviewer user IDs and team IDs as JSON lists, as `protected_tag` does; required approvals; wait minutes; ref patterns; gate URL, secret and timeout) plus a `rules_version` counter incremented on every rule change.
- **Rationale**: an environment has at most one rule of each kind; a separate rule table adds joins without adding capability. `rules_version` gives carry-over an exact "rules unchanged" test that second-granularity timestamps cannot.
- **Ref patterns**: `modules/glob.Compile(pattern, '/')`, the dialect branch protection rule names use, matched against the short name of the run's branch or tag. A run that is for neither (for example a pull request ref) does not match a non-empty policy (FR-025).
- **Reviewer eligibility**, computed live at every evaluation and at every decision: listed user, or member of a listed team (`organization.IsUserInTeams`); active and allowed to sign in; write access to the Actions unit of the deploying repository (`access_model.GetIndividualUserRepoPermission` → `CanWrite(unit.TypeActions)`, the unit that already governs run approval, rerun and cancel); not the run's trigger user and not the trigger user of the attempt.
- **Save validation**: `required_approvals` must be between 1 and the number of distinct currently eligible people when reviewers are configured (FR-015). For an organisation environment the count uses organisation members in the listed users and teams, since no single repository applies.

## 6. Re-run carry-over

- **Decision**: a new deployment is released with reason `carried_over` only if the same logical job (`run_id`, `attempt_job_id`) in the previous attempt has a deployment that was released with reason `approved` or `carried_over`, that job ended in `failure`, the environment ID, commit SHA and payload hash match, `rules_version` equals the version recorded at that release, and the original (root) release is younger than `ENVIRONMENT_APPROVAL_CARRY_OVER`. Branch policy and the fork check run first, as for any deployment.
- **Rationale**: this is FR-027 literally. Chained re-runs measure the window from the root release, so approvals cannot be extended indefinitely. Break-glass and `no_rules` releases are not "released by its gates" and never carry over.
- A carried-over release skips reviewers, timer and external gate alike; it is the earlier decision that is being reused.

## 7. External gate

- **Decision**:
  - One `action_deployment_gate` row per deployment with a salted, hashed token (`generateSaltedToken` in `models/actions/utils.go`, the recipe task tokens use), a deadline and a state.
  - Request: JSON `POST` to the environment's gate URL from a queue worker after the hold is committed, through `egress.NewWebhookPolicy()` with `[webhook] DELIVER_TIMEOUT`; headers `X-Gitea-Event: deployment_protection_rule`, `X-Gitea-Delivery`, and `X-Gitea-Signature` when a gate secret is set. One attempt; any error, denied host or non-2xx answer rejects the deployment.
  - Callback: `POST /api/v1/repos/{owner}/{repo}/environments/{environment_name}/deployments/{id}/gate` with the token in `X-Gitea-Gate-Token`. Registered outside the repository auth group, like the signed artifact download route, because the caller has no Gitea account. The token is consumed by a conditional update `state = pending → approved|rejected`.
  - A cron sweep rejects deployments whose gate deadline passed, which also covers a request lost between commit and queue.
- **Rationale**: FR-030–FR-035. The token is the only thing that authorises a decision; the path merely locates the deployment. A dedicated header keeps the token away from the user-token parsers in `services/auth`.
- **Alternatives considered**: GitHub's run-level callback path (rejected: ambiguous for matrix jobs, and it sits behind repository authentication); retrying delivery until the deadline (rejected for now: a re-run is the simpler recovery and failure stays closed).
- The PRD's own callback address was not available to this step; the request body carries the full `callback_url`, so receivers do not construct it.

## 8. Audit trail

- **Decision**: new actions in `models/audit/action.go`, all under `actions:environment:` (list in [contracts/audit-events.md](./contracts/audit-events.md)), recorded with `audit.Record` / `audit.RecordAs` inside the same transaction as the state change. Scope is the repository, or the organisation for changes to an organisation environment. Metadata always carries `environment`; deployment events add `deployment`, `run`, `job`, `commit`, `ref`.
  System events use the existing `gitea-actions` system user as actor. External-gate events need an actor that is not a user: add `audit.RecordAsRef(ctx, actor EntityRef, …)` beside `RecordAs` and record them as `external-gate`.
- **Rationale**: FR-038–FR-042 with no change to the audit store, UI, export or retention, so FR-041 holds by inheritance. No environment code deletes or updates `audit_event`.
- **System of record**: `action_deployment`, `action_deployment_review` and `action_deployment_gate` keep who triggered, who decided, why it was released and how it ended, independent of audit configuration. The history API and pages read these tables.
- **Gap to surface**: audit recording is off by default and pruned after 30 days by default. With `[actions] ENVIRONMENTS = true` and `[audit] RECORD_OUTPUT = disabled`, Gitea logs a startup warning and the environment settings page shows a notice to instance administrators. The feature is not blocked on it.

## 9. Notifications

- **Decision**: e-mail only in this feature. A new `notify.Notifier` method `ActionsDeploymentStatusChange` (interface, `NullNotifier`, dispatcher) implemented by the mailer with a new template `templates/mail/repo/actions/deployment.tmpl`:
  - held → every currently eligible reviewer;
  - released, rejected, expired → the person who triggered the run or re-run;
  - break-glass → eligible reviewers and repository admins.
  Recipients must be mailable and are skipped when their `email_notification.gitea_actions` preference is `disabled`.
- **Rationale**: FR-021 and FR-045 name no channel. An in-app notification needs a new `NotificationSource`, a reference column on `notification`, and changes to its API conversion and templates — a feature of its own.
- **Alternatives considered**: reusing `NotificationSourceRepository` (rejected: links to the repository, not the deployment).
- Reviewers without e-mail still find held deployments on the environment page and the run page.

## 10. Configuration

- **Decision**: in `[actions]` (`modules/setting/actions.go`, `custom/conf/app.example.ini`):

  | Key | Default | Meaning |
  |---|---|---|
  | `ENVIRONMENTS` | `false` | Feature switch (FR-049) |
  | `ENVIRONMENT_PENDING_TIMEOUT` | `720h` | Held deployments expire after this |
  | `ENVIRONMENT_GATE_TIMEOUT` | `24h` | Longest wait for an external gate; an environment may set less |
  | `ENVIRONMENT_APPROVAL_CARRY_OVER` | `24h` | Window in which a failed deployment's approval is reused on re-run |

- **Rationale**: the spec fixes the defaults and allows making them configurable; the sibling timeouts (`ABANDONED_JOB_TIMEOUT` etc.) are settings of the same kind. The wait-timer maximum (43,200 minutes) stays a constant, as on GitHub.
- **Feature off**: environment routes, pages and API answer 404; `environment:` in workflows is ignored as today; `buildRunnerTask` never adds environment values; deployments already held stay held.
- Per `docs/development.md`, the `app.example.ini` change needs a companion pull request to the documentation repository.

## 11. Smaller decisions

| Topic | Decision | Rationale |
|---|---|---|
| Environment name | 1–100 characters from `A–Z a–z 0–9 . _ -`, starting with a letter or digit; stored as entered plus a lower-cased copy that carries the unique index | Case-insensitive uniqueness (FR-002); safe as a URL path segment |
| `environment:` syntax | String, or mapping with `name` and optional `url`, as on GitHub. Expressions are evaluated with the job's contexts when the job is gated, like `concurrency` | Matrix- and input-driven targets are common |
| Environment variables in server-side expressions | Not available to `if:`, `concurrency`, `runs-on` or matrix evaluation; only delivered to the runner | Those are evaluated before release; FR-004 forbids use before release |
| Fork pull requests | Any run with `IsForkPullRequest`, including `pull_request_target`, fails a job that declares an environment | FR-007 is unconditional |
| Missing environment | Job fails with a job summary naming it; no deployment row, no audit entry | FR-009; FR-038 does not list it |
| Deployment state names | `awaiting_approval`, `released`, `succeeded`, `failed`, `rejected`, `expired`, `cancelled`; branch-policy refusal is `rejected` with reason `branch_policy` | Spec entity list |
| Release reasons | `no_rules`, `approved` (all configured rules satisfied), `carried_over`, `break_glass` | FR-042 |
| Deployment completion | A notifier on `WorkflowJobStatusUpdate` moves `released` → `succeeded` / `failed` / `cancelled`, and `awaiting_approval` → `cancelled` | The job's result already flows through this hook |
| Organisation environments | Same tables with `owner_id` set and `repo_id = 0`, the convention of `action_variable`; managed under organisation settings and `/orgs/{org}/environments`; only organisations, not users | FR-036, FR-037 |
| Break-glass | `doer.IsAdmin`, individual user, non-empty reason; sets the bypass on the deployment and emits the run | FR-043–FR-045 |
| Batch review | Web form posts deployment IDs; the service decides each in its own transaction and returns per-item results. The API stays one deployment per call | FR-023 |
| Changes since last deployment | Compare link from the commit of the environment's latest `succeeded` deployment in the repository to this commit | FR-022 with existing compare page |
| Held-time metric | Median of `released_unix − held_unix` over the environment's most recent 100 released deployments, shown on its page | SC-008 |
| Run deletion and retention | Deleting a run deletes its deployments, reviews and gates with its jobs (`services/actions/cleanup.go`, `services/repository/delete.go`); audit entries are untouched | Keeps referential consistency |
| Removed users or teams | IDs stay in the reviewer lists and simply stop being eligible; the environment page says when a held deployment cannot currently reach its approval count | Spec edge case; avoids delete hooks |

## Decisions needing human review

1. **Audit log is off by default and pruned after 30 days.** The plan warns but does not force it on (§8). SC-002 and SC-003 are only met on instances that enable and retain audit records.
2. **Notifications are e-mail only** (§9).
3. **Refused gate callbacks are audited** (FR-032). The callback is unauthenticated by design, so anyone who can guess a deployment ID can add audit rows. The plan records a refusal only when the path resolves to an existing deployment gate; whether to add rate limiting is a Security review question.
4. **`pull_request_target` runs from forks cannot use environments** (§11), although they do receive repository secrets today.
5. **External gate delivery is attempted once** (§7).
6. **Environment variables are not usable in job-level `if:` / `concurrency:`** (§11); GitHub evaluates those before the environment too.
7. **Environment names are restricted to `A–Z a–z 0–9 . _ -`** (§11); GitHub allows more.
8. **Runner handling of `environment:` in the job payload could not be verified here**, so the key is removed before the payload is sent (§1).

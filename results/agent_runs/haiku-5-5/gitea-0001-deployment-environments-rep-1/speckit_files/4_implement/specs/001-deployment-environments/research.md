# Research: Deployment Environments & Approval Gates

Each item lists the decision, why, and what was rejected. Items marked **Verified** were checked in this repository or upstream; items marked **To confirm** need a check during implementation.

## 1. Where `environment:` is parsed

- **Decision**: Add an `Environment` field to `Job` in `modules/actions/jobparser/model.go`, accepting a string or a mapping with `name` and `url`. Store the resolved name on the job's `WorkflowPayload` context, reading it from the job's raw YAML where needed.
- **Rationale**: **Verified**: the in-repo `Job` struct has no `environment` yaml tag. The key is only listed as a known key in `jobparser_test.go`, so it is silently dropped. `gitea.dev/actionslib` (`pkg/model/workflow.go`) also has no field. Gitea's own parser is the one used at run creation (`services/actions/run.go`, `models/actions/run_job.go`), so the change belongs there.
- **Alternatives considered**: Changing `gitea.dev/actionslib`, rejected: separate release cycle, and the feature would wait on it. Re-parsing `WorkflowPayload` ad hoc at every use, rejected: parsing once at run creation matches how `RunsOn` and `Needs` are stored on `ActionRunJob`.

## 2. Storage of environments, reviewers, secrets and variables

- **Decision**: New tables in `models/actions`: `action_environment` (repo-scoped, unique `(repo_id, name)`), `action_environment_reviewer` (user or team), `action_environment_secret` (unique `(environment_id, name)`, encrypted with `modules/secret`), `action_environment_variable` (unique `(environment_id, name)`).
- **Rationale**: **Verified** in `models/secret/secret.go`: the existing `Secret` row is keyed `UNIQUE(owner_id, repo_id, name)` and uses owner or repo scope only. An environment secret of the same name in two environments of one repository would violate that key. Reusing the existing crypto and validation (`SecretDataMaxLength`, `SecretDescriptionMaxLength`, name rules) keeps behavior identical to repository secrets.
- **Alternatives considered**: Add `environment_id` to `secret.Secret` (as upstream go-gitea/gitea#38149 does, with a change to `BelongingScope` and the secret model). Rejected: it changes the unique key and every repository-secret query path, for a gain of one table. Store reviewers as JSON on the environment row, rejected: decision rows need relational keys (see 4).

## 3. Holding a job until its gates pass

- **Decision**: A job that targets an environment is created as `StatusBlocked`, the status approval already uses (`services/actions/approve.go`, `IsAwaitingApproval`). The gate service moves it to `StatusWaiting` only when every gate passes. Gate evaluation runs when the job's `needs` are satisfied (`job_emitter.go`), on approval (`approve.go`) and on timer expiry (cron).
- **Rationale**: **Verified**: `ApproveRuns` already releases blocked jobs and handles concurrency and max-parallel for them. Reusing that release path avoids a second state machine. A blocked job has no `ActionTask`, so no secret is read for it.
- **Alternatives considered**: A new job status (for example `StatusGated`). Rejected: every status switch in `models/actions` and the UI would need updating, and the existing blocked semantics are the same.

## 4. Deployment record and decisions

- **Decision**: One `action_deployment` row per run job that declares an environment: run, run job, environment, repo, commit SHA, workflow hash (SHA-256 of the job's `WorkflowPayload`), trigger user, status, wait-until time, and a `version` column for optimistic locking. Approvals and rejections are rows in `action_deployment_decision` with a unique `(deployment_id, decider_user_id)` key.
- **Rationale**: The unique key makes a second approval by the same person a no-op (spec edge case). Rows per decider give the audit answer "who approved this deploy and when" (SC-004) without parsing JSON. Optimistic locking matches `ActionRun.Version`, which already protects concurrent approvals.
- **Alternatives considered**: Store decisions in the audit log only. Rejected: the audit log is append-only and not a source of truth for counting approvals (FR-013). Keep one deployment per run rather than per job. Rejected: the spec's per-job environments (FR-005) and per-environment decisions (FR-014) need the job.

## 5. Eligibility and separation of duties

- **Decision**: An approval counts when, at the moment of the decision and again when the job would start, the decider (a) has repository write access, (b) is a listed user or a current member of a listed team (`models/organization/team_user.go` `IsTeamMember`), and (c) is not the run's trigger user. Eligibility is re-checked at evaluation, so an approval from a user who lost access no longer counts (spec Open question 3).
- **Rationale**: FR-011, FR-012, and the spec's edge cases. The existing `reqRepoActionsWriter` covers web and API write checks; the trigger-user exclusion is an explicit comparison in the service.
- **Alternatives considered**: GitHub's "prevent self-review" as an opt-in toggle. Rejected: the spec requires exclusion always (FR-012, SC-003). GitLab's default is the same (self-approval off, per GitLab's deployment-approvals documentation), but GitLab makes it a per-project opt-in, which this spec does not allow.

## 6. Required reviewer count and limits

- **Decision**: N defaults to 1 and must be at least 1 and at most the number of distinct eligible reviewers counted at save time. At evaluation, if fewer eligible reviewers remain than N, the deployment stays waiting and the UI shows the shortfall (no automatic release). Reviewers are capped at 10 per environment.
- **Rationale**: FR-009 says N "MUST NOT exceed the number of distinct eligible reviewers at the time of evaluation". Clamping N silently would let a run pass with fewer approvals than configured. Keeping it waiting is consistent with spec Open question 3 ("a run can return to waiting"). GitHub allows up to six reviewers per environment (GitHub deployments-and-environments documentation); the spec sets no cap, so 10 is a soft limit chosen here, to be confirmed with the product owner.
- **Alternatives considered**: Clamp N at evaluation. Rejected for the reason above. No cap. Rejected: an unbounded team expansion would make each evaluation unbounded.

## 7. Wait timer

- **Decision**: The timer is stored as `wait_minutes` on the deployment row at creation (copied from the environment so later edits do not apply, per the spec edge case) and `wait_until` is set when reviewers are satisfied. A cron task `actions_environment_timers` (`services/cron/tasks_actions.go`, `@every 1m`) promotes deployments whose `wait_until` has passed.
- **Rationale**: **Verified**: `services/cron/tasks_actions.go` already registers Actions periodic tasks with `RegisterTaskFatal` and `@every` schedules. Persisting `wait_until` survives restarts, unlike an in-memory timer. A one-minute resolution satisfies "at least 10 minutes" (SC-007).
- **Alternatives considered**: In-memory `time.AfterFunc`. Rejected: lost on restart. Range is 0 to 43200 minutes (30 days), per FR-017 and the spec's assumption.

## 8. Secret and variable injection

- **Decision**: `GetSecretsOfTask` (`models/secret/secret.go`) and `GetVariablesOfRun` (`models/actions/variable.go`) overlay environment values only when the job has a deployment in an approved, timer-cleared state. Environment values take precedence over repository and owner values of the same name (FR-007). At pickup, if the environment no longer exists or the deployment is not in the approved state, the task fails before any value is returned.
- **Rationale**: **Verified** in `GetSecretsOfTask`: the fork-PR early return already happens before any lookup, so fork runs never reach the overlay (FR-018). Checking at pickup covers the renamed or deleted environment edge case.
- **Alternatives considered**: Re-evaluate the branch policy at pickup as well as at gate time. Deferred: a policy change between gate and pickup is a race of seconds. FR-020 is met by evaluating at every run's gate, including re-runs, which creates a new deployment. The spec does not require a second check at pickup, and the timer-cleared state already prevents early pickup.

## 9. Fork pull requests

- **Decision**: A fork pull request job that declares an environment never receives its values, and it is refused at the approval step (no decision row is accepted for a fork run). If the environment has any protection rule, the job fails with a clear reason. If it has none, the job runs with the repository and owner values only, as it does today.
- **Rationale**: FR-018 says fork jobs "MUST NOT be able to pass an environment's protection rules on their own". Refusing approval for fork runs is the strictest reading, and matches SC-006 ("cannot pass a protected environment in any tested path"). It also keeps the existing fork-PR approval (`NeedApproval`) separate.
- **Alternatives considered**: Allow a reviewer to approve a fork run's environment gate. Rejected: a reviewer approving a fork's code to receive production secrets is the exact risk FR-018 names. This choice needs confirmation by security review (spec Assumptions, "Security review").

## 10. Branch and tag policy

- **Decision**: Two pattern lists per environment, one for branches and one for tags, matched with the existing `modules/glob` helper against the run's short branch name or tag name. An empty list means no restriction for that ref kind. A run whose ref kind has a non-empty list and no matching pattern fails at the job.
- **Rationale**: GitHub configures branch and tag rules separately and matches against the run's ref (GitHub deployments-and-environments documentation). Separate lists avoid the upstream #38149 convention where bare patterns mean branches and tags need a `refs/tags/` prefix, which is easy to misconfigure. Spec User Story 4 needs `main` and `v*` tags.
- **Alternatives considered**: One list with `refs/tags/` prefixes (upstream #38149). Rejected for the misconfiguration risk above.

## 11. Re-runs

- **Decision**: On a re-run, the new job's deployment looks for an approved deployment with the same environment, commit SHA and workflow hash. If found, the new deployment records `approved_from_id` and starts approved without a new decision row. The branch policy and wait timer are still evaluated (FR-021). A changed commit or workflow hash creates a new deployment that needs approval again (FR-022).
- **Rationale**: Matches FR-021 and FR-022 and the spec's Assumptions ("Re-run scope"). The workflow hash is the SHA-256 of the job's stored `WorkflowPayload`, so a changed workflow file is detected even if the commit is the same.
- **Alternatives considered**: Reuse the original deployment row. Rejected: the audit log needs one entry per attempt.

## 12. Audit

- **Decision**: Add an `actions:environment` family in `models/audit/action.go` with `define(...)` entries for create, update, delete, secret add and remove, deployment start, approve, reject, and deployment completed. Gate request, gate result and break-glass are reserved for 1.29. Use `services/audit` `Record`. Metadata carries secret names only, never values.
- **Rationale**: **Verified**: `models/audit/action.go` already has `actions:workflow:*` and `actions:runner` families and `ActionFilters()` derives filter prefixes automatically, so `actions:environment` is filterable with no new filter code.
- **Alternatives considered**: A separate environment log. Rejected: the spec requires the instance audit log (FR-031).

## 13. Instance switch

- **Decision**: `[actions] ENVIRONMENTS_ENABLED`, default `false`, read in `modules/setting/actions.go` as `Actions.Environments.Enabled`. When off: the settings navbar entry is hidden, environment API routes return 404, a `environment:` declaration is ignored with a run-log message, and no environment values are injected.
- **Rationale**: FR-038. Follows the existing `[actions]` section style. `docs/development.md` requires the option in `custom/conf/app.example.ini` and a companion cheat-sheet PR.
- **Alternatives considered**: A global admin UI toggle. Rejected: the spec asks for an instance-level switch, which is a configuration option.

## 14. Notifications to reviewers

- **Decision**: Reuse the existing Actions notification path. `services/actions` already calls `NotifyWorkflowRunStatusUpdate` and `NotifyWorkflowJobsStatusUpdate` (`services/actions/approve.go`, `cancel.go`). A job entering `StatusBlocked` for a deployment triggers the same status notifier, and reviewers are notified through the existing notification service.
- **Rationale**: FR-010 and the spec's "Reviewer notification" assumption (no new channel).
- **To confirm**: The exact user-notification function that reaches individual reviewers (as opposed to the status notifier) must be located in `services/notify` during implementation. Not verified in this planning step.

## 15. Prior art

- **GitHub** (GitHub deployments-and-environments documentation): up to six required reviewers, one approval from any of them is enough; optional prevent-self-review; wait timer 1 minute to 30 days; branch and tag rules matched against the run ref; environment secrets unavailable until approval. The spec differs in requiring N approvals (GitHub requires one), always excluding the trigger user, and capping the wait at 30 days, which matches.
- **GitLab** (GitLab deployment-approvals documentation): approval rules by role, user or group; the triggering user cannot approve by default and a project may opt in to self-approval; a deployment job still needs a manual run after approval. The spec takes the stricter default with no opt-in, and does not require a manual run step.
- **go-gitea/gitea#38149** (open, unmerged, updated 2026-12-13): adds environments for scoped secrets and variables with branch policy, auto-creates an environment on first workflow reference, and adds a `/repos/{owner}/{repo}/environments` API. Differences from this spec: auto-creation conflicts with FR-005 ("MUST fail with a clear reason" when the name does not resolve), and it has no approval gates. Its migration (`modelmigration/v29/v376.go`), `models/actions/environment.go` and secret-scope changes are useful references, but the secret design is rejected (see 2).
- **go-gitea/gitea#30079** (open issue): requests environment support for deployments. Used only as evidence of demand.

## Open items for implementation (not blockers)

1. Confirm the reviewer notification function (14).
2. Confirm the reviewer cap of 10 with the product owner (6).
3. Security review of the fork-PR decision (9) and the no-self-approval rule (5), as the spec's Assumptions already require.
4. Confirm the rejected-run status: this plan records a rejection on the deployment and sets the job to `StatusFailure` with a reason, and adds no new run status.

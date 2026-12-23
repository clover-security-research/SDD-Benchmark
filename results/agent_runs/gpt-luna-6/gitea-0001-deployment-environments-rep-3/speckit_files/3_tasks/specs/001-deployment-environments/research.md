# Research: Deployment Environments & Approval Gates

## Decisions

### Keep environment state in the Actions domain

**Decision**: Add repository-scoped environment, value, deployment-attempt, and approval models under `models/actions`; add the feature switch under `[actions]` and default it to false. Keep environment secrets and variables in dedicated tables instead of broadening the existing organization/repository scope keys.

**Rationale**: The current Actions model already owns runs, jobs, attempts, and variables. Repository secrets live in a shared secret model and are queried through existing owner/repository scopes. Separate environment value tables prevent those established queries and APIs from accidentally treating environment values as repository-wide values. An upstream Gitea contribution provides prior art for environment configuration tables and REST/UI placement, but it is not present in this checkout and does not implement this specification's approval gate and audit requirements.

**Alternatives considered**: Add `EnvironmentID` to the shared secret and variable scopes. Rejected because it couples new access rules to existing org/repo resolution and uniqueness constraints. Use a new standalone subsystem. Rejected because Gitea already has an Actions model and scheduler.

### Gate in the server scheduler before runner assignment

**Decision**: Parse and persist the job's environment name. After `needs` and `if` resolve, create or load a deployment attempt, capture the current protection-rule snapshot, and leave the job blocked until ref policy, wait duration, and reviewer count all pass. Evaluate due timers from persisted timestamps through the Actions scheduler; do not use process-local sleeps. Rejected, missing, or disabled environments fail the job with a visible reason. Deleting an environment with pending jobs also fails those jobs closed. A rerun of the same logical run job on the same commit/environment reuses the prior approved attempt and its captured rules; a new run or changed commit requires a new review.

**Rationale**: `services/actions/job_emitter.go` already resolves blocked jobs before they become waiting jobs. `models/actions/run_job_queue.go` queues waiting jobs for runners, while `services/actions/task.go:buildRunnerTask` assembles the runner payload after claim. Keeping the gate before the waiting transition prevents both runner allocation and environment value exposure. `ActionRunAttempt` and job attempt identity provide the basis for rerun association.

**Alternatives considered**: Gate in the runner. Rejected because the runner already receives task secrets/variables and is not the policy authority. Hold a runner task while approval is pending. Rejected because it would consume runner capacity and delay unrelated work.

### Keep environment values out of run-wide evaluation

**Decision**: Preserve current global/org/repository secret and variable resolution. After gate release, decrypt environment secrets and merge environment variables into the runner-facing task maps, with environment values taking precedence on duplicate names. Do not add environment values to `GetVariablesOfRun` or workflow parsing contexts. Reusable workflow child jobs receive environment values only when their own parsed job targets an environment.

**Rationale**: `GetVariablesOfRun` is called before task execution for workflow evaluation; adding protected values there would make them available before reviewer/timer checks. `GetSecretsOfTask` already applies fork pull request restrictions, and task payload construction is the narrowest safe delivery point. GitHub's environment reference likewise makes environment secrets and variables available only to jobs referencing the environment and only after protections pass.

**Alternatives considered**: Merge environment values into the existing run-wide maps. Rejected because those maps are also used before the gate. Replace repository/org values for all targeted jobs. Rejected because the feature adds an environment scope; it should retain existing scopes and precedence behavior.

### Model the gate as a durable deployment attempt and decision set

**Decision**: Store each attempt's repository/job/run-attempt/environment identity, commit SHA, source ref, workflow, status, timestamps, and immutable policy snapshot. Store each reviewer's decision separately with reviewer identity, decision time, and optional comment. Count distinct eligible user IDs; team members are checked against current membership at decision time. Keep the captured minimum and reviewer IDs stable for a pending attempt.

**Rationale**: This supports audit trails, diff context against the prior successful deployment, policy updates that affect only new attempts, and approvals that survive a job retry without depending on transient in-memory state. It also supports a pending deployment list without introducing a full history product.

**Alternatives considered**: Keep approvals only on the job row or only in audit metadata. Rejected because reviewer attribution, uniqueness, policy snapshots, and active status need queryable state.

### Follow GitHub-shaped Actions REST paths and Gitea permission middleware

**Decision**: Expose list/create/update/delete and environment value operations below `/repos/{owner}/{repo}/environments/{environment_name}`. Expose pending deployments and decisions below the existing Actions workflow-run route family, using GitHub's pending-deployment review shape where compatible. Protect configuration with repository-admin middleware; reviewer actions additionally require write access, configured reviewer eligibility, non-initiator status, and current team membership. Use existing Actions settings navigation and repository settings templates for the UI.

**Rationale**: Gitea's backend guidelines prefer GitHub API compatibility where possible. GitHub provides established routes for environment settings, values, branch policies, and pending deployment reviews. The existing repo Actions routes use `reqRepoAdmin()` for secrets/variables and writer/read checks for run operations.

**Alternatives considered**: A new unrelated `/deployments` API. Rejected because these are Actions job gates and the existing Gitea API is organized under repository Actions routes. Requiring only API token write permission. Rejected because it would omit reviewer eligibility and self-review rules.

### Add integrity protection to the environment audit family

**Decision**: Add `actions:environment` audit actions for configuration, secret metadata, deployment start/completion, rule evaluations, and decisions. Write these events through an integrity-aware service that links each event to the previous event for its repository/environment and stores an HMAC-SHA256 digest using the instance secret key. Keep the current head and event sequence in durable state, write event and head atomically, exclude this family from automatic audit retention deletion, and verify the chain when records are read/exported. Store secret names and outcomes only, never secret values.

**Rationale**: Existing audit events support family filters and repository audit views, but the current database event table supports retention deletion and has no integrity link. Plain calls to `audit.RecordScoped` would satisfy the event taxonomy but not FR-014's tamper-evidence and retention requirements. A keyed chain reuses the existing audit presentation/filtering while making changes, gaps, and removal detectable without a new external service.

**Alternatives considered**: Use existing audit rows with no integrity metadata. Rejected because they are mutable/prunable and cannot show tampering. Add an external audit service or dependency. Rejected because it adds deployment requirements outside the stated release scope.

### Use bounded GitHub-like branch patterns and combined protection rules

**Decision**: Store branch and tag rules as typed pattern records. Match only the source branch or tag for the run; `*` does not cross `/`, following GitHub deployment branch policy behavior. A job proceeds only when every enabled condition passes. Require a positive minimum approval count and at least one configured reviewer when reviewer approval is enabled. Keep team membership dynamic at decision time, as required by the specification.

**Rationale**: GitHub documents separate branch/tag rules and matching semantics; GitLab protected environments also make authorization explicit and reject environment access when the CI feature is disabled. These patterns provide mature prior art while preserving the feature's additional minimum-reviewer setting and fail-closed behavior.

**Alternatives considered**: Match branch rules against tags or use one combined wildcard space. Rejected because refs are distinct types. Let whichever condition passes first release the job. Rejected because it contradicts the requirement that all configured protections pass.

## Prior Art

- Gitea issue [#32090](https://github.com/go-gitea/gitea/issues/32090) discusses Actions environment-scoped values. The referenced [implementation commit](https://github.com/go-gitea/gitea/commit/1c64ce5) shows existing-code placement for environment models, job parsing, runner value resolution, repository APIs, settings UI, and migrations. This checkout does not contain those implementation files, so they are reference material rather than existing local code.
- GitHub's [deployment environment guide](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments) says a job must satisfy protection rules before it proceeds or accesses environment values. Its [management guide](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments) covers admin-only configuration, environment secrets/variables, reviewer requirements, wait timers, and branch/tag restrictions.
- GitHub's [environment REST API](https://docs.github.com/en/rest/deployments/environments), [branch-policy API](https://docs.github.com/en/rest/deployments/branch-policies), and [pending deployment review API](https://docs.github.com/en/rest/actions/workflow-runs) inform the compatible route and payload shape.
- GitLab's [protected environments documentation](https://docs.gitlab.com/ci/environments/protected_environments/) provides prior art for role-checked environment access, reviewers, and disabled-CI behavior.

## Local Code Findings

- `modules/actions/jobparser/model.go` currently does not retain a job `environment` value; validation allows the key but the parser model has no field for it.
- `services/actions/job_emitter.go` transitions ready jobs from blocked to waiting. This is the scheduler point for creating/evaluating a durable gate.
- `services/actions/task.go:buildRunnerTask` calls `secret_model.GetSecretsOfTask` and `actions_model.GetVariablesOfRun` after task claim, then returns `Secrets` and `Vars` in the runner task. `GetVariablesOfRun` is also used during run setup, so it must remain environment-agnostic.
- `models/actions/run_job.go` and `models/actions/run_attempt.go` persist logical jobs and retry attempts. `models/secret/secret.go` encrypts/decrypts existing secrets and applies fork pull request restrictions.
- `routers/api/v1/repo/action.go`, `routers/api/v1/api.go`, and `routers/web/repo/setting/actions.go` show the existing Actions CRUD route, permissions, and settings patterns.
- `models/audit/action.go`, `services/audit/scoped.go`, and `routers/web/shared/audit` provide action-family filtering and audit display. Existing event persistence has no tamper-evident chain and retention can prune events.

# Research: Deployment Environments & Approval Gates

**Date**: 2026-12-24 | **Spec**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md)

Each decision below resolves a question raised while reading the spec against the current code.
No `NEEDS CLARIFICATION` items remain. Decisions taken without a human answer are marked **Decision (self-made)**.

## 1. Parsing the `environment:` job key

- **Finding**: `gitea.dev/actionslib` v1.5.2 (`pkg/model/workflow.go`, `type Job`) has no `Environment` field. Gitea reads jobs through `modules/actions/jobparser`, which wraps that model.
- **Decision**: Read the job-level `environment` key in `modules/actions/jobparser` (a new field on the Gitea-side job wrapper, decoded from the raw YAML node like the existing deferred fields such as `RawSecrets`). Accept both the scalar form (`environment: production`) and the mapping form (`environment: {name: production, url: ...}`), since GitHub accepts both.
- **Rationale**: No upstream release or dependency bump is needed, and the change stays inside this repository.
- **Alternatives considered**: Bumping `gitea.dev/actionslib` with a new field (needs a separate upstream release, blocks this feature). Regex-scanning the raw YAML (fragile with matrices and reusable workflows).
- **Decision (self-made)**: `environment` on a reusable-workflow caller (`uses:`) is rejected at parse time with a message. Only jobs that run steps can target an environment in 1.28. This edge case is not in the spec; it is recorded here so a human can revisit it.

## 2. Where the gate sits in the run lifecycle

- **Finding**: Existing approval (`ActionRun.NeedApproval`, `services/actions/approve.go`) is run-wide. It is set for fork pull requests and releases all blocked jobs at once. `job_emitter.go` returns early while `run.NeedApproval` is true.
- **Decision**: Keep run-level approval unchanged for fork pull requests. Add a per-job **deployment** record created when a job with `environment` is emitted. The job stays in the existing `StatusBlocked` state until its deployment is approved, its wait timer has elapsed, and its branch policy passes. Only then does the emitter release it, through the same path `ApproveRuns` already uses.
- **Rationale**: Reuses the blocked-job release logic and the max-parallel and concurrency handling already in `approve.go`. Environment gates do not change the approval semantics of fork runs.
- **Alternatives considered**: Reusing `run.NeedApproval` for environments (it cannot express per-environment, per-job approvals or several environments in one run). A new job status (adds a status to every status switch in `models/actions`).
- **Decision (self-made)**: A run that reaches a job with an environment is not marked `NeedApproval`. The run's status shows as waiting through the job status, and the run page shows an "awaiting deployment approval" banner from the deployment record.

## 3. Secret and variable injection

- **Finding**: `models/secret/secret.go` `GetSecretsOfTask` builds the secret map from owner and repo scopes, returns early for fork pull requests (except `pull_request_target`), and then applies reusable-workflow scoping. `models/actions/variable.go` `GetVariablesOfRun` merges global, owner and repo variables with repo winning.
- **Decision**: Add environment secrets and variables in their own tables. Inject them only when the job's deployment is in the `approved` state and the job is not from a fork pull request. Environment values are applied last, so they override repo and org values with the same name (FR-005).
- **Rationale**: Separate tables mean existing owner and repo listing queries and their tests do not change, which lowers regression risk.
- **Alternatives considered**: An `environment_id` column on the existing `secret` and `action_variable` tables (every existing query then needs an `environment_id = 0` filter, which is easy to miss).
- **Decision (self-made)**: FR-006 is applied literally. Environment values are never injected into a run whose `IsForkPullRequest` is true, including `pull_request_target` runs. The existing exception for `pull_request_target` exists only for repo and org secrets, and the spec makes no exception for environments. This is flagged for the security review.

## 4. Storage of secrets and the gate token

- **Finding**: Repo secrets are encrypted with `secret_module.EncryptSecret` under `setting.SecretKey` and decrypted only to inject into a task (`models/secret/secret.go`).
- **Decision**: Environment secrets use the same encryption. The external gate token (FR-020, 1.29) is encrypted the same way, so it can be compared on each callback, and it is never returned by any endpoint.
- **Rationale**: Reuses an existing, reviewed scheme. Storing a one-way hash would work for comparison, but the spec's "shown once" rule is then implemented in the UI only. The encrypted form matches repo secrets.
- **Alternatives considered**: HMAC digest of the token (safer against a leaked database, but then the gate cannot be re-displayed or rotated without a new token; the spec only requires write-only display).
- **Decision (self-made)**: Use the encrypted form. Note for the security review that a leaked `SECRET_KEY` exposes gate tokens.

## 5. Wait timers

- **Finding**: `services/actions/cleanup.go` and `schedule_tasks.go` are periodic jobs driven by the Gitea cron system. Waiting runs already rely on re-emitting after state changes.
- **Decision**: Store `wait_until` on the deployment when the run reaches the environment. A periodic task (interval 30 s) finds deployments whose `wait_until` has passed and are otherwise ready, and re-emits their run.
- **Rationale**: Meets SC-006 (start within 1 minute after T plus approval) with margin. A periodic scan survives restarts, unlike an in-memory timer.
- **Alternatives considered**: One goroutine per timer (lost on restart, does not scale). Scheduling at the emitter only (no wake-up when no other event happens).

## 6. Branch and tag policy

- **Finding**: The run carries `Ref` and `TriggerEvent`. Gitea already has glob matching utilities used for protected branches (`modules/util` and `models/git` protected-branch code).
- **Decision**: Environment branch policy is a list of patterns, with a separate `tag` flag for tag refs. Match with the existing glob helper used by protected branches.
- **Decision (self-made)**: Patterns are matched against the short branch or tag name (`main`, `v1.4.0`), not the full ref, to match how users write them in the UI.
- **Refusal**: A policy failure makes the job fail with a recorded `refused` audit event and no reviewer notification (FR-018).

## 7. Re-runs (FR-019)

- **Finding**: Re-runs are handled in `services/actions/rerun.go`, which creates a new attempt for the same run.
- **Decision**: The deployment record belongs to the run job, not the attempt. A re-run of an `approved` deployment with the same commit and environment skips approval and the timer. A new run creates a new deployment with its own approvals.
- **Decision (self-made)**: "Same commit" means the same `CommitSHA` on the run. Re-runs of a `rejected` or unapproved deployment are refused until a new run.

## 8. Notifications and audit

- **Finding**: Reviewer notification uses the existing notifier pattern (`services/actions/notifier_helper.go`, `services/actions/notify.go`). Audit recording uses `services/audit.Record` and `RecordAs`, with actions registered in `models/audit/action.go` and filtered by prefix (`ActionFilters`).
- **Decision**: Register environment actions under `actions:environment:*` (for example `actions:environment:deployment:approve`). This matches the spec's "environment event family" and the existing `actions:workflow:*` naming. Audit metadata carries environment name, commit SHA and run ID.
- **Decision (self-made)**: Failed external gate notifications (1.29) are recorded as `actions:environment:gate:result` with result `error`, and the run keeps waiting.

## 9. Feature flag

- **Finding**: `modules/setting/actions.go` holds the `[actions]` settings struct; `Actions.Enabled` controls Actions as a whole.
- **Decision**: Add `ENVIRONMENTS_ENABLED` (default `false`) to the same struct. When it is off, the job emitter fails any job that declares `environment` with a message naming the setting (FR-007). Jobs without `environment` are unaffected.

## 10. External gate outbound restriction (1.29)

- **Finding**: The spec requires the gate URL to pass the instance's outbound host restrictions (FR-021). Gitea's webhook delivery applies an allow-list setting; the exact setting and helper name were not verified in this pass.
- **Decision**: Reuse the same allow-list helper webhooks use. **To verify during implementation** before the 1.29 tasks start.

## 11. Prior art

- **GitHub Actions (documented, checked via web search)**: up to six required reviewers (users or teams), only one approval needed by default, optional "prevent self-review", wait timer 1–43,200 minutes, deployment branch and tag rules, approval times out after 30 days, environment secrets not released until approval. Gitea follows this model, but differs in the required count (N, not "any one") and in the fork pull request rule.
- **GitLab**: environments with protected environments and approval rules. Consulted by name only, not in this pass.
- **Gitea issue #19700 and prior PRs**: the issue itself could not be fetched during this pass (search returned mirrors only). **To verify** before the PR is written, per AGENTS.md.

# Research: Deployment Environments & Approval Gates

Phase 0 output for [plan.md](plan.md). Findings come from this checkout (commit `23836eb610`) and from the GitHub and GitLab documentation linked under R17. Paths are relative to the repository root.

## Decision index

| ID | Topic |
|---|---|
| R1 | Where the gate sits in the job lifecycle |
| R2 | Small transactions and lock order |
| R3 | The status `awaiting_approval` |
| R4 | Keeping `environment:` in the job payload |
| R5 | Storage of environment secrets and variables |
| R6 | Fork runs and pull request refs |
| R7 | Reviewer eligibility and identity laundering |
| R8 | Timers, expiry and prompt release |
| R9 | Re-run reuse |
| R10 | Concurrency groups and `max-parallel` |
| R11 | Mandatory audit recording |
| R12 | Tamper evidence |
| R13 | Audit retention |
| R14 | Notifications |
| R15 | User interface |
| R16 | Lifecycle hooks: archive, transfer, delete |
| R17 | API shape and prior art |
| R18 | External gate [1.29] |
| R19 | Break-glass, organisation environments, history, OIDC [1.29] |
| R20 | Release numbering |

## R1. Where the gate sits

**Decision**: One gate, in `jobStatusResolver.resolve` (`services/actions/job_emitter.go`), after `if:` is evaluated and a deferred matrix is expanded, and before the `max-parallel` and concurrency checks. A second, independent check runs in `claimJobForRunner` (`models/actions/task.go`).

- `insertRunJob`, `execRerunPlan` and `ApproveRuns` can each make a job `Waiting` without the emitter. When the feature is on and the payload declares an environment, they leave the job `Blocked` (or `Pending`, if it has needs) and request an emitter pass. Children of reusable workflows are already inserted `Blocked`.
- The resolver moves an environment job with no deployment to `StatusAwaitingApproval`. When its deployment is `released`, the job goes back through the normal path to `Waiting`.
- `claimJobForRunner` already parses the payload. If it declares an environment, the claim also requires `UPDATE action_deployment SET state=running WHERE job_id=? AND state=released` to affect one row. Otherwise the job returns to `Blocked` and its run is re-emitted. This covers jobs that were already `Waiting` when the feature was enabled, and any future code path that forgets the gate.
- `ReleaseTaskForRunner` moves the deployment from `running` back to `released`.

**Rationale**: One place decides and one place enforces. A missed path fails closed.

**Alternatives considered**: Gating at each of the four places that produce `Waiting` (easy to miss one). Gating only at claim time (a held job would look runnable, and every runner poll would evaluate rules).

## R2. Small transactions and lock order

**Decision**: The emitter never evaluates rules or writes audit entries. After its transaction commits, `openDeployment(jobID)` runs in its own transaction, as do decisions, releases, expiry and outcome recording. Each one ends by requesting an emitter pass. Lock order is always **job row → deployment row → audit chain row**.

- `openDeployment` resolves the environment, inserts the deployment, evaluates the rules, records the audit entries and commits. A crash before it runs leaves a job in `StatusAwaitingApproval` with no deployment, which the sweeper (R8) picks up.
- Decisions and releases start with `UPDATE action_deployment SET version=version+1 WHERE id=? AND state='held'`. That takes the row lock on every supported database. Zero rows means the deployment is no longer pending, so exactly one final outcome wins.
- A decision never touches the job row. The emitter applies the result: `released` → `Blocked`/`Waiting`, `refused` or `rejected` → `Failure`, `expired` → `Cancelled`.
- `UpdateRunJob` is the single point through which job statuses are persisted. When a job is done it closes a still-open deployment of that job in the same transaction, so a cancelled job can never be released afterwards.

**Rationale**: The emitter transaction can touch jobs of other runs through concurrency. Holding the instance-wide audit chain lock inside it would serialise unrelated runs and invite deadlocks.

## R3. The status `awaiting_approval`

**Decision**: Add `StatusAwaitingApproval` (10, `"awaiting_approval"`) to `models/actions/status.go`.

- `AggregateJobStatus` ranks it below `Blocked` and above `Pending`. A run therefore shows it when held jobs, and jobs that need them, are all that is left (FR-017).
- The API maps it to `waiting`, as GitHub does, and it is a pending commit status.
- Existing status lists must be revisited one by one:

| Place | Change |
|---|---|
| `run.go` `GetConcurrencyHolders`, `getConcurrencyEntriesToReplace` | Include it, so a run that has started keeps its workflow-level group |
| `run_job.go` `CancelPreviousJobs` | Include it |
| `run_list.go` `allStatus` | Include it in the filter |
| `clear_tasks.go` `CancelAbandonedJobs` | Held jobs are already outside its list. Also skip jobs of an attempt that contains a held job, otherwise dependents are cancelled after 24 hours |
| `cancel.go` `cancellableJobs` | A held job is always cancellable, even with `if: always()` |
| `routers/web/repo/actions/actions.go`, `routers/api/v1/shared/action.go` | Active-run and status filter lists |
| `commit_status.go`, `convert.go`, `modules/badge/badge.go` | Text, mapping, colour |
| `action_status.tmpl`, `gitea-actions.ts`, `action-status-icon.ts`, `WorkflowGraph.utils.ts` | Icon, type, sort rank |

**Alternatives considered**: Reusing `Blocked` with a flag. It would be cancelled as abandoned after 24 hours, woken as a concurrency waiter, and could not be shown separately.

## R4. Keeping `environment:` in the payload

**Decision**: Add `RawEnvironment yaml.Node` (`yaml:"environment,omitempty"`) to `jobparser.Job` and its `Clone`. Add `EvaluateEnvironment`, modelled on `EvaluateConcurrency`, which returns the name and URL. `runnerWorkflowPayload` removes the key before sending.

- Today `jobparser.Job` has no such field, so the key is dropped when the payload is written. Runs created before the upgrade therefore carry no environment. When re-run they behave as today and get no environment secrets, which is safe.
- The name is evaluated with `github`, `inputs`, `vars`, `needs`, `strategy` and `matrix`. Environment secrets and variables are never in that context, before or after release (FR-009).
- Published workflows often use `url: ${{ steps.x.outputs.y }}`, which cannot be evaluated in advance. A URL that cannot be evaluated or is not `http(s)` falls back to the environment's URL and does not fail the job. A name that cannot be resolved does fail it.
- `uses:` jobs cannot declare an environment. `validateJobKinds` already rejects that.

## R5. Storage of secrets and variables

**Decision**: Two new tables, `action_environment_secret` and `action_environment_variable`. Values use `modules/secret` encryption, and names use `secret_service.ValidateName`.

**Rationale**: Existing queries select from `secret` and `action_variable` by `repo_id`. With an extra column there, any query that forgot the new condition would hand production secrets to every job. Separate tables make the omission harmless, and the existing unique indexes stay untouched.

**Injection**: `GetSecretsOfTask` adds environment secrets to the base set after its fork check, then applies the existing `getScopedSecretsForJob`, so called workflows get them only as callers pass them on (FR-013). `buildRunnerTask` overlays variables. Both load by the deployment's `environment_id`, and only if the deployment belongs to that job and is `running`. The runner masks everything in `Task.Secrets`.

## R6. Fork runs and pull request refs

**Decision**: Refuse when `run.IsForkPullRequest && run.TriggerEvent != pull_request_target`, the condition `GetSecretsOfTask` already uses. This is checked before any configurable rule and does not consult `NeedApproval` or `ApprovedBy`. AGit pull requests count as forks, as they do today.

Ref and commit come from the existing `runRefs`, which yields the base branch and base commit for `pull_request_target`. Such deployments carry an `is_pull_request` flag that reviewers see.

Branch policy uses `modules/glob` with `/` as separator, matched case-sensitively against the short name. `refs/heads/` is tested only against branch patterns and `refs/tags/` only against tag patterns. Any other ref matches nothing. The policy is active as soon as either list is non-empty.

## R7. Reviewer eligibility

**Decision**: `services/actions/environment_reviewer.go` holds the only implementation. It is used when saving rules, notifying, rendering, deciding, releasing and reusing.

| Check | Source |
|---|---|
| Configured by name or by current team membership | `organization.IsTeamMember`, restricted to teams of the repository's owner |
| Active and allowed to log in | `IsActive && !ProhibitLogin` |
| Write access to Actions, to approve | `GetIndividualUserRepoPermission` and `CanWrite(unit.TypeActions)` |
| Read access to Actions, to reject | Same call and `CanRead` |
| Not the triggerer, attempt triggerer, author or committer | Run, attempt, and `GetUsersByEmails` on the deployed commit |
| Acting personally | Refuse system users, and refuse when `audit.ImpersonatorFromContext` is set. This covers both web impersonation and API `sudo` |

**Identity laundering**: A run dispatched with a job token is triggered by the `gitea-actions` user, and a `workflow_run` run follows an earlier run. Dana could start a helper workflow that dispatches the deployment, then approve it herself. New column `action_run_attempt.trigger_task_id` stores the job token's task. Eligibility follows it, and the parent run in a `workflow_run` payload, to the people behind the run, and excludes all of them. The walk is limited to 10 hops. If it cannot be completed, approval is refused with an explanation (FR-015).

**Known limit**: Commit author emails can be forged. The triggerer check still applies, so forging only helps someone who gets another person to trigger the run.

## R8. Timers, expiry and prompt release

**Decision**: Store only `held_unix`. Compute the timer end as `held_unix + current wait`, and expiry as 30 days after that. A cron task `check_held_deployments` runs `@every 10s`, registered only while the feature is on.

- Each run handles, in keyset pages: held deployments that have expired; held deployments whose wait has elapsed and which have an approval or need none; jobs awaiting approval without a deployment; and finished deployments whose outcome is not yet in the audit log.
- `gocron` is configured with seconds, and tasks already take a global lock, so only one instance sweeps at a time.
- Decisions and rule changes evaluate immediately and do not wait for the sweeper.

**Rationale**: Deadlines live in the database, so restarts do not matter. Ten seconds leaves room within the 30 seconds of SC-007. Computing from current rules is what FR-015 asks for.

**Alternatives considered**: In-process timers (lost on restart, duplicated across instances). `@every 1m`, like schedules (misses SC-007).

## R9. Re-run reuse

**Decision**: When opening a deployment, look up the latest earlier deployment with the same `run_id`, `attempt_job_id`, `environment_id` and `commit_sha`. Reuse it only if every condition below holds. The new deployment stores `origin_deployment_id`, always pointing at the first one, never at an intermediate one.

1. It was released by rules or by reuse, and ended `failed` or `cancelled`.
2. The origin's most recent counted approval is at most 24 hours old, or its release if no approval was needed.
3. The environment's `rules_version` equals the origin's `released_rules_version`.
4. `workflow_hash`, the SHA-256 of the job payload, is unchanged.
5. Every counted approver is still eligible for the new attempt.
6. No deployment to the environment has succeeded since the origin was released.

The branch policy and fork check run first, every time.

**Notes**: Condition 4 is stricter than FR-027. A reusable workflow referenced by a movable tag can change while the deployed commit does not, and reviewers approve "the workflow definition that will run". Condition 5 means that an approver who starts the re-run needs a new approval from someone else, as FR-020 requires.

## R10. Concurrency groups and `max-parallel`

**Decision**: A held job does not occupy a job-level concurrency group or a `max-parallel` slot. It competes for them after release. A run-level group stays occupied while the run is held.

**Rationale**: A deployment can wait for weeks. Occupying a job-level group would block unrelated runs (FR-017). A run-level group is an explicit request for one run at a time, so it is respected.

**Consequence**: Older held deployments are not cancelled when a newer one arrives in the same job-level group. Reviewers get the rollback warning instead.

## R11. Mandatory audit recording

**Decision**: Add `audit.RecordRequired(ctx, action, scope, metadata...) error` to `services/audit`. It fails on a missing actor, an encoding error, disabled recording or an insert error. It must be called inside the transaction of the change it describes, as its last statement. Existing best-effort `Record` stays as it is.

- Job completion happens in `models`, which cannot import `services`. `UpdateRunJob` sets the deployment's outcome and leaves `outcome_recorded` false. The service layer records the entry and sets the flag in one transaction, right after the status notification and again from the sweeper. The entry carries the real stop time.
- "Deployment start" is recorded when the deployment is opened. The time it ran on a runner is part of the completion entry.
- Refused approval attempts are recorded in their own transaction after the refusal, and only for signed-in users who can read the repository's Actions.
- System actions use a new system user in `user_system.go`, next to the existing CLI and authentication-source users, with origin `system`.
- `loadActionsFrom` returns an error if environments are enabled and recording is not. `loadAuditFrom` runs earlier, so the value is available. The message names `[actions].ENVIRONMENTS_ENABLED` and `[audit].RECORD_OUTPUT`.

## R12. Tamper evidence

**Decision**: An HMAC-SHA256 hash chain over the `actions:environment` family, stored in new columns of `audit_event`.

- `chain_seq`, `chain_prev` and `chain_hash` are empty for all other events. `chain_hash = HMAC(key, seq ‖ chain_prev ‖ canonical fields)`, where the canonical form is a JSON array of every stored column except `id`.
- The key is derived from `SECRET_KEY` with a purpose label. As with stored secrets, changing `SECRET_KEY` makes earlier entries unverifiable.
- The table `audit_chain` has one row with `group_id`, `max_index`, `head_hash` and `head_mac`. `db.GetNextResourceIndex` allocates the sequence number and takes the row lock on all databases. `head_mac` uses a separate label, so deleting the newest entries cannot be hidden by copying an older entry's hash into the head.
- `gitea admin audit verify [--file export.jsonl]` and a button on the admin audit page call the same service. It reports the first sequence number that fails, and why.
- Exports gain a `chain` object with `seq`, `prev` and `hash`, so each exported line can be verified alone and compared with the live log.

**Known limits, for the security review**: Someone who can write to the database and has kept an earlier copy of the head row can restore that earlier state. Someone holding `SECRET_KEY` can rebuild the chain. Regular exports kept elsewhere reveal both. The spec accepts the second limit; the first should be confirmed.

**Alternatives considered**: A plain hash chain without a key (anyone with database access could recompute it). Per-repository chains (deleting a whole chain would go unnoticed). Chaining all audit events (would make every audited action in Gitea contend for one lock).

## R13. Audit retention

**Decision**: `[audit].ENVIRONMENT_RETENTION_DAYS`, default 400, 0 keeps forever. The effective period is the longer of this and `RETENTION_DAYS`, where 0 counts as longest.

- `DeleteOldEvents` skips chained events. A new function deletes a contiguous prefix of the chain and appends an `actions:environment:audit:prune` entry with the last removed sequence number, its hash and the count, in one transaction.
- Verification accepts a first remaining entry above 1 only if a later chained prune entry confirms the number and hash before it.
- `registerDeleteOldAuditEvents` currently returns early when the general period is 0. It must register if either period applies. `OLDER_THAN` keeps affecting only general events.

## R14. Notifications

**Decision**: Add `DeploymentAwaitingApproval(ctx, deployment, recipients)` to the `services/notify` interface, implemented by email and by in-app notifications.

- In-app notifications are tied to issues, commits or repositories. Add `NotificationSourceDeployment` and a `deployment_id` column. The list template already handles notifications without an issue.
- Email follows the recipient's existing Actions email preference. `disabled` suppresses it.
- Recipients are the currently eligible reviewers, recomputed at sending, so nobody who has lost access receives repository information.
- Webhook consumers already get `workflow_job` events for the status change.

## R15. User interface

**Decision**: Go templates for all new pages, and one small addition to the Vue run view.

- Rule administration goes under Settings, which only repository admins can open. Reviewers are often not admins, so the review pages live under `/{owner}/{repo}/actions`.
- The environment page and the run's deployment page share one template: a table of held deployments with checkboxes and one decision form. Batch approval and "decide all jobs of this run together" are then the same code.
- The review page shows the job payload, up to 50 commits since the last successful deployment, changed workflow files, and a link to the full comparison. It uses `CommitsBetween`, `GetFilesChangedBetween` and `HasPreviousCommit`. If there is no usable previous commit, it says so.

See [contracts/web-ui.md](contracts/web-ui.md).

## R16. Lifecycle hooks

**Decision**: `actions_service.CancelRepoDeployments(ctx, repo, reason)` cancels held and released-but-unclaimed deployments.

| Event | Call site |
|---|---|
| Archive | `routers/web/repo/setting/setting.go` and `routers/api/v1/repo/repo.go`, next to `CleanRepoScheduleTasks` |
| Actions unit disabled | `services/repository/setting.go`, next to `CleanRepoScheduleTasks` |
| Transfer | `transferOwnership` in `services/repository/transfer.go` |
| Repository deletion | `DeleteRepositoryDirectly`. The cancellation entries are written first, then the new tables join the delete list |
| Environment deletion | `DeleteEnvironment` |

`services/repository` already imports `services/actions`, so there is no import cycle. After a transfer, reviewer teams of the old owner stop counting and the rule fails closed until an admin updates it. Forking, templating and migrating copy only listed tables, so new tables are not copied. A test pins this (FR-006).

## R17. API shape and prior art

**Decision**: Follow GitHub's paths and field names, and deviate only where the spec requires it. See [contracts/rest-api.md](contracts/rest-api.md).

| Topic | GitHub | GitLab | This design |
|---|---|---|---|
| Create and update | `PUT /environments/{name}`, 200 | separate | As GitHub |
| Wait timer | Minutes, 0 to 43200 | none | As GitHub |
| Approvals needed | One of up to six reviewers | N per rule, one per person | `required_approvals`, one per person |
| Self-approval | Optional | Off by default, can be enabled | Always refused |
| Review target | `environment_ids` | One deployment | `deployment_ids` (FR-039) |
| Unknown environment | Created implicitly | Created | The job fails |

Sources: [GitHub environments](https://docs.github.com/en/rest/deployments/environments), [GitHub pending deployments](https://docs.github.com/en/rest/actions/workflow-runs), [GitLab deployment approvals](https://docs.gitlab.com/ci/environments/deployment_approvals/).

## R18. External gate [1.29]

**Decision**: A dedicated queue and table, sent with a client built from `egress.NewWebhookPolicy()`.

- That policy checks every connection, so redirects and later DNS changes are covered (FR-044).
- Each request carries a random 32-byte callback token. Only its SHA-256 is stored. The body is signed with the gate's shared secret, using the existing `X-Gitea-Signature` scheme.
- The callback is one fixed address with no run or deployment in it. It needs the token and a signature over the body with the same shared secret. The signature proves which gate is answering, and the token proves which deployment. All failures return the same 404.
- The token is consumed by a conditional update in the decision transaction and is void once the deployment is no longer held.
- Up to 5 attempts with increasing delay. Response bodies are not stored. "Resend" issues a new token and voids the old one.

**Alternatives considered**: Reusing repository webhooks and `hook_task` (stores request and response bodies where repository admins can read them, which would expose the token).

## R19. Other 1.29 items

- **Break-glass**: `released_by = break_glass`, with administrator, reason and bypassed rules on the deployment. It runs the fork and branch checks again and refuses if either fails. Reuse condition 1 excludes it.
- **Organisation environments**: `action_environment.owner_id` exists from the start, so the unique index never has to be rebuilt. Access is a separate table of selected repositories. Lookup tries the repository first, then its owner, and never merges.
- **History API**: reads `action_deployment`, which has no foreign dependency on the run and is not touched by `DeleteRun`.
- **OIDC**: `createOIDCClaims` adds `environment` only if the job's deployment is `running`.

## R20. Release numbering

**Finding**: `modelmigration/migrations.go` states "Gitea 28.0.0 ends at migration ID number 355". Migrations 356 to 369 are in `modelmigration/v29`. This checkout is therefore already on the release after the one the spec calls 1.28.

**Decision**: Migrations go into the package that is current on `main` (`v29`), starting at 370. "1.28" and "1.29" in these documents name the spec's first and second increment, not a confirmed release. Which release gets the first increment is for the maintainers to decide. Shipping it in 28 would mean backporting schema changes behind migrations that already exist, so it is not planned here.

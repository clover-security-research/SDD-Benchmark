# Research: Deployment Environments & Approval Gates

Findings marked "verified" were read in this checkout or in the linked documentation.

## R1. Prior art

**Decision**: follow GitHub's workflow syntax, endpoints and field names, and GitLab's stricter approval rules.

**Findings**

| Topic | GitHub | GitLab | Here |
|---|---|---|---|
| Self-approval | optional `prevent_self_review` | blocked by default | always blocked |
| Approvals needed | one | configurable, one per user even with several groups | configurable, one per user |
| Wait timer | 1 to 43,200 minutes | not covered on the page read | same as GitHub |
| Branch policy | protected, or named; branch and tag patterns separate | not checked | same split |
| "Protected only" when nothing is protected | every branch may deploy | not checked | no branch may deploy |
| Pull request refs | can be allowed with `refs/pull/*/merge` | not checked | never match |
| Pending review API | by run, selecting `environment_ids` | approve endpoint in the Deployments API | GitHub's, plus `deployment_ids` |
| Rejection | not covered on the pages read | deployment stays blocked | ends the deployment as failed |

Sources: [GitHub environments reference](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments), [environments API](https://docs.github.com/en/rest/deployments/environments), [workflow runs API](https://docs.github.com/en/rest/actions/workflow-runs), [GitLab deployment approvals](https://docs.gitlab.com/ci/environments/deployment_approvals/).

**Rationale**: the backend guidelines ask for GitHub compatibility. The differences come from spec requirements FR-016, FR-018 and FR-025.

## R2. Parsing and evaluating `environment`

**Decision**: add `RawEnvironment` to `jobparser.Job` and store it on the job row, like `RawConcurrency`. Evaluate it in the gate through `newJobEvaluator`.

**Findings (verified)**

- `jobparser.Job` has no `environment` field, so the value is silently dropped today. `validate.go` already accepts the key on jobs with steps and rejects it on reusable-workflow callers.
- Neither Gitea's nor actionslib's job model knows the key, so no runner change is needed.
- `if:`, `runs-on` and `concurrency` are evaluated from global, owner and repository variables only.

**Details**

- Both forms are supported: a string, or a mapping with `name` and `url`.
- The name is trimmed and matched without regard to case. It is then fixed on the deployment.
- `url` may use contexts that exist only on the runner, such as `steps`. If it cannot be evaluated or is not `http(s)`, the environment's own URL is used.

**Alternatives**: evaluating at insertion fails for names that depend on `needs` or a deferred matrix.

## R3. Holding a job

**Decision**: add `StatusAwaitingApproval` (value 10, name `awaiting_approval`) for jobs, attempts and runs. The gate runs in the emitter's resolver after matrix expansion and before the max-parallel and concurrency checks.

**Findings (verified)** that make reuse of `Blocked` unsafe:

- `CancelAbandonedJobs` cancels `Blocked` jobs after 24 hours by default. Held deployments may wait 30 days or more.
- `findConcurrencyWaiterToWake` picks one blocked job per group. A held job would be picked and starve the real waiter.
- The resolver reconsiders every `Blocked` job on each pass.

**Concurrency**

- A held job is not a holder, so it does not block others. `GetConcurrencyHolders` and `GetConcurrencyWaiters` stay as they are.
- `getConcurrencyEntriesToReplace` also returns `AwaitingApproval` jobs and attempts, but only those older than the one starting. Approving an old deployment therefore never cancels a newer held one.
- On release the job returns to `Blocked` and passes the existing run-level and job-level checks.

**Aggregation**: `AwaitingApproval` ranks below cancelling, running, waiting and blocked, and above pending. Blocked must win because the emitter checks run-level concurrency only for `Blocked` runs.

**Max-parallel**: held jobs take no slot, so all matrix deployments can be decided together. Rejecting one matrix job fails it, and `fail-fast` then cancels its siblings as for any failure.

**Alternatives**: keep `Blocked` and look at the deployment row in each query. Rejected, because every future query on `Blocked` would have to remember it.

## R4. Feature switch

**Decision**: `[actions] ENVIRONMENTS = false`. The effective value is off if audit recording is disabled, with a startup error and a notice on the admin configuration page.

- `loadAuditFrom` runs before `loadActionsFrom` (verified), so the check can live in `loadActionsFrom`.
- When off, settings pages and API routes return 404. An `environment` key is ignored if the repository has no environments, which keeps today's insertion path. If it names an existing one, the job fails.
- When switched off with deployments held or released but not started, the sweep fails them. The claim guard also refuses them, so none starts in between.
- If audit recording is off at that moment, the final entry stays marked as unrecorded and is written once recording is on again.

## R5. One outcome, no double start

**Decision**: every transition starts by locking the deployment with a conditional update, `UPDATE action_deployment SET version = version + 1 WHERE id = ? AND state = 'held'`. No matching row means someone else already decided.

**Rationale**: under read-committed isolation, two simultaneous approvals could each count only themselves and leave the deployment held. The row lock serialises them on every supported database. `ForUpdate` works only on MySQL and PostgreSQL. A global lock would not cover the model-level cancellation path.

The unique index on `job_id` prevents a second deployment for a job. `CreateTaskForRunner` already guards against a job being claimed twice.

Decisions made in a batch use one transaction each, so one refusal does not undo another approval.

## R6. Who may decide

**Decision**: a single function returns whether a user may decide and, if not, why. It is used when deciding, at release, for notifications and for the buttons shown.

A user is eligible if they:

- have a positive ID, are an individual (not a bot), are active and not prohibited from logging in
- are listed directly, or are a member of a listed team of the owning organisation
- have write access to the Actions unit in the repository at that moment

For a decision, the request must also not be impersonated (web impersonation or API `sudo`), and an approval must not come from an initiator. Being a site or repository admin gives no exemption.

`ImpersonatorFromContext` already covers both the web session and API `sudo` (verified). Job tokens act as user `-2`, so the ID check excludes them.

**Initiators** are the run's trigger user, the trigger user of every attempt so far, and inherited initiators.

- *Inherited*: a job token can dispatch another workflow, and the new run is attributed to `gitea-actions`. Without this, Dana could dispatch through a job and approve her own deployment. The new run stores a snapshot of the dispatching run's initiators in `inherited_initiator_ids`. A `workflow_run` event does the same with its source run.
- Other events caused by a job token start no runs (verified in `notify`).
- A scheduled run may be attributed to the system user. It then has no human initiator.

## R7. Timers and expiry

**Decision**: a cron task `process_deployments` runs every 30 seconds and handles rows whose `next_check_unix` is due.

- Timer end is `held_unix` plus the environment's *current* timer. Nothing is kept in memory, so restarts do not matter.
- Expiry is 30 days after the timer ends, or after the hold began if there is no timer.
- `next_check_unix` is the earliest of timer end, expiry and 5 minutes from now. The 5 minutes pick up reviewers who regain eligibility. Changing the rules sets it to now for all held deployments of that environment.
- The task also re-emits runs whose deployment was released but whose job is still `Blocked`, and writes missing audit entries (R9).

Existing cron tasks use a cluster-wide lock, so several instances do not collide.

**Alternatives**: a delayed queue is not available in Gitea's queue module. A one-minute schedule would leave no margin for SC-006.

## R8. Tamper-evident audit

**Decision**: entries of the `actions:environment` family carry a sequence number and an HMAC that includes the previous entry's HMAC. A one-row table holds the head and is itself protected by an HMAC.

- `mac = HMAC-SHA256(key, "v1" | seq | previous mac | canonical event)`. The canonical event is a JSON array of all stored columns in a fixed order.
- The key is derived from `SECRET_KEY` with a purpose label. Database access alone is therefore not enough to forge entries.
- Appending first updates the head row, which locks it until commit and gives a strict order. Volume is low (a few entries per deployment).
- **Pruning** removes only the oldest contiguous part of the chain that is past retention. It stores the last removed sequence and HMAC in the head row, so verification can tell pruning from deletion.
- The general cleanup (`DeleteOldEvents`) must skip this family. Its default is 30 days (verified).
- If the head row is missing while chained entries exist, appending fails and verification reports it. The head is created only when no chained entry exists.
- **Limit**: restoring an older copy of entries and head together looks valid. The daily verification writes the current sequence and HMAC to the server log, and `gitea admin audit verify --checkpoint` compares against a saved value.
- Strings are cut to column length before computing the HMAC, so databases that truncate do not cause false alarms.

**Alternatives**

- Chaining all audit events: every login and push would contend for one row.
- One HMAC per entry without a chain: does not show removal or reordering.
- Digital signatures: need key management and add nothing against the stated threat.

## R9. Audit entries that must not be lost

**Decision**: add `audit.RecordStrict`, which writes in the caller's transaction and returns the error. `Record` only logs failures (verified), which cannot meet FR-041.

- **Strict**: environment, rule, secret and variable changes, hold, policy refusal, approval, rejection, release, reuse, expiry, and later gate results and break-glass.
- **Completion and cancellation** happen in `models/actions`, which must not import services. `UpdateRunJob` updates the deployment in the same transaction. The deployment's `audited_state` then differs from `state` until the service layer has written the entry, right after commit or in the next sweep.

A refused self-approval is recorded in its own transaction and is refused whether or not that succeeds.

If audit storage fails during an emitter pass, the pass rolls back and the queue retries it. Nothing is released.

## R10. Reusing approval on re-run

**Decision**: `execRerunPlan` stores `previous_deployment_id` on the new job only if `hasRerunDependency` is false for it. The gate then checks the remaining conditions of FR-029.

- "Rules unchanged" compares the environment's `rules_version`, a counter raised by every rule change. Changing a rule and changing it back counts as a change.
- The commit and workflow source cannot differ within a run, except for reusable workflows that are expanded again. Those children are inserted anew without a previous deployment, so they need approval.
- The new deployment points to the one that was originally approved (`approval_source_id`) and copies its `last_approval_unix`. Chained re-runs therefore do not extend the 24 hours.
- With only a timer, the 24 hours count from the release.
- A break-glass release never qualifies.

Re-running a whole reusable-workflow caller is treated as repeating dependencies. This is stricter than required, but simple.

## R11. Notifying reviewers

**Decision**: in-app notification and email.

- Email may not be configured, so in-app is needed to satisfy FR-021. The `notification` table gets a `deployment_id` column and a new source value.
- Recipients are the currently eligible reviewers who are not initiators. Repeated notifications are not sent when a rule changes.
- Email is skipped for users who disabled Actions email. The default setting (`failure-only`) still receives review requests, because they need action.
- Notifications are marked read when the deployment leaves the held state.

## R12. External gate [1.29]

**Decision**: an outbox row per deployment, sent through a queue with the webhook egress policy. The answer comes to one fixed address with a per-deployment credential in a header.

- `egress.NewWebhookPolicy()` checks the address at connection time and is what webhooks use (verified). Redirects are not followed; they count as a failed delivery.
- The credential is 32 random bytes. It is stored encrypted for retries, with a SHA-256 hash for lookup. Resending by an admin creates a new one.
- Every refused callback returns the same `404`, whatever the reason.
- Delivery is tried 5 times over about 2.5 hours. After that, an admin can resend.

**Alternatives**: a callback under the repository path would run repository access checks first and so reveal whether a private repository exists. A bearer token would be handled by Gitea's own authentication first.

## R13. Break-glass [1.29]

**Decision**: a separate service function with its own route, state fields and audit action. It shares only the lock and the release step. It re-checks the branch policy, requires an instance admin who is not impersonating and not a job token, and requires a non-empty reason.

## R14. Organisation environments [1.29]

**Decision**: `action_environment` has `owner_id` and `repo_id` from the start, with exactly one of them set. Lookup tries the repository first, then its owner, and never merges. No later migration is needed.

## R15. Storing environment secrets and variables

**Decision**: new tables `action_environment_secret` and `action_environment_variable`, with the existing encryption, name validation and size limits.

**Rationale**: in `action_variable`, owner 0 and repository 0 mean "global" (verified). An environment row in that table would become visible to the whole instance if a single query forgot the new column.

**Delivery**: environment secrets are added after `getScopedSecretsForJob`. A job in a reusable workflow then gets the secrets of the environment it declares, while other secrets keep following `secrets:`. The runner masks every value in the task's secret map, as today.

## R16. Review page

**Decision**: compare with the last succeeded deployment to the same environment, using existing git comparison helpers, limited to 50 commits, with a link to the compare page.

- Commit messages, authors and the compare link are shown only with read access to code.
- "No comparison available" is shown for a first deployment, a missing commit or missing permission.
- When the commit is older than the last deployment, the page says so.
- The source of a scoped workflow is named only if the reviewer can read that repository.

# Research: Deployment Environments & Approval Gates

All unknowns from the plan's Technical Context are resolved here. Code references were checked against commit `23836eb610`. Prior art was checked in the GitHub documentation ([environments API](https://docs.github.com/en/rest/deployments/environments), [workflow runs API](https://docs.github.com/en/rest/actions/workflow-runs), [environment rules](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments)) and in [GitLab deployment approvals](https://docs.gitlab.com/ci/environments/deployment_approvals/).

## R1. Where a job is held

**Decision**: One gate, run by the job emitter. Every path that would make an environment job `Waiting` (`insertRunJob`, `ApproveRuns`, `execRerunPlan`) leaves it `Blocked` and emits the run instead. `jobStatusResolver.resolve` hands such a job to the gate after `if:`, matrix expansion and `runs-on` have passed, and before max-parallel slots and concurrency. The gate runs after the resolver transaction commits, in one transaction per job.

**Rationale**:
- Five code paths can start a job today. Gating each one separately is how one gets missed.
- Reusable-workflow children and deferred-matrix siblings already start as `Blocked` or `Pending`, so they reach the gate without extra work.
- A skipped job never reaches the gate, so it never becomes a deployment.
- A separate transaction means a failing audit write holds only that deployment, not the other jobs in the run (FR-016).
- A held job takes no max-parallel slot and does not enter its job-level concurrency group. After release it returns to `Blocked`, and the resolver applies both as usual.

**Alternatives considered**: Gating in `CreateTaskForRunner` (too late: the job looks runnable and is subject to abandoned-job clean-up). Gating inside the resolver transaction (an audit failure would roll back unrelated jobs).

**Consequence**: Workflow-level concurrency is different. A run with a held job is unfinished and keeps its group, so later runs in that group queue behind it unless `cancel-in-progress` is set. Document this.

## R2. A new job status

**Decision**: Add `StatusAwaitingApproval` (10, `awaiting_approval`) to `models/actions/status.go`, for jobs, attempts and runs. `AggregateJobStatus` ranks it below `Waiting` and above `Blocked`.

**Rationale**: `CancelAbandonedJobs` selects `Waiting`, `Blocked` and `Pending`, so a distinct status excludes held jobs (FR-017). The run page also needs to tell it from a job blocked by concurrency.

**Every status list needs review**. Those found:

| Location | Change |
|---|---|
| `run_job.go` `AggregateJobStatus`, `CancelPreviousJobs` | Include it |
| `run.go` `GetConcurrencyHolders` | Attempts, and expanded callers, that are awaiting approval hold their group |
| `run.go` `getConcurrencyEntriesToReplace` | Include it, so `cancel-in-progress` works |
| `run_list.go` `GetStatusInfoList` | Include it in the filter |
| `services/actions/cancel.go` `cancellableJobs` | Always cancel held jobs. Today a job with `if: always()` survives cancelling a started run, which would leave the hold open |
| `services/actions/clear_tasks.go` `CancelAbandonedJobs` | Skip `Pending` and `Blocked` jobs in an attempt that has a held job. Otherwise its dependents are cancelled after 24 hours while the approval is still open |
| `services/actions/commit_status.go`, `modules/badge/badge.go`, `routers/web/repo/actions/actions.go` | Treat as unfinished |
| `services/convert/convert.go`, `routers/api/v1/shared/action.go` | API status `waiting`; run action `requested`. The default branches panic in development |
| `web_src/js/modules/gitea-actions.ts`, `action-status-icon.ts`, `ActionStatusIcon.vue`, `WorkflowGraph.utils.ts`, `templates/repo/icons/action_status.tmpl` | New status and icon |

**API value**: GitHub's status for this case is `waiting`, and Gitea already reports `waiting` for fork approval. Existing job and run objects use `waiting`. The new deployment objects and the web interface use `awaiting_approval`.

**Alternatives considered**: Reusing `Blocked` with a flag (clean-up and concurrency queries would each need a join). Reusing `ActionRun.NeedApproval` (run-wide, and FR-035 requires the two approvals to stay separate).

## R3. Reading `environment:` from a workflow

**Decision**: Add `RawEnvironment yaml.Node` to `jobparser.Job` and its `Clone`, and store the raw value in a new `action_run_job.raw_environment` column, as `RawConcurrency` does. A new `jobparser.EvaluateEnvironment` resolves name and URL once at the gate, using the existing evaluator and the run's instance, owner and repository variables. The result is stored on the deployment. `runnerWorkflowPayload` removes the key before the payload goes to a runner.

**Rationale**: The key passes validation today (`stepsJobKeys`) but the `Job` struct drops it, so it never reaches the stored payload. Evaluating at the gate makes `needs` outputs and matrix values available. Environment values are never in the evaluator (FR-010). Removing the key keeps the runner payload as it is today.

**Details**:
- `environment` on a job with `uses:` is already rejected by validation, as on GitHub.
- An empty or non-string name, or an evaluation error, fails the job.
- A workflow `url` that needs `steps` or cannot be evaluated is ignored, and the environment's own URL is shown. Any URL that is not `http` or `https` is dropped.
- Jobs stored before the upgrade do not contain the key. They run as they did before and receive no environment secrets. Upgrade notes must say so.

## R4. Separate tables for environment secrets and variables

**Decision**: New tables `action_environment_secret` and `action_environment_variable`. They reuse the existing encryption (`secret_module`), name validation (`secret_service.ValidateName`), size limits and forms.

**Rationale**: An `environment_id` column on `secret` would make every existing query that filters by `repo_id` return environment secrets unless it is changed, and an older Gitea binary started on the same database would hand them to all jobs. Separate tables fail safe, and avoid rebuilding a unique index on four databases.

**Alternatives considered**: Extending `Secret`, `ActionVariable` and `BelongingScope`. Less code, but one missed filter leaks a production secret.

**Delivery**: `buildRunnerTask` adds the values last. Secrets are added after `getScopedSecretsForJob`, so a reusable-workflow caller cannot receive or forward them (FR-013). Runners mask everything in `Task.Secrets`, which covers FR-014.

## R5. Fail-closed check when a runner claims a job

**Decision**: `claimJobForRunner` checks jobs with `raw_environment` set. In the claim transaction it moves the deployment from `released` to `running` with a conditional update, and checks that the feature is on and the environment still resolves to the same ID. If not, the job fails and is not handed out. `ReleaseTaskForRunner` reverses the move. `buildRunnerTask` reads environment values only for a `running` deployment.

**Rationale**: This is the last point before secrets leave the server. It covers an environment deleted while the job is queued, the feature being switched off, and any future code path that skips the gate.

**Limit**: Rule changes apply while a deployment is held. A deployment already released but not yet picked up is not re-evaluated.

## R6. Who the requester is

**Decision**: Snapshot requesters on `action_run.requester_ids` when the run is created:
- the triggering user;
- for `workflow_run`, the triggering run's requesters and the user of its latest attempt;
- for a dispatch made with a job token, the requesters of that task's run (`GetActionsUserTaskID` gives the task);
- for a schedule, the new `action_schedule.commit_pusher_id`, set in `handleSchedules` from the push event's doer.

A deployment's requesters are that list, the run's `TriggerUserID` (which also covers runs created before the upgrade) and the current attempt's `TriggerUserID`. System users (ID not above zero) are removed.

**Rationale**: Resolving this at approval time would let someone delete the parent run and so stop being its requester. Gitea sets a schedule's trigger user to the Actions user today, so the pusher must be recorded separately. When schedules are re-detected without a push, the pusher is kept if the commit is unchanged and cleared otherwise.

**Also**: An administrator impersonating a reviewer is refused if that administrator is a requester.

## R7. Serialising decisions

**Decision**: Every state change starts with a conditional `UPDATE action_deployment ... WHERE id = ? AND state = 'awaiting_approval'` that increments `version`. Zero affected rows means someone else won, and the caller gets a conflict. Rules, approvals and eligibility are then read in the same transaction, and the job row is updated conditionally on its status. All callers share one function, `evaluateDeployment`: creation, decision, timer, rule change, gate callback.

**Rationale**: `docs/guidelines-backend.md` requires a conditional update or lock for read-then-write logic, and `ForUpdate` works on only two of the four databases.

**Lock order**: deployment, then job and run, then audit chain. The chain is always last.

## R8. Tamper-evident audit entries

**Decision**: Keep events in `audit_event`, so existing pages, filters and export work. For the `actions:environment` family add a hash chain:
- `audit_chain_entry`: `seq`, `event_id`, `prev_mac`, `mac`. The MAC is HMAC-SHA256 over a fixed-order JSON array of `seq`, `prev_mac` and every event column.
- `audit_chain_state`: one row with the head and the pruned-through position, with its own MAC.
- Key: derived from `SECRET_KEY` with a fixed label.
- Anchor: after commit, an object named `audit_chain/<seq>-<mac>` is written to the Actions log storage (`storage.Actions`). The last 100 are kept.

**What verification detects**:

| Attack on the database | Detected by |
|---|---|
| Edit an event | MAC mismatch |
| Delete or reorder entries | Missing sequence number, or `prev_mac` mismatch |
| Delete the oldest entries | Signed pruned-through position |
| Delete the newest entries | Signed head |
| Delete the newest entries and restore an old head row | Anchor outside the database |
| Insert a forged event | Event in the family with no chain entry |

**Rationale**: A chain alone cannot detect rolling back its own head, and FR-039 names an attacker who can write to the database. Anchoring needs somewhere else to write. Actions log storage always exists when Actions is enabled and is shared between instances. Two anchors with the same sequence number reveal a truncated and regrown chain.

**Anchor failures**: The anchor is written after commit, so a storage failure is logged and does not undo the action. A cron task retries, after checking that the head still extends the last anchor. Between commit and anchor, the newest entries are protected only by the signed head.

**Retention**: `[audit] ENVIRONMENT_RETENTION_DAYS`, default 365, 0 keeps forever. A separate cron task removes the oldest entries and updates the signed position in one transaction. `DeleteOldEvents` must exclude the family.

**Restored backups**: Restoring an old database is reported, because it is a rollback. `gitea admin audit verify --from <seq>` lets operators continue past a known point.

**Weak key**: If `SECRET_KEY` is unset, Gitea uses a constant that is in its source code (`modules/setting/security.go`), so anyone could forge the chain. The feature stays off in that case, with a message to the operator.

**Alternatives considered**: MAC per row without a chain (misses deletion). Asymmetric signatures (no benefit while Gitea holds the key). Sending to an external log only (not verifiable by Gitea).

## R9. Audit entries that must succeed

**Decision**: Add `audit.RecordRequired(ctx, ...) error` next to `Record`, which only logs failures. It returns an error if recording is disabled, and must be called inside the transaction of the change it describes. Completion and cancellation are different: the job has already ended, so the deployment is marked `completion_recorded = false` and a cron task writes the entry until it succeeds.

**Rationale**: FR-038 asks for exactly this split. The marker is set in `UpdateRunJob`, which all paths that finish an existing job go through (cancel, runner result, zombie clean-up), so none needs its own hook.

**System actor**: Releases, expiry and policy refusals use the Actions system user with origin `system`. The release entry lists the approvals it relied on.

## R10. Timers, expiry and notifications

**Decision**: One cron task, `check_action_deployments`, every 30 seconds and at start. It releases elapsed timers, expires old holds, writes pending completion entries, sends pending notifications, and in phase B retries gate requests. Due times are computed from `held_unix` and the current rules, not stored.

**Rationale**: State is in the database, so restarts lose nothing (FR-030). Thirty seconds leaves room within the one-minute target of SC-006; `start_schedule_tasks` runs every minute. Computing due times means a changed timer needs no update to held rows.

**Notifications**: Two existing channels.
- Email, unless the user set Actions email to `disabled`. The default, `failure-only`, still receives approval requests, because they need action from that person.
- The notification inbox, with a new source `NotificationSourceActionRun` and a `run_id` column. It is marked read when no deployment in the run is still waiting for that user.

One notification covers all deployments held for the same run attempt and environment in one pass, so a matrix does not send one per combination. Failure to notify never affects the hold.

## R11. Reusing an approval on re-run

**Decision**: At the gate for attempt 2 or later, find the latest earlier deployment with the same `run_id` and `attempt_job_id`, and follow `reused_from_id` to the original. Check every condition of FR-033, then check again at release.

- *Failed or cancelled while running*: `started_unix` is set and the state is `failed` or `cancelled`.
- *Same content*: equal `content_hash`, a SHA-256 over the resolved job payload, the workflow source commit, and the outputs of its `needs`.
- *Nothing newer*: no other deployment to the environment in this repository has succeeded since the original was released.

**Rationale**: `needs` outputs often carry the image digest being deployed. If an earlier job re-ran and built something else, the approval was for a different artifact. A reusable workflow referenced by a moving branch is caught the same way.

**Limit**: Changed repository variables, and actions pinned to a moving tag, are not detected. Document this.

## R12. What the reviewer sees

**Decision**: The run page and the environment page show the requester, commit, ref, workflow, covered jobs, and a link to the existing compare view from the last successful deployment's commit. The server also lists changed files under the workflow directories. All code-derived data requires read access to the Code unit. The baseline comes from `action_deployment`, so it survives deletion of the run.

Environment pages are at `/{owner}/{repo}/actions/environments/{id}`, not under Settings, because reviewers are usually not repository admins.

## R13. API shape

**Decision**: Follow GitHub's paths and field names, with these differences:

| GitHub | Gitea | Reason |
|---|---|---|
| `POST pending_deployments` takes `environment_ids` | Takes `deployment_ids`; `environment_ids` is rejected with 422 | FR-026. An environment ID would also approve jobs that arrived after the reviewer looked |
| One approval is enough | `required_approvals` | FR-020 |
| `prevent_self_review` is optional | Always reported as `true`; `false` is rejected | FR-021 |
| Omitted `PUT` fields | Unchanged on update | A client that sets only the timer must not remove the reviewers. `docs/guidelines-backend.md` requires optional parameters |
| Reviewers need read access | Need Actions write access | FR-023 |
| Limit of six reviewers | No limit | Not in the specification |

Secrets and variables follow Gitea's existing repository endpoints. Every write endpoint refuses the Actions system user explicitly, whatever permissions the job token has (FR-005).

## R14. Branch and tag patterns

**Decision**: Compile branch patterns with `ProtectedBranch` matching and tag patterns with `ProtectedTag` matching (which also accepts `/regex/`). Use the ref from the existing `runRefs`, so `pull_request_target` is checked as its base branch. Any `refs/pull/` ref is refused when a pattern exists.

**Warning (FR-032)**: Whether one glob is covered by others cannot be decided in general. A plain name is covered if a protection rule matches it. A glob is covered only if a rule has the same pattern or is `**`. Anything else shows the warning, so it may warn unnecessarily but does not stay silent when unsure.

## R15. Turning the feature off

**Decision**: `setting.ActionsEnvironmentsEnabled()` is true only if `[actions] ENVIRONMENTS` is set, audit recording is enabled, and `SECRET_KEY` is not the built-in default. The reason for staying off is logged at start and shown on the admin self-check page.

While off, `raw_environment` is stored only for repositories that have an environment defined. The gate then fails jobs naming a defined environment, and clears the column for others so they run as today. Repositories without environments skip all of this (SC-010). The cron task leaves held deployments alone.

## R16. External gate (phase B)

**Decision**:
- Client: `egress.NewWebhookPolicy()` transport, as webhooks use. It checks each address when connecting, so DNS changes are covered. TLS certificates are always verified.
- Redirects are not followed. A 3xx response counts as a failed delivery.
- Signature: `X-Gitea-Signature-256`, HMAC-SHA256 with the gate's secret, over the body, which includes a timestamp and delivery ID.
- Callback credential: 32 random bytes per deployment, sent in the signed body and returned as `Authorization: Bearer`. The hash is stored for lookup, and an encrypted copy for retries.
- Retries: 5 attempts, at 0, 1, 5, 15 and 60 minutes. Then an admin can resend.
- Admins see a status code or error category, never response content.

**Rationale**: Following a redirect would send the credential to a host the admin did not configure. The callback is authenticated by the credential alone, so it carries no session and no cookies.

## R17. Break-glass and organisation environments (phase B)

**Decision**: Break-glass is web only, for `IsAdmin` users, with a reason and typed confirmation. It uses the same locked transaction as a release, and the release type is `break_glass`. It does not bypass branch policy, fork refusal or a deleted environment.

Organisation environments use the same table with `owner_id` set and `repo_id` 0, the convention `secret` uses. Lookup tries the repository first, then its organisation. The name is resolved again at release and claim. If it now resolves to a different environment, the deployment fails.

**Rationale**: The specification asks for confirmation in the web interface. Not offering an API keeps a leaked admin token from bypassing every gate.

## Specification points to confirm

These do not block the work. The plan uses the interpretation given.

1. **Release numbers**: The specification says 1.28 and 1.29. New migrations in this tree are in `modelmigration/v29`, which may mean 1.28 is already branched. The plan uses the next free migration number, and the maintainers choose the release.
2. **Existing environment jobs with a hold**: FR-016 says the job shows as `awaiting_approval`. The API's existing `status` field uses GitHub's `waiting` (R2).
3. **Expiry while the feature is off**: Held deployments stay held. The 30 days keep counting, so an old hold expires when the feature is turned on again.

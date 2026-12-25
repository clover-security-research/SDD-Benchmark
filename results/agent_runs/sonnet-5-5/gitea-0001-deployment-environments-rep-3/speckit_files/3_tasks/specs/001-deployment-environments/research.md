# Phase 0 Research: Deployment Environments & Approval Gates

## R-1 Prior art
- **Decision**: Model on GitHub "Environments" (required reviewers, wait timer, deployment branches, environment secrets/variables, deployment history) and GitLab "Protected environments" (approval rules, deployment approvals API).
- **Rationale**: Familiar vocabulary and API shapes (`/repos/{o}/{r}/environments`, `/deployments`). Deviations come from the spec: independent review, ref policy on all targeting, authenticated external gates, break-glass.
- **Alternatives**: GitLab-style per-group approval rules only (rejected: no team/user mix, no wait timer).

## R-2 Parsing `environment:`
- **Finding**: `modules/actions/jobparser/model.go` `Job` has no `Environment` field; `validate.go` already allows the key.
- **Decision**: Add `Environment yaml.Node` accepting a string or `{name, url}`; evaluate expressions (e.g. `${{ inputs.target }}`) with the existing evaluator. Resolve the name at job-emit time and store it on the run job (`EnvironmentName`) so history keeps the name at deploy time.
- **Alternatives**: Parse at task fetch (rejected: policy must be enforced before the job is ever claimable).

## R-3 Pausing a job
- **Finding**: Statuses are `waiting/blocked/pending/...` in `models/actions/status.go`; fork-run approval uses `ActionRun.NeedApproval`.
- **Decision**: Add `StatusAwaitingApproval`; jobs that target an environment with protection rules enter it from `job_emitter.go` when their needs are satisfied, and move to `waiting` through one guarded transition `UPDATE ... WHERE status = awaiting_approval` (rows-affected = 1) for FR-021. Fork approval stays separate (both required, FR-006). Refused jobs (policy failure, unknown environment) are set `failure` with an explanatory message, not held.
- **Alternatives**: Reuse `blocked` (rejected, see Complexity Tracking); a separate gating table polled by cron (rejected: races and latency).

## R-4 Secret release
- **Finding**: `models/secret.GetSecretsOfTask` merges owner then repo secrets and returns early for fork PRs.
- **Decision**: After that merge, if the job's environment is set, its gate state is `released`, and the run is not a fork PR (except per FR-006: never for forks), overlay environment secrets (environment wins, US1.4). Variables likewise in `GetVariablesOfRun`'s task-level path. Because a task only exists after the job reaches `waiting`, secrets cannot leak earlier. Secrets are masked via the existing masking of task secrets.
- **Alternatives**: Inject at emit time (rejected: would expose before gates).

## R-5 Storage and encryption
- **Decision**: New tables with `RepoID`/`OwnerID` scoping (org environments, 1.29 use `OwnerID`), secret data encrypted with `secret_module.EncryptSecret`, mirroring `models/secret`. Write-only: list/API return names and timestamps only.
- **Alternatives**: Reusing `secret` with an `EnvironmentID` column (rejected: widens a table used by org/user/repo precedence logic and risks cross-scope leakage in existing queries).

## R-6 Independent review and quorum
- **Decision**: On each decision, compute qualifying approvals from stored `DeploymentDecision` rows at evaluation time: reviewer is currently listed (user or team member), has write access to the repo now, is not the run trigger user, not the actor who re-ran, and not the pusher/author of the deployed commit (`ActionRun.TriggerUserID`, commit pusher from the push event payload, commit author email matched to a user); distinct per user. Quorum is recomputed whenever reviewers/permissions change and when the timer/gate events fire (FR-025, edge cases).
- **Rationale**: Dynamic evaluation satisfies "recomputed from currently qualifying approvals"; the stored row keeps "qualification at time of decision" for audit.

## R-7 Wait timer
- **Decision**: Store `ReadyAfterUnix` on the deployment; a cron task (existing `services/cron` pattern used by Actions cleanup) wakes eligible deployments, recorded in audit with actor "system: timer". The emitter also re-checks on any decision.
- **Alternatives**: In-memory timers (rejected: lost on restart/multi-node).

## R-8 Re-run carry-over
- **Finding**: `services/actions/rerun.go` creates a new attempt via `RerunWorkflowRunJobs`.
- **Decision**: For each rerun job with an environment, carry over only if the original deployment was approved, `CommitSHA`, workflow payload hash (SHA-256 of `WorkflowPayload`) and environment ID match, and `approved_at` is within `ApprovalValidity` (default 24h). Else create a fresh deployment in `awaiting_approval`. Carry-over is audited with references to the original approvals; the re-run actor is stored.

## R-9 External gate (1.29)
- **Decision**: Outbound POST via the webhook HTTP client and `[webhook] ALLOWED_HOST_LIST`/`SKIP_TLS_VERIFY` semantics (same host matcher; no allow-list exemption). Callback endpoint `POST /api/v1/repos/{owner}/{repo}/actions/gates/{deployment_uuid}/decision` authenticated with a per-deployment random bearer token (32 bytes, only the SHA-256 hash stored, single-use, bound to deployment+environment) sent to the gate in the request. Not accepted from session cookies (token-only auth + CSRF-exempt route that ignores sessions). Timeout default 7 days via the same cron.
- **Rationale**: Satisfies FR-015/016 and US7.7 and is replay-safe.
- **Alternatives**: Per-environment static secret (rejected: reuse across runs); HMAC-signed callback (viable, more moving parts for gate implementers).

## R-10 Break-glass (1.29)
- **Decision**: Web + API action restricted to `IsAdmin` (not repo admins), required non-empty reason, writes a `Deployment.ReleasedBy=breakglass` marker plus bypassed-gates list, never an approval row; notifies reviewers and repo admins via the existing notification/mail path. Branch/tag policy and environment-existence are checked first and not bypassable.

## R-11 Fail-closed auditing
- **Finding**: `services/audit.Record` logs insert errors and continues.
- **Decision**: Add a strict variant returning an error that is called inside the same DB transaction as the decision; on error the transaction rolls back. Ordinary config events keep using `Record`. Audit metadata uses an allow-listed key set (no values, no tokens).

## R-12 Org-shared environments (1.29)
- **Decision**: Environment rows with `OwnerID` set, `RepoID=0`. Resolution: repo env of same name only if every rule is at least as strict (reviewers superset check is not required; min approvals ≥, timer ≥, policy subset, gate present if org has one); otherwise the org definition applies and the repo attempt is rejected at save time with an error.

## R-13 Name rules
- **Decision**: Names 1–100 chars matching `^[A-Za-z0-9][A-Za-z0-9._-]*$`, unique per scope via a lower-cased `LowerName` unique index (same approach as repository `lower_name`).

## R-14 Instance flag
- **Decision**: `[actions] ENVIRONMENTS_ENABLED = false` (default). When false, the parser result is ignored (no gating or secrets), routes return 404, the API is not registered.

## R-15 Branch/tag policy matching
- **Decision**: Glob patterns via the existing `modules/glob` used by protected branches; patterns are prefixed `refs/heads/` or `refs/tags/` semantics (`branch:`/`tag:` kind column). Refs of pull requests resolve to the head ref for same-repo PRs; fork PRs are always refused secrets.

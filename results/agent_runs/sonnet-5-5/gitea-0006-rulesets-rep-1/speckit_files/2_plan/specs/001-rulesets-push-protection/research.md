# Research: Rulesets & Push Protection

All items resolved without external input; prior art noted from GitHub (rulesets, push protection, delegated bypass) and GitLab (push rules, secret push protection).

## R1 Where to evaluate
- **Decision**: One entry point `ruleset.Evaluate(ctx, EvalInput) (*Result, error)` in `services/ruleset`, called from `routers/private/hook_pre_receive.go` (branch/tag, incl. deletions and PR merges via `HookOptions.PullRequestID`), which every git push, web-editor commit, contents-API commit and merge passes through because they all use the git hook path. Called *before* the branch-protection logic returns early (current code returns for unprotected branches) so both sets must pass (FR-003).
- **Rationale**: Existing pre-receive already is the single choke point guaranteeing "rejected before the ref moves" (SC-002). Quarantine env (`ctx.env`) lets us read new objects.
- **Alternatives**: Per-feature checks in web/API code (misses pushes, duplicates logic); a git `update` hook (no existing infra).

## R2 Identifying actor kind (Actions token, deploy key)
- **Decision**: Extend `HookOptions` with actor kind (`user`/`deploy_key`/`actions`) set from the existing serv/doer data (`routers/private/serv.go`, `UserExtDoerData`); implementation task must first verify what these already carry (Actions user is the pseudo-user `ActionsUser`; deploy key is known in `serv`) and add only what is missing.
- **Rationale**: Bypass actors include deploy keys and Gitea Actions (FR-013); hook has only `UserID` today.
- **Alternatives**: Re-derive from user ID in the hook (cannot see deploy key).

## R3 Data model
- **Decision**: Normalized tables with JSON text columns only for rule parameters (see data-model.md). Targets and bypass lists stored in child tables to allow querying "rulesets for repo X" and cleanup on team/user/repo deletion.
- **Rationale**: Matches Gitea's style (`ProtectedBranch` has JSON-ish columns but per-user tables for allow lists).
- **Alternatives**: Single JSON document per ruleset (hard to query/cascade).

## R4 Targeting repositories and refs
- **Decision**: Glob matching with `gobwas/glob` as already used by protected branch rules (`modules/glob`), evaluated at push time against current repo name and ref; `~DEFAULT_BRANCH` and `~ALL` are sentinels; exclude beats include. Rulesets for a repo = repo's own + org's (owner is org) loaded in one query per owner, cached per request only.
- **Rationale**: Re-evaluating at push time handles rename/transfer (edge case) with no stored membership.

## R5 Scoping of "new commits"
- **Decision**: `git rev-list <new> --not --all` under the quarantine env for created refs, `old..new` for updates (same helper approach as `verifyCommits` in `routers/private/hook_verification.go`); shared by signature, scanner and PR checks.
- **Rationale**: Satisfies "only genuinely new commits" (US2.6) and perf goal.

## R6 Verified signatures by key not email
- **Decision**: Reuse `models/asymkey` commit verification but skip the committer-email match: accept when the signature verifies against any registered GPG/SSH key or the instance signing key; record the key owner. Implemented as a new function in `services/ruleset` using lower-level asymkey primitives; branch protection's existing `RequireSignedCommits` behavior is unchanged.
- **Alternatives**: Changing the shared verification (would alter existing behavior).

## R7 External checks and SSRF
- **Decision**: New `egress.NewRulesetCheckPolicy()` modeled on `NewWebhookPolicy()` (proxy support, `[security] EGRESS_MODE` honored) but allowing private/internal addresses by default (FR-022), with 5-redirect limit, configurable timeout (default 10 s), 3 retries with backoff, HMAC-SHA256 signature header `X-Gitea-Signature-256`. Requests run from a `queue` worker, triggered from post-receive/PR-head-update, never inside pre-receive; result stored as commit status `ruleset/<name>` (pending on dispatch). Response bodies capped (4 KB test, 1 KB failure). Admin-only management and "operator-set restrictions honored" are the mitigations for the spec's flagged risk. Implementation task must confirm the policy API supports "allow local by default" before use.
- **Rationale**: Reuses the vetted outbound-HTTP machinery rather than a bare `http.Client`.
- **Alternatives**: Reuse webhook policy (blocks local by default, contradicts FR-022).

## R8 Secret storage
- **Decision**: External check secrets encrypted with `modules/secret` (AES with `SECRET_KEY`), as Actions secrets do; never returned by API/UI.

## R9 Push protection scanner
- **Decision**: New pure package `modules/secretscan`: ordered regex set (~40 patterns, each with type id, compiled once), applied only to added lines of `git diff`/`git log -p`-style output limited to text files ≤1 MB; custom patterns validated at ruleset save (RE2, length/count caps, compile-time). Findings hold type/file/line/commit and masked text; the raw value is kept only in a short-lived record readable by the pusher (blocked-push page) with a TTL (24 h) and purged at expiry.
- **Rationale**: Go RE2 guarantees linear time (no ReDoS). Unmasked value is needed only for FR-025 pusher view.
- **Alternatives**: Re-scanning on page view (quarantine objects are gone after rejection); storing raw values in Insights (violates FR-025).

## R10 Bypass requests
- **Decision**: Table with status; decision via conditional `UPDATE ... WHERE status='pending'` (affected-rows = 1 wins), per backend guidelines. Approval grants window `approved_at + 24h` keyed by (ruleset, repo, branch, requester). Expiry evaluated lazily on read/push plus cron sweep. Notifications via `services/notify` (UI notification) and `services/mailer`. `ruleset.bypass-reason` read from `HookOptions.GitPushOptions`; link printed via existing hook message output.

## R11 Fail closed and Insights storage
- **Decision**: Evaluation errors return HTTP 500 equivalent (`PrivateInternalErrorf`) for Active rulesets; for Evaluate-only rulesets errors are logged and ignored. Evaluations written in the same call, after the decision, best-effort for Evaluate/Disabled, mandatory for Active (failure to record = reject).

## R12 Settings, metrics, audit, retention
- **Decision**: `[ruleset]` section in `modules/setting/ruleset.go` + `custom/conf/app.example.ini` and docs; Prometheus counters in `modules/metrics/collector.go` style; audit actions added in `models/audit/action.go` and recorded via `audit.Record`; retention via existing `services/cron` task.

## R13 UI and API
- **Decision**: Server-rendered templates with small TS modules (no new frontend framework); API under `/orgs/{org}/rulesets`, `/repos/{owner}/{repo}/rulesets`, `/insights`, `/bypass-requests`, `/external-checks` following GitHub's `rulesets` naming where applicable (see contracts/rest-api.md).

## R14 Out-of-scope confirmations
- CSV export, branch-protection conversion, Evaluate results on PRs are deferred per spec assumptions.

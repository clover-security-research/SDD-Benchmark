# Research: Rulesets & Push Protection

Prior art: GitHub repository/organization rulesets (target patterns, bypass actors, Evaluate mode, Insights) and GitHub/GitLab push protection / secret push rules. Gitea differs: bypass requests with reviewers, key-based signature matching, masking of secrets.

## Enforcement point
- **Decision**: Evaluate inside `HookPreReceive` (`routers/private/hook_pre_receive.go`) via `services/ruleset.EvaluatePush`, for both `preReceiveBranch` and `preReceiveTag`, after existing branch-protection checks. Web editor, contents API and PR merges go through the same hook (they push via git), so they are covered; the PR-merge case uses `opts.PullRequestID` to satisfy *Require a pull request*.
- **Rationale**: The hook runs before refs move with the quarantine object directory, giving atomic rejection (FR-013, SC-003). One code path.
- **Alternatives**: Pre-checks in each UI/API route only (misses git pushes, duplicates logic); update hook script (loses Go context).

## Evaluator shape
- **Decision**: Load applicable rulesets = repo rulesets + org rulesets whose repo include/exclude patterns match, filtered by ref patterns. Each ruleset evaluated independently; result per ruleset: pass/fail/bypassed/evaluate-fail. Only Active failures reject. Disabled rulesets are skipped without recording. Any internal error returns a "could not evaluate" rejection when an Active ruleset covers the ref (fail closed).
- **Rationale**: Matches FR-003, edge cases. Exclude beats include.
- **Alternatives**: Cache materialised ruleset→repo mapping; rejected, pattern matching at push time is cheap and avoids staleness (SC-001 trivially met).

## Pattern matching
- **Decision**: Reuse Gitea's glob helper used for protected branch names (`modules/glob`) for repo and ref patterns; special tokens `~DEFAULT_BRANCH` and `~ALL`.
- **Alternatives**: Regex (error-prone for admins).

## Signatures by key
- **Decision**: Verify with existing `asymkey` commit verification but a key-based path that ignores committer-email matching: accept when the signature validates against any non-revoked, non-expired registered GPG/SSH key or the instance signing key; record key owner, author, committer, flag mismatch. Implemented as a new function in `services/ruleset` using `models/asymkey` key lookups rather than altering the existing `RequireSignedCommits` behavior.
- **Rationale**: Existing branch protection stays unchanged (FR-003); FR-011/FR-012.

## Secret scanning
- **Decision**: For each new commit (`rev-list newrev --not --all` using the quarantine env; for new refs the same), diff added lines (`git diff-tree -p` / `git show`), skip files >1 MB and binary, run precompiled built-in regex set (40 patterns in `services/ruleset/patterns.go`) plus custom patterns (validated with RE2 at save time, bounded length/count). Findings store masked value only; the full value is derived on demand from git for authorized viewers on the blocked-push page.
- **Rationale**: Never persisting plaintext secrets satisfies FR-021/SC-010; RE2 avoids ReDoS.
- **Alternatives**: Store encrypted full value; rejected, retention and breach risk. If the object is no longer in the repo, the page shows masked only.

## Blocked-push page and message
- **Decision**: Rejection text from the hook includes a URL `/{owner}/{repo}/rulesets/blocked/{token}`; token is a random value tied to evaluation record + pusher, stored hashed. The page requires login as the pusher (or repo admin / bypass reviewer).
- **Alternatives**: Sign link with the record id only; rejected, guessable.

## Bypass requests and grants
- **Decision**: `BypassRequest` row with scope (ruleset, branch, rule keys, finding fingerprints). Approval sets `GrantExpiresAt = decided+24h`. Evaluator consults active grants for (user, ruleset, branch) and exempts only listed rules/fingerprints (fingerprint = HMAC of secret value with instance secret, so rebase/amend still matches). Expiry of pending (7 d) and grants handled by a cron task. Grant invalidated on write-access loss (checked at evaluation) or ruleset deletion/disable. First decision wins via conditional update (`WHERE status='pending'`). Self-approval refused.
- **Push option**: `ruleset.bypass-reason` read from `GitPushOptions` in pre-receive; the request is created after rejection and its URL appended to the message.

## Gitea Actions and deploy key bypass
- **Decision**: Actions actor identified by `user_model.ActionsUserID` with task id from `ExtDoerData` (`GetActionsUserTaskID`); look up the task/run to reject fork-PR-triggered runs and to record run and triggering user. Deploy key bypass via the deploy key id passed to hooks.
- Verify at implementation: `HookOptions` currently carries `UserID/UserName/UserExtDoerData`; deploy key id is added if not already derivable.

## External checks
- **Decision**: Outbound via `modules/egress` using the webhook policy (`egress.NewWebhookPolicy().NewHTTPTransport()`) so the operator allow-list and proxy apply; custom `CheckRedirect` limits to 5 hops (policy re-validates per dial). HMAC-SHA256 signature header over body. Retries 3× with backoff in a queue worker. Result stored as commit status `ruleset/<name>` via existing commit status service. Secret stored encrypted with `modules/secret`.
- **Rationale**: FR-027 requires the same mechanism as webhooks.

## Storage and migration
- **Decision**: One migration `v370` in `modelmigration/v29` creating tables; targets, rules and bypass lists stored as JSON columns on `ruleset` (validated structs) to keep schema small; evaluations in a separate table with indexes on (repo_id, created_unix), (org_id, created_unix), ruleset_id, outcome. Evaluation details JSON.
- **Alternatives**: Normalized rule tables; rejected as heavy for no query need.

## Retention
- **Decision**: Cron task deletes evaluations older than `RETENTION_DAYS` (default 180, 0 = forever) except bypassed ones and bypass requests, which use `BYPASS_RETENTION_DAYS` (default 0 = forever).

## Operator settings (`[ruleset]`)
`ENABLED` (default true), `BUILTIN_SECRET_PATTERNS` (true), `EXTERNAL_CHECK_TIMEOUT` (10s), `RETENTION_DAYS` (180), `BYPASS_RETENTION_DAYS` (0), `MAX_PER_OWNER` (75). When disabled nothing is evaluated or editable, data preserved. Feature on by default but inert until rulesets exist (FR-035).

## Permissions and visibility
- Org rulesets: org owners. Repo rulesets and external checks: repo admins. Inherited rulesets readable by anyone with repo read, in read-only view. Org Insights filtered by repo read access via `repo_model.AccessibleRepoIDsQuery`-style helper. Emails hidden using existing email visibility rules.

## Observability and audit
- Prometheus counters/histograms registered in `modules/metrics` (or service-level collectors); audit actions defined with `define(...)` in `models/audit/action.go` and recorded with `audit.Record`.

## Addendum (implementation): finding values

Git discards the objects of a rejected push, so the blocked-push page cannot read the secret from the repository afterwards. Failed evaluations therefore store the full finding value sealed with the instance secret key (`secret.EncryptSecret`), shown only on the blocked-push page to the pusher, repository admins and bypass reviewers. Everywhere else, including the API, Insights, logs, audit records and mail, only the masked value and the fingerprint are used. Retention purges the sealed values with the evaluation.

# Research: Rulesets & Push Protection

Phase 0 output for [plan.md](plan.md). Each entry records the decision, the reason, and the alternatives considered. Code references were checked against the working tree on 2026-12-24.

## R1: Where rulesets are evaluated on push

- **Decision**: Evaluate rulesets per updated ref inside `routers/private/hook_pre_receive.go` (`HookPreReceive`), via a new `services/ruleset` package, before the branch and tag handlers run. Each ref gets its own verdict, so a rejection rejects only that ref.
- **Rationale**: The pre-receive hook already rejects refs individually, has the pusher (`opts.UserID`), the repository and the old and new commit IDs, and is the only place where a push can be stopped before the ref moves. Rulesets must apply in addition to branch protection (FR-004), so they run as a separate layer, not inside `GetFirstMatchProtectedBranchRule`.
- **Alternatives considered**:
  - Extend `ProtectedBranch`. Rejected: rulesets are org-scoped, multi-rule, and must stack with protection, not replace it.
  - Run checks in the post-receive hook. Rejected: the ref has already moved.

## R2: Rule Insights writes inside a rejected push

- **Decision**: Write `ruleset_evaluation` rows in their own short transaction before the hook returns, including for rejected pushes. Keep the write outside any transaction that the rejection path rolls back.
- **Rationale**: Blocked and evaluate-fail results must be visible in Insights (US2, US7, SC-008).
- **Alternatives considered**: Writing in post-receive. Rejected: blocked pushes never reach post-receive, so their records would be lost.

## R3: Signature verification by key, not by commit email

- **Decision**: Add a verification path for rulesets that matches a signature to a key registered on the instance, or to the instance signing key, and ignores whether the commit's email is an activated address on that key. The existing `ParseCommitWithSignature` path stays unchanged for the commit-view UI and the existing protected-branch rule.
- **Rationale**: Today `ParseCommitWithSignature` calls `user_model.GetUserByEmail(c.Committer.Email)`, and `checkKeyEmails` (services/asymkey/commit.go) only accepts a key when `email` matches one of its activated addresses or the user's placeholder address. That is the false-positive source in the Brightwater pilot (41%). FR-011 requires matching by key.
- **Implementation note**: Thread a "match by key only" flag through `HashAndVerifyForKeyID` and `checkKeyEmails`, or add a sibling function that reuses `HashAndVerifyWithSubKeysCommitVerification`. Confirm how the instance-key branch matches the commit email, since it also depends on the email today.
- **Alternatives considered**:
  - Make the existing check looser for everyone. Rejected: changes commit-view trust results for every repository.
  - Require commit email to match the signer's account. Rejected: this is the behaviour the spec removes.

## R4: Secret detection engine

- **Decision**: Add a pure package `modules/secretscan` with compiled built-in patterns (the 40 patterns from spec Assumption 3) and custom patterns. Input is the added lines of each new commit. Obtain them with `git diff-tree --root -p --no-renames --no-ext-diff -U0` against the first parent (or the empty tree for a root commit), via `gitcmd` with `RunWithStderr`. Skip binary diffs. For text files, check size with `git cat-file -s` on the new blob and skip files above 1 MB.
- **Custom patterns**: Compile with `modules/regexplru` (already used by the code base for user regexes) so that a hostile pattern cannot stall a push. Reject invalid patterns at save time.
- **Rationale**: Keeps detection testable in isolation (AGENTS.md: prefer unit tests), and lets the hook scan per commit so a secret added and removed in the same push is still found (spec edge case).
- **Alternatives considered**: Vendoring a third-party scanner such as gitleaks. Not chosen: it adds a dependency that needs go.mod justification and a rule-set update process, and the 40-pattern list is small enough to own.

## R5: Storing and displaying matched secrets

- **Decision**: Store the matched text encrypted with `modules/secret` (`EncryptSecret`, keyed by the instance secret key). Show a masked value everywhere. Decrypt only when rendering the blocked push page or the bypass request view, and only for users with read access to the repository (FR-033).
- **Rationale**: The blocked page must show the value masked, and the value must stay available for a contributor to identify the credential, so it cannot be discarded. Encryption at rest limits exposure from database dumps.
- **Alternatives considered**: Storing only a hash and a masked prefix. Rejected: the blocked page then cannot show the detected value even masked, and the masking rule in FR-035 becomes unworkable.

## R6: External check egress (FR-027 conflicts with the standard lax policy)

- **Finding**: In `modules/egress/policy/policy.go`, Lax mode allows public and unresolved targets. Restricted targets (private, loopback, link-local, CGNAT, special-use) need an IP allow entry, because `WithLocalNeedsIPAllow` is set in `NewWebhookPolicy` and `NewSecurityPolicy`. So under the default lax setting, the standard policy rejects private-address check URLs.
- **Decision**: Add `egress.NewRulesetCheckPolicy()`. It keeps the same proxy selection as the other policies and the instance's blocked-host list, and it allows restricted targets without any instance configuration, as FR-027 requires. Use it for external checks and for Test connection.
- **Open point (for a human)**: This relaxes the lax-mode protection against private targets for this feature only. The spec says operators who need restriction can use the network layer. Confirm this with the product owner before merge. The plan does not add a new setting for it.
- **Alternatives considered**: Reusing `NewWebhookPolicy` with an allow list set to all private ranges. Rejected: it needs instance configuration, which FR-027 forbids.

## R7: Shared secret storage and request signature

- **Decision**: Store the shared secret encrypted with `modules/secret` and never return it from the API or UI after save (FR-023). Sign the request body with HMAC-SHA256 using the shared secret and send it in `X-Gitea-Ruleset-Signature: sha256=<hex>`.
- **Rationale**: Matches the existing secret handling in the code base and gives receivers a standard, verifiable signature (FR-025). The exact header name and body format are in `contracts/external-check.md`.
- **Alternatives considered**: Sending the secret as a bearer token. Rejected: a body signature protects the payload and avoids replay of the secret itself.

## R8: Required status checks and external check results

- **Decision**: Record external check results with `git_model.NewCommitStatus` under context `ruleset/<check name>`. The merge gate for "required status checks" reads the same commit-status table that existing protected branches use for `required_status_check_contexts`.
- **Verification pending**: Confirm in `services/pull` where the required-check gate is evaluated, so that ruleset-required contexts are included in it. This is an implementation task, not a design blocker.
- **Alternatives considered**: A separate check table. Rejected: the spec requires the results to appear as commit statuses (FR-024).

## R9: Bypass actors and identities

- **Decision**: Model bypass entries as JSON with a kind and an ID: `user`, `team` (org rulesets only), `admin` (repository role), `deploy_key`, `deploy_token`, `actions`. Map the pusher in the hook to one of these kinds with the existing identities: `user_model.ActionsUserID` (-2) for Gitea Actions, `user_model.DeployKeyUserID` (-3) for deploy keys, and the deploy token for `deploy_token`. Use the repository permission already on `ctx.Repo.Permission` for `admin`.
- **Rationale**: Deploy keys and tokens are already modelled as principals of the repository (spec Assumption), and the hook already loads the doer.
- **Alternatives considered**: Creating a new principal type. Rejected: the existing identities already cover it.

## R10: Bypass requests and approvals

- **Decision**: A `ruleset_bypass_request` row per request. A request expires 7 days after creation if still pending (FR-020). An approved request grants 24 hours for that requester and branch, not tied to commit hashes (FR-019), checked in the hook. The first decision wins through a conditional `UPDATE ... WHERE status = 'pending'` (AGENTS.md and backend guidelines on read-then-write).
- **Notifications**: Use `services/notify` and `services/mailer` with a new `mail_ruleset.go` and templates under `templates/mail/ruleset/` (FR-018).
- **Alternatives considered**: Storing approvals as bypass-list edits. Rejected: approvals are time-boxed and per branch.

## R11: Retention, limits, operator switch

- **Retention**: A cron task in `services/cron` deletes `ruleset_evaluation` and `ruleset_bypass_request` rows older than `[ruleset] INSIGHTS_RETENTION_DAYS` (default 180). Pattern: existing tasks in `services/cron/tasks.go`.
- **Limit**: Count rulesets per owner at create time and refuse above `[ruleset] MAX_PER_OWNER` (default 75) with a message that names the limit (FR-043).
- **Switch**: `[ruleset] ENABLED` (default true). When false, the hook skips evaluation and the API and UI return 404 for ruleset endpoints (FR-044).
- **Built-in patterns switch**: `[ruleset] BUILTIN_SECRET_PATTERNS` (default true) (FR-013).
- **Alternatives considered**: Per-owner settings in the database. Rejected for 1.27: the spec asks for instance-wide operator control.

## R12: Audit, metrics, and insights UI

- **Audit**: Add new `audit_model.Action` values for ruleset create, edit and delete, bypass decisions, and external check changes, recorded through `services/audit.Record` (FR-045).
- **Metrics**: Add counters in `modules/metrics` for evaluations by outcome, blocks by secret type, requests by status, time to decision, and check latency and failures (FR-046).
- **Insights UI**: Repository view under the repository's `rulesets/insights` route and organization view under the organization's `rulesets/insights` route. Filters: ruleset, actor, outcome, branch. Follow `docs/guidelines-frontend.md` for templates and any Vue or TS. Read that guide before any UI task.

## R13: Prior art

- **GitHub repository rulesets**: Evaluate mode, a bypass list (roles, teams, apps), and bypass requests that reviewers approve or deny within 7 days. The stricter layered rule wins when several rulesets apply. This matches FR-001 to FR-007, FR-015 to FR-020, and the 7-day expiry. The 24-hour push window after approval is a Gitea-specific choice in the spec.
- **GitLab secret push protection**: Runs as a pre-receive check and blocks the push by default. This matches FR-012 and the decision to scan each new commit.
- **Upstream Gitea**: Not searched. `gh` is not installed in the implementation environment (T080 remains open). The search must be run and its result recorded here before merge. Before merge, search for existing Gitea issues and pull requests on rulesets and push protection (AGENTS.md prior-art rule). This does not block the plan.
- Sources: [GitHub docs, about rulesets](https://docs.github.com/en/enterprise-cloud@latest/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets); [GitLab docs, secret push protection](https://docs.gitlab.com/user/application_security/secret_detection/secret_push_protection/).

## R14: Migrations and tests

- **Migration**: The latest registered migration is `369` (`modelmigration/v29/v369.go`). New tables and columns use `370` in `modelmigration/v29/` or the next version directory, following `docs/development.md`. Use `SyncWithOptions(IgnoreDrop...)` for partial tables (backend guidelines).
- **Tests**: Unit tests for `modules/secretscan`, target matching, and rule evaluation. Integration tests for the pre-receive path and external check retry using a local test server, kept under 2 seconds. One e2e test for creating a ruleset from the settings page. Migration test per `docs/testing.md`.

## Resolved clarifications

| Item | Resolution |
|---|---|
| Language and version | Go 1.27 (`go.mod`); TypeScript 6 and Vue 3.5 for the frontend |
| Storage | Existing database (XORM), via a v369+ migration |
| Test runner | `go test` for backend, Vitest for frontend, Playwright for e2e |
| Matching by key versus email | R3 |
| Egress for checks | R6, with one open point for the product owner |

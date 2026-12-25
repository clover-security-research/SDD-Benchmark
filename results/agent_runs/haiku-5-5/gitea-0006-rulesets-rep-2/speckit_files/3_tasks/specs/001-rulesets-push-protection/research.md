# Research: Rulesets & Push Protection

**Feature**: `001-rulesets-push-protection` | **Date**: 2026-12-24 | **Plan**: [plan.md](plan.md)

No `NEEDS CLARIFICATION` markers were left in the Technical Context. The spec's Assumptions section already settles the product questions. The items below cover the technical choices and the code facts they depend on.

## Prior art

**GitHub repository rulesets** ([about rulesets](https://docs.github.com/en/enterprise-cloud@latest/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets)) use the same model the spec adopts:

- Active and Evaluate enforcement modes, with Evaluate results shown in an insights view.
- Bypass lists of roles, teams and apps.
- Push-protection bypass requests that reviewers on the bypass list approve or deny, with a 7-day window before expiry.
- Push rules that apply to every push regardless of branch targeting.

Gitea's version differs in the points the spec already lists: Gitea Actions as a bypass entry, a 24-hour approval window that survives rebases, a per-repository Evaluate override set by an organization owner, and external checks. GitLab has no direct equivalent to rulesets with these bypass semantics, so it was not used as a model.

## Code facts the design depends on

| Fact | Where | Consequence |
|---|---|---|
| Pre-receive checks branch protection with `GetFirstMatchProtectedBranchRule`, then returns early for unprotected branches | `routers/private/hook_pre_receive.go` (`preReceiveBranch`) | Ruleset evaluation runs after the existing checks and for any ref that has a ruleset match, not only protected branches |
| Commit verification for signed-commit branch protection runs `git rev-list` over `old...new` (or `new --not --all` for new refs) and verifies each commit | `routers/private/hook_verification.go` (`verifyCommits`, `readAndVerifyCommit`) | The same range rule is reused for push protection; only new commits are scanned (spec edge cases) |
| `ParseCommitWithSignature` matches SSH signatures against the committer email; GPG matching also checks email | `services/asymkey/commit.go` | The ruleset signature rule needs a key-based entry point (FR-013) |
| The merge gate is `CheckPullMergeable` with `checkSigningRequirements` | `services/pull/check.go` | Merge-time ruleset rules (pull request, status checks) hook in here |
| Push options arrive as `GitPushOptions map[string]string` in `HookOptions` | `modules/private/pushoptions.go`, `modules/private/hook.go` | Bypass request via push option needs no new transport |
| The pusher identity is `ctx.Doer`, loaded from `OldCommitIDs/NewCommitIDs` options; deploy keys and tokens resolve through `user.GetDoerPermissionUser` and `ExtDoerData` | `routers/private/internal_repo.go`, `models/user/user_extdata.go` | Bypass matching for users, deploy keys and deploy tokens uses the existing identity resolution |
| The Gitea Actions identity is `user_model.ActionsUserID`; `GetActionsUserTaskID` returns the task ID from the doer's `ExtDoerData` | `models/user/user_system.go` | Same-repository check for the Actions bypass: the task's repository must equal the target repository |
| Commit statuses are stored per repo and SHA with `NewCommitStatus` and a context string | `models/git/commit_status.go` | External check results are commit statuses named `ruleset/<name>`; required-status logic already reads them |
| Audit events are recorded through `services/audit` with `RecordParams` and `audit_model.Action` | `services/audit/event.go`, `models/audit/action.go` | Ruleset and bypass events follow the existing audit calls |
| Mail templates live under `templates/mail/{base,org,repo,user}` and are sent through `services/mailer` | `templates/mail/`, `services/mailer/mailer.go` | One new reviewer template under `templates/mail/repo/` |
| Queues are created with `queue.CreateSimpleQueue` or `queue.CreateUniqueQueue`; cron tasks register in `services/cron` | `services/actions/init.go`, `services/cron/tasks.go` | External check dispatch uses a queue with retries; expiry and purge run as cron tasks |
| Webhooks restrict destinations with `Webhook.AllowedHostList` | `modules/setting/webhook.go` | External checks must not reuse this allowlist, because FR-028 requires internal reach (see Decision 4) |
| The latest migration is 369, in `modelmigration/v29` | `modelmigration/migrations.go` | New migration is 370, in `modelmigration/v29/v370.go` |
| Go is 1.27 | `go.mod` | Use modern language features (range over int, `min`/`max`, `slices`, `maps`, iterators where they fit) |

## Decisions

### 1. Rules, targets and bypass entries are JSON on the ruleset row

- **Decision**: store them as JSON columns and validate them in Go on save.
- **Rationale**: they are read and written together with their ruleset and never filtered in SQL. Normalizing them adds joins and migrations without query benefit. Rule parameters (approval count, custom patterns) are typed Go structs, so the validation sits in one place.
- **Alternatives considered**: one table per rule type (more migrations, same data); one row per rule (requires joins on every push).

### 2. Evaluation runs in the existing hooks, after existing branch protection

- **Decision**: `services/ruleset.Evaluate` runs from `preReceiveBranch`, `preReceiveTag` and `preReceiveFor` (proc-receive) after the existing checks pass, and from `CheckPullMergeable` for merge-time rules.
- **Rationale**: FR-006 requires that a push satisfy both existing branch protection and every active ruleset. Running after keeps the existing behavior and error messages intact. The hook is the only place where the push can still be rejected before the ref moves (FR-014).
- **Alternatives considered**: a new hook phase (larger change to the hook contract); a post-receive check (cannot reject the push).

### 3. Push protection scans added lines of new commits

- **Decision**: for each new commit in the push range, list added lines with `git diff-tree` against the first parent (or the empty tree for a root commit), skip binary files and files over 1 MB, and pass the added lines to `modules/secretscan`.
- **Rationale**: matches the spec scope (new commits only, added lines, 1 MB and binary limits) and reuses the rev-list range logic from `verifyCommits`.
- **Alternatives considered**: scanning full trees (slower, scans history the spec excludes); scanning only the final tree (misses removed-and-re-added secrets in the same push).

### 4. External checks use a dedicated HTTP client

- **Decision**: a separate client for external checks, not the webhook client, with 10-second timeout, up to 5 redirects, and up to 3 retries with exponential backoff on timeout. Requests are signed with HMAC-SHA256 over the body and a timestamp (see `contracts/external-check.md`). The `[ruleset]` section can disable external checks entirely.
- **Rationale**: FR-028 requires reaching internal hosts, which the webhook allowlist blocks by design. Keeping the client separate avoids changing webhook behavior.
- **Trade-off**: repository admins can cause requests to internal addresses. This is the requirement as written. It is listed under Risks in `plan.md` for security review.

### 5. Signature rule uses key-based verification

- **Decision**: add `services/asymkey` entry point that verifies a commit signature against the signing key set (user keys registered on the instance and the instance signing key) without comparing the commit email. The existing `ParseCommitWithSignature` stays unchanged for the current branch-protection path.
- **Rationale**: FR-013 and SC-003. The spec's motivating case (41% false positives) comes from email matching. Changing the shared function would change existing signed-commit branch protection, which the spec does not ask for.
- **Alternatives considered**: fix `ParseCommitWithSignature` for all callers (wider behavior change, not requested); skip verification when emails differ (weakens the check).

### 6. Bypass approval is per ruleset and branch, valid for 24 hours

- **Decision**: a `ruleset_bypass_request` row holds the ruleset ID, repository ID, branch name, requester, reason, status, decider and `expires_unix` set at approval (approval time + 24 h). Matching uses requester, ruleset, repository and branch. Pending requests expire 7 days after creation.
- **Rationale**: FR-022 says approvals are not tied to commits, and the edge case says the approval records the branch, not the rule text.
- **Alternatives considered**: tie to commit IDs (breaks on rebase, which the spec excludes).

### 7. Gitea Actions bypass is limited to the same repository

- **Decision**: the bypass entry matches when the doer is `ActionsUserID` and the task's repository ID (from `GetActionsUserTaskID` and the task record) equals the target repository.
- **Rationale**: the spec's assumption that fork pull request workflows do not get the bypass. Fork workflows run in the fork's context, so their task repository differs.
- **Verification**: the exact way the task's repository is reached from the doer must be confirmed in code during implementation (tracked as an implementation task, not a planning gap).

### 8. Secret masking is fixed at scan time

- **Decision**: a match is rendered as its first 4 characters followed by `*` for the rest, capped at a fixed length. Only the masked form is stored in evaluation details, and the full match is discarded after the scan.
- **Rationale**: FR-035 forbids showing the full value to any user, and public Rule Insights are readable anonymously. Masking at scan time means no surface can leak the value by mistake.
- **Alternatives considered**: mask at render time (the full value sits in the database and in logs).

### 9. Regex engine is RE2

- **Decision**: standard library `regexp` for built-in and custom patterns.
- **Rationale**: linear time, so custom patterns cannot cause catastrophic backtracking during a push. The repository already has `regexp2` but it is for markup, and its backtracking engine is unsuitable for user input.
- **Alternatives considered**: `regexp2` (backtracking, risk on user input).

### 10. Built-in pattern catalog covers the FR-014 categories

- **Decision**: ship a small set of high-precision patterns for cloud provider keys (AWS access key ID and secret access key), Gitea, GitHub and GitLab tokens, npm and PyPI tokens, private key blocks, and Slack and Stripe keys. Each pattern has a credential type name shown to users (for example `AWS secret access key`).
- **Rationale**: the spec states the full beta catalog is not required for 1.27. Precision matters more than breadth because a false positive blocks a push (SC-002 requires zero false rejections for non-secret pushes).
- **Alternatives considered**: import an external ruleset (new dependency, licensing review).

## Open items carried into implementation

- Confirm the push-option parsing path in `routers/private/hook_proc_receive.go` before adding the bypass-request option.
- Confirm how a doer's Actions task record yields the task's repository ID (decision 7).
- Decide the exact external check queue type (simple or unique) when writing the queue; the choice does not change the contract.

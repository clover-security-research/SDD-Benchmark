# Phase 0 Research: Rulesets & Push Protection

All decisions below were made without stakeholder input (nobody was available); each records the rationale so it can be revisited during review. File references are to the current tree of this repository.

## R1. Single enforcement point for every ref change (FR-006)

- **Decision**: Evaluate rulesets in the pre-receive hook handler `routers/private/hook_pre_receive.go` (`HookPreReceive` → `preReceiveBranch` / `preReceiveTag`), after the existing permission and branch protection checks and only when those pass. Additionally run the same evaluator *before* attempting a write in the web editor / contents API (`services/repository/files/update.go` `VerifyBranchProtection`, `files/patch.go` `Validate`) and in `services/pull/check.go` `CheckPullMergeable`, purely to give early, friendly errors and to set `CanCommitToBranch` (`services/context/repo.go`).
- **Rationale**: Git over HTTP/SSH, web editor and contents API commits (`TemporaryUploadRepository.Push` with `repo_module.PushingEnvironment`) and pull request merges (`doMergeAndPush` with `FullPushingEnvironment`, `GITEA_PR_ID` set) all reach `HookPreReceive`. Enforcing there guarantees SC-003 even if a pre-check is missed. Running after branch protection keeps the existing messages unchanged and satisfies FR-003 (both must pass).
- **Alternatives considered**: Checking only in each service (misses paths, duplicates logic); a separate `update` hook (Gitea only installs pre-/post-receive and proc-receive).
- **Notes**: Wiki pushes are skipped by `cmd/hook.go` and stay out of scope. Pull mirrors do not run hooks (spec edge case). AGit `refs/for/*` does not move branches; the resulting merge goes through the merge path.

## R2. Reading new commits during pre-receive

- **Decision**: Reuse the quarantine-aware pattern of `routers/private/hook_verification.go`: all git commands run with `ctx.env` (`GIT_QUARANTINE_PATH`, `GIT_ALTERNATE_OBJECT_DIRECTORIES`, `GIT_OBJECT_DIRECTORY`). New commits are `rev-list <new> --not --all` for ref creation and `rev-list <old>..<new>` for updates. `CommitsBetween`/`IsCommitInBranch` are not used during pre-receive because they ignore the quarantine environment.
- **Rationale**: Matches the spec edge case ("a new ref's commits are those not reachable from any existing ref") and existing signed-commit verification. For updates, `old..new` covers everything new *to the protected ref* (including commits merged in from unprotected branches), so a secret cannot reach `main` by landing on a feature branch first.

## R3. Pattern matching for refs and repositories

- **Decision**: Use the in-tree `gitea.dev/modules/glob` (`glob.Compile(pattern, '/')`), as branch protection does. Ref conditions are stored as full ref patterns like GitHub (`refs/heads/release/*`, `refs/tags/v*`) plus the specials `~DEFAULT_BRANCH` and `~ALL`. A ruleset has a `target` of `branch` or `tag`, and its patterns are validated to start with the matching prefix, so a branch pattern never matches a tag (spec edge case). The UI accepts short names and adds the prefix. Repository name conditions are compiled with no separator and matched case-insensitively against the current repository name at evaluation time (handles renames and transfers). Exclude wins over include. An empty include list matches nothing.
- **Rationale**: Same glob dialect users know from branch protection; GitHub-compatible condition shape for the API (backend guideline: follow GitHub's API). Evaluation is done at push time against the current name, so no re-indexing on rename.
- **Alternatives considered**: Regex patterns like protected tags' `/.../` syntax (rejected: one dialect is easier to reason about for an org-wide policy).

## R4. Storage layout

- **Decision**: New package `models/ruleset` with tables `ruleset`, `ruleset_bypass_actor`, `ruleset_bypass_reviewer`, `ruleset_bypass_request`, `ruleset_rule_suite`, `ruleset_evaluation`, `ruleset_external_check`, `ruleset_check_result`. Conditions and rules are stored as JSON columns on `ruleset` (polymorphic parameters, like branch protection's `config` JSON since migration 360). Bypass actors and reviewer teams are separate rows. One migration `modelmigration/v29/v370.go` creates all tables.
- **Rationale**: JSON keeps rule parameters extensible without schema changes. Actors and reviewers need cleanup when a user, team or deploy key is deleted (spec edge case); rows make that a single `DELETE ... WHERE actor_type=? AND actor_id=?` from `services/user/delete.go`, `services/org/team.go` `DeleteTeam` and deploy-key deletion, and allow reverse lookups.
- **Alternatives considered**: Extending `ProtectedBranch` (rejected: different ownership model — org-wide, multi-match, evaluate mode); one table per rule type (rejected: many migrations for little gain).

## R5. Combining multiple rulesets and branch protection (FR-003, edge cases)

- **Decision**: Load all non-disabled rulesets that apply: those of the repository plus those of its owner organization whose repository conditions match. Evaluate each independently. Outcome per ruleset: `pass`, `fail`, `bypassed`, `evaluate_fail` (and `evaluate_pass` is stored as `pass` with enforcement `evaluate`). The ref update is rejected if any Active ruleset is `fail`. Branch protection is evaluated first, unchanged. No ordering or priority among rulesets.
- **Rationale**: Mirrors GitHub's layering: rules aggregate, the most restrictive wins, and bypass of one ruleset never skips another.

## R6. Bypass actors (FR-016/017/018/024)

- **Decision**: `actor_type` ∈ `user`, `team`, `repo_admin`, `deploy_key`, `actions`. Matching in the hook uses `ctx.Doer`:
  - `user`: `ctx.Doer.ID == actor_id`.
  - `team` (org rulesets only): `organization.IsUserInTeams`.
  - `repo_admin`: `ctx.Repo.Permission.IsAdmin()` (includes org owners and site admins, which already have admin permission).
  - `deploy_key` (repository rulesets only): `user_model.GetDeployKeyUserDeployKeyID(ctx.Doer) == actor_id`. Deploy tokens are rows of the same `DeployKey` table (`models/deploykey/deploykey_token.go`), so one actor type covers both.
  - `actions`: `user_model.GetActionsUserTaskID(ctx.Doer)` → `actions_model.GetTaskByID` → `task.CommitSHA`; the bypass applies only if that commit is an ancestor of the current head of at least one existing branch matched by the same ruleset's ref (and repository) conditions (`git merge-base --is-ancestor`, checking `~DEFAULT_BRANCH` first). Branch heads come from the `branch` table.
- Bypass never adds permissions: it runs only after the existing write-permission check in the hook already passed (FR-024).
- **Rationale**: FR-018 is about provenance: the workflow file that ran must already have been accepted on a protected branch. A tag-triggered run on a `main` commit (Flow D) passes; a run from a commit only on a feature branch does not.
- **Alternatives considered**: Trusting the triggering ref name (rejected: a tag or branch name can point at any commit).

## R7. Require a pull request (FR-009) and status checks (FR-010)

- **Decision**: In the hook, a branch update with `PullRequestID == 0` violates *Require a pull request*. With `PullRequestID != 0` (merge path), count distinct approvers with a non-dismissed `Approve` review whose `CommitID` equals the PR's current head commit and who have code write access (`access_model.HasAccessUnit(..., unit.TypeCode, perm.AccessModeWrite)`). Ref creation and deletion are not governed by this rule (they are governed by *Restrict creations/deletions*). *Require status checks* is only evaluated on the merge path. Named contexts are compared by exact name (GitHub semantics) against `git_model.GetLatestCommitStatus` for the head commit. External checks are satisfied only by a `success` row in `ruleset_check_result` for that check and head SHA (see R12). The same function backs `CheckPullMergeable`, so the merge button, auto-merge and the API explain the reason before attempting the push.
- **Rationale**: Matches existing branch protection semantics with stale approvals ignored (spec assumption). Head-commit binding prevents approving one diff and merging another.
- **Note**: The branch-protection "admin can force merge" override does not bypass rulesets; only bypass actors or approved requests do (FR-005, FR-017).

## R8. Require verified signatures independent of email (FR-011)

- **Decision**: Add a key-based verifier `asymkey_service.VerifyCommitSignatureByKey(ctx, commit)` (in `services/asymkey`, next to `ParseCommitWithSignature`) that:
  - GPG: extracts the issuer key ID, loads keys with `asymkey_model.FindGPGKeyWithSubKeys`, verifies the signature, and requires the key to be verified (`Verified` or an activated email on the key as today), not expired (`ExpiredUnix`), and the owner `IsActive && !ProhibitLogin`.
  - SSH: parses the SSH signature's embedded public key, looks it up by fingerprint (`db.Find[asymkey_model.PublicKey]` with `FindPublicKeyOptions{Fingerprint, KeyTypes: [KeyTypeUser]}`), requires `KeyType == KeyTypeUser`, `Verified`, owner active; verifies with `sshsig.Verify(..., "git")`.
  - Instance key: accepted when the signature verifies against `setting.Repository.Signing` key (GPG or SSH per `SigningFormat`); recorded as signer "Gitea instance".
  - Returns signer account ID, key fingerprint, and the commit's author/committer for the Insights record.
- **Rationale**: The existing `ParseCommitWithSignature` matches SSH keys via committer email and never checks expiry or account state, which conflicts with G3 and the acceptance scenarios. A separate function avoids changing the commit-list verification badges and trust models.
- **Alternatives considered**: Changing `ParseCommitWithSignature` (rejected: alters UI trust semantics across the product).

## R9. Push protection scanning (FR-012/013/014, SC-009)

- **Decision**:
  - New module `modules/secretscan`: built-in pattern table (~40 high-confidence patterns, each with ID, display name, regex, keywords for prefiltering, redaction prefix length), `Scanner` compiled from built-ins (when `[rulesets] BUILTIN_SECRET_PATTERNS = true`) plus a ruleset's custom patterns, `Redact`, and `Fingerprint`.
  - Regexes use Go's `regexp` (RE2, linear time), so user-supplied custom patterns cannot cause catastrophic backtracking. Custom patterns are validated on save (`regexp.Compile`, max 1024 characters, max 20 per ruleset, must not match the empty string).
  - Added lines come from one streaming process per ref update: `git log --format=%H -p -U0 --no-color --no-ext-diff --no-textconv --no-renames --diff-merges=dense-combined <range>` with the hook env, parsed incrementally (one line at a time, so memory is bounded). For normal commits, `+` lines are scanned. For merge commits, only lines added relative to all parents (`++`) are scanned, so an evil merge is caught but merged-in content is not scanned twice (git ≥ 2.34 is required by Gitea and supports this flag; `--remerge-diff` needs 2.36 and is not used).
  - "Moved" lines: a match whose fingerprint also appears on a removed line of the same commit is not reported (acceptance 2.4).
  - Binary files (`Binary files ... differ`) are skipped. Files over 1 MB are skipped by checking blob sizes of the commit's changed paths (`git cat-file --batch-check` on the post-image blob IDs from `--raw` output) before scanning; skipped files are listed in evaluation details.
  - Per-pattern keyword prefilter (`strings.Contains` on lower-cased line) before running the regex, as gitleaks does, to keep 10 MB / 100-commit pushes within the 2 s budget.
  - Redaction: the pattern's known prefix (e.g. `AKIA`, `ghp_`) plus `…` plus the last 4 characters; values shorter than 12 characters show only `…` plus the last 2. Custom patterns have no prefix.
  - Fingerprint: `hex(HMAC-SHA256(key, patternID + "\x00" + value))`, key derived from `setting.GetGeneralTokenSigningSecret()`. Keyed so short secrets cannot be brute-forced from stored fingerprints.
- **Rationale**: Satisfies "never store the full value" (SC-010) while allowing approvals to survive rebases (FR-022).
- **Alternatives considered**: Vendoring gitleaks (rejected: large dependency for ~40 regexes; `go.mod` changes need strong justification); scanning blobs instead of diffs (rejected: scans unchanged content).

## R10. Bypass requests (FR-019 – FR-023)

- **Decision**:
  - Every rejected ref update writes a `ruleset_rule_suite` with its per-ruleset evaluations before rejecting; its ID is the blocked push page `/{owner}/{repo}/rules/insights/{suite_id}`.
  - Creating a request: from the blocked push page or API, referencing the suite and one failing ruleset; or with `git push -o ruleset.bypass-reason="..."`. `HookOptions.GitPushOptions` is already passed to pre-receive (`cmd/hook.go:196`), and `receive.advertisePushOptions` is already enabled, so the hook reads the option and creates one request per failing ruleset that has reviewers. The push is still rejected; the output prints the request URLs.
  - Covered violations: the set of failing rule types, plus fingerprints for push-protection findings.
  - Decision is a conditional `UPDATE ... SET status=? WHERE id=? AND status='pending' AND expires_unix > now` (first decision wins without locks; backend guideline on read-then-write). Requesters cannot decide their own requests. Reviewers must currently be members of a reviewer team of the ruleset.
  - Approval window: `approved_unix + 24h`. Expiry: `created_unix + 7d`; a cron task flips stale `pending` rows to `expired`, and the conditional update refuses late decisions even before the cron runs.
  - Applying an approval in the hook: for each failing ruleset, look up approved, unexpired requests by `(repo_id, ruleset_id, ref_name, requester_id == doer)`. If every violation of that ruleset is covered (rule type in the request; for push protection, every finding fingerprint in the request), the outcome becomes `bypassed` with the request ID. Otherwise the whole ruleset still fails.
- **Personal repositories**: rulesets of repositories owned by users cannot have reviewer teams, so no request is offered. Repository rulesets of organization repositories may use that organization's teams as reviewers (team *bypass actors* remain organization-ruleset-only per FR-016).

## R11. Notifications and email for bypass requests (FR-020/021)

- **Decision**: Add `NotificationSourceBypassRequest` to `models/activities/notification.go` (stores `RepoID`; link goes to the repository's bypass request list `/{owner}/{repo}/rules/bypass-requests`), following `CreateRepoTransferNotification`. Update the four switch points (`HTMLURL`/`Link`, `services/convert/notification.go`, `routers/api/v1/notify` `subjectToSource`, `templates/user/notification/notification_div.tmpl`). Emails follow `services/mailer/mail_repo.go` `SendRepoTransferNotifyMail`: group recipients by language, new templates `templates/mail/repo/ruleset_bypass_request.tmpl` and `ruleset_bypass_decision.tmpl` with `.devtest.yml` samples. Dispatch via new notifier methods `RulesetBypassRequested` / `RulesetBypassDecided` in `services/notify`.
- **Rationale**: Reuses existing per-user notification and mail plumbing; no new column on the large `notification` table.

## R12. External checks (FR-025 – FR-032)

- **Decision**:
  - HTTP client: `egress.NewSecurityPolicy("ruleset-check").NewHTTPTransport()` (the policy for `[security] EGRESS_MODE` / `ALLOWED_HOST_LIST` with `[proxy]` settings, already used for OAuth2 avatars). The dialer checks every connection, including each redirect hop. Additionally `CheckRedirect` limits to 5 hops and calls `policy.CheckHostIPs(req.URL)` on each hop, so destinations reached through a proxy are also screened by name (same approach as `NewWebhookPolicy`). The URL is also checked with `CheckHostIPs` on save, so the admin sees the policy error immediately (acceptance 6.5).
  - Request: `POST`, JSON body (see contracts/external-check.md), headers `X-Gitea-Signature` (hex HMAC-SHA256 of body with the shared secret, same scheme as webhooks in `services/webhook/deliver.go`), `X-Gitea-Event: ruleset_check`, `X-Gitea-Delivery`.
  - Response: 2xx with JSON `{"state": "success"|"failure", "description": "...", "target_url": "..."}`; anything else (non-2xx, unparsable, unknown state) is `failure` with the first 1 KB stored as admin-only details.
  - Dispatch: a unique queue `ruleset_external_check` (`queue.CreateUniqueQueue`, registered in `routers/init.go`) fed by the post-receive path (pushes to targeted refs) and the pull request notifier (`NewPullRequest`, `PullRequestSynchronized`) for PRs whose base branch is targeted. The handler marks the status `pending`, then performs up to 1 + 3 attempts with backoff 2 s, 4 s, 8 s on transport errors, timeouts, 429 and 5xx; 4xx and bad bodies fail immediately.
  - Results: row in `ruleset_check_result` (source of truth for merge gating) and a mirrored commit status `ruleset/<name>` created through an internal function that bypasses the reserved-prefix check. `target_url` points at `/{owner}/{repo}/rules/checks/{result_id}`, which shows failure details only to repository admins (and organization owners for organization checks); readers see state and description.
  - Reserved prefix: `services/repository/commitstatus.CreateCommitStatus` (the path both the API and Actions use) rejects contexts starting with `ruleset/` with a typed error mapped to HTTP 422 in `routers/api/v1/repo/status.go`. Merge gating never trusts commit statuses for external checks (acceptance 6.4), so statuses posted before the upgrade are harmless.
  - Secrets: `secret.EncryptSecret(setting.SecretKey, …)`, never returned after save.
  - Timeout: per-check value, default and maximum from `[rulesets] EXTERNAL_CHECK_TIMEOUT` (default 10 s).
- **Rationale**: Reuses the existing egress policy instead of new settings, honors the instance proxy, and makes spoofing impossible by design.
- **Alternatives considered**: Reusing webhook delivery (`hook_task`): rejected because webhooks have no retries and use the webhook-specific proxy and allow-list settings.

## R13. Rule Insights storage, visibility and retention (FR-033 – FR-038)

- **Decision**: One `ruleset_rule_suite` row per ref update that had at least one Active or Evaluate ruleset (records actor, ref, before/after, overall result), with one `ruleset_evaluation` row per ruleset (ruleset ID and a name snapshot, enforcement, outcome, bypass entry or request ID, JSON details). Repository view lists evaluations joined with suites, filterable by ruleset, actor, outcome and ref, paginated by `id` descending. The organization view adds `repo_id IN (accessible repos)` using `repo_model.AccessibleRepositoryCondition`. Details JSON holds redacted findings, signer records, failing commit/check, skipped files; the handler strips findings and rejected-commit details unless the viewer is the pusher, a reviewer of that ruleset, a repository admin or (org rulesets) an org owner (FR-015/035). A cron task `cleanup_ruleset_insights` deletes suites/evaluations older than `[rulesets] INSIGHTS_RETENTION` (default 180 days), modelled on `registerDeleteOldAuditEvents`.
- **Rationale**: Suite = the blocked push page; evaluation = per-ruleset filtering. Pass outcomes on every push could produce many rows; retention and an index on `(repo_id, created_unix)` bound it.
- **Writes**: Suites are inserted in the pre-receive handler before responding (rejected pushes must be recorded, and there is no post-receive for them). Inserts are small (1 suite + N evaluations); they happen after evaluation, outside any long transaction.

## R14. Instance settings (FR-007, FR-039)

- **Decision**: New section in `modules/setting/ruleset.go`, mapped with `mustMapSetting`, documented in `custom/conf/app.example.ini`:
  ```ini
  [rulesets]
  ENABLED = true
  BUILTIN_SECRET_PATTERNS = true
  MAX_RULESETS_PER_OWNER = 75
  EXTERNAL_CHECK_TIMEOUT = 10s
  INSIGHTS_RETENTION = 4320h
  ```
  "Per owner" means per organization for organization rulesets and per repository for repository rulesets. When `ENABLED = false` no ruleset is evaluated, UI and API routes return 404, and the external check queue is idle.
- **Rationale**: Follows the struct-mapped pattern of `modules/setting/audit.go`. The cheat sheet companion PR is required by `docs/development.md`.

## R15. Audit events (FR-041)

- **Decision**: New actions in `models/audit/action.go`, with `ScopedActions` in `services/audit/scoped.go`: `{repository,organization}:ruleset:{add,update,remove}`, `repository:ruleset:bypass_request:{approve,deny}`, `{repository,organization}:ruleset:external_check:{add,remove}`. Recorded from the service layer with `audit.RecordScoped`.

## R16. UI technology

- **Decision**: Go templates with Fomantic forms, like branch protection settings (`templates/repo/settings/protected_branch.tmpl`). A small vanilla TS module `web_src/js/features/repo-settings-ruleset.ts` adds and removes pattern rows and bypass actor rows (no Vue). Forms submit with `fetch-action.ts` / standard forms. Insights is a server-rendered list with filter dropdowns.
- **Rationale**: Frontend guideline: use templates for simple pages, avoid mixing Vue and Fomantic.

## R17. REST API shape

- **Decision**: GitHub-compatible paths and field names where they exist: `/repos/{owner}/{repo}/rulesets`, `/orgs/{org}/rulesets`, `/repos/{owner}/{repo}/rules/branches/{branch}` (rules that apply), `/repos/{owner}/{repo}/rulesets/rule-suites` and `/orgs/{org}/rulesets/rule-suites` (Insights). Gitea-specific additions: `/repos/{owner}/{repo}/rulesets/bypass-requests`, `/repos/{owner}/{repo}/rulesets/external-checks`, `/orgs/{org}/rulesets/external-checks`. Field names `enforcement`, `target`, `conditions.ref_name.include/exclude`, `conditions.repository_name.include/exclude`, `rules[].type/parameters`, `bypass_actors[].actor_type/actor_id` follow GitHub, with Gitea actor types (`User`, `Team`, `RepositoryAdmin`, `DeployKey`, `GiteaActions`).
- **Rationale**: Backend guideline requires GitHub compatibility where possible; existing automation can be ported.

## R18. Testing strategy

- **Decision**: Unit tests for `modules/secretscan` (patterns, redaction, fingerprint, prefilter), condition matching, and the evaluator (pure function over a facts struct: doer, refs, commits, findings). Model tests with fixtures in `models/fixtures/ruleset*.yml`. Integration tests in `tests/integration/ruleset_*_test.go` reusing the `doProtectBranch`/git push helpers in `git_general_test.go`, with a `httptest.Server` stub for external checks (allowed via `setting.Security.AllowedHostList` override in the test). One e2e test `tests/e2e/repo-rulesets.test.ts` for creating a ruleset and viewing Insights. Migration test `modelmigration/v29/v370_test.go`.
- **Rationale**: AGENTS.md: fewest, fastest tests; unit where isolated; integration under 2 s each.

## R19. Prior art reviewed

- GitHub rulesets (enforcement `active`/`evaluate`/`disabled`, `~DEFAULT_BRANCH`/`~ALL`, bypass actors, rule suites/Insights API), GitHub push protection with delegated bypass (redacted secrets, reviewers, 7-day request expiry), GitLab push rules (secret prevention) and external status checks (signed HTTP callbacks, `passed`/`failed`). Gitea specifics: no merge queue, teams only in organizations, deploy tokens share the deploy-key model.

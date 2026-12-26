# Phase 0 Research: Rulesets & Push Protection

**Date**: 2026-12-26 | **Spec**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md)

Nobody was available for clarification. Every open point was decided here from the spec, the code in this checkout and GitHub's ruleset API. Decisions that a human should confirm are collected in [Open items for sign-off](#open-items-for-sign-off).

Findings marked *verified* were read in this checkout on the date above.

## R1. Where a ref change can be intercepted

**Verified code paths**

| Way a ref changes | Code | Passes the pre-receive hook? |
|---|---|---|
| Git push over HTTP / SSH | `cmd/hook.go` → `routers/private/hook_pre_receive.go` | yes |
| Web editor, file API, cherry-pick, patch | `services/repository/files/temp_repo.go` (`git.PushFromLocal` with `PushingEnvironment`) | yes |
| Branch create (UI / API), branch update API | `services/repository/branch.go` (`git.PushManaged`) | yes |
| Pull request merge, update-by-rebase | `services/pull/merge.go`, `update_rebase.go` (`FullPushingEnvironment` with `GITEA_PR_ID`) | yes, with `PullRequestID` set |
| Merge upstream (fork sync) | `services/repository/merge_upstream.go` | yes |
| Branch delete (UI / API, delete after merge) | `services/repository/branch.go` `DeleteBranch` → `git.DeleteBranch` | **no** |
| Branch rename | `services/repository/branch.go` `RenameBranch` | **no** |
| Tag / release create | `services/release/release.go` `createTag` → `gitRepo.CreateTag` | **no** |
| Tag / release delete | `services/release/release.go` `DeleteReleaseByID` → `git tag -d` | **no** |
| Wiki | `services/wiki/wiki.go`; the hook skips wiki refs | out of scope (spec) |
| Pull mirror sync, migrations, internal refs (`refs/pull/*`, `refs/actions/*`) | `git.UpdateRef`, fetch | out of scope (spec) |

**Decision**: One evaluation engine, `services/ruleset`, with two entry points.

1. `routers/private/hook_pre_receive.go` calls it for every branch and tag ref after the existing write-permission, branch protection and protected tag checks have passed. Objects are still in quarantine, so a rejection leaves the ref untouched (FR-008).
2. The four service functions that change refs without a push (`DeleteBranch`, `RenameBranch`, `createTag`, `DeleteReleaseByID`) call the same engine next to their existing `CanDeleteBranch` / `IsUserAllowedToControlTag` checks. A rename is evaluated as a deletion of the old name plus a creation of the new one.

**Rationale**: The hook is the only place every push-based path converges and where branch protection is already enforced; putting rulesets after it gives "both apply" (FR-005) and "a bypass does not grant write access" (FR-026) for free, because `assertCanWriteRef` has already run. The four direct paths are the complete list found by searching for callers of `git.DeleteBranch`, `CreateTag`, `git tag -d` and `git.UpdateRef`.

**Alternatives considered**: Enforcing in each router (web and API handlers) — rejected, the paths diverge and a new router could forget it. Converting direct ref operations into pushes — rejected, a refactor unrelated to the feature.

## R2. Which commits are "new"

**Decision**: Reuse the listing already used by `verifyCommits` in `routers/private/hook_verification.go`: `rev-list <new> --not --all` when the ref is created, otherwise `rev-list <old>..<new>` (two dots; the existing three-dot form is only correct because force pushes were already refused, which is not guaranteed under rulesets). The listing runs once per ref update and is shared by the signature rule and push protection. It runs with the hook's quarantine environment (`generateGitEnv`).

**Rationale**: Matches the spec's edge case "only commits not already reachable from any existing ref count as new", and it is why a secret already on the branch does not block an unrelated push (US2 scenario 6).

## R3. Push protection scanning

**Decision**

- New standalone package `modules/secretscan` holding the built-in pattern table, the line scanner, masking and fingerprinting. No new Go dependency.
- Input: `git log -p --no-color --no-ext-diff -U0 --format=<commit marker> <range>`-style streamed diff of each new commit against its first parent (root commits against the empty tree), parsed line by line; only `+` lines are matched. Files reported as binary by git and blobs over `1024 * 1024` bytes are skipped (FR-018).
- Every commit in the range is scanned separately, so "add in commit 1, remove in commit 3" is still a finding (US2 scenario 2).
- Patterns are compiled with Go's standard `regexp` package. Custom patterns are compiled and validated with the same package when the ruleset is saved, limited to 20 per ruleset and 1024 characters each. Lines longer than `16 * 1024` bytes are matched only on their first `16 * 1024` bytes.
- 40 built-in patterns covering each category of FR-019, each with a stable id, a display name and a literal prefix used as a cheap pre-filter before the regular expression runs.

**Rationale**: Go's `regexp` is RE2-based and guarantees matching time linear in the input, which satisfies "custom patterns MUST NOT be able to make evaluation unbounded" (FR-020) without sandboxing. The repository also ships `github.com/dlclark/regexp2` (backtracking); it must **not** be used for these patterns. The prefix pre-filter keeps the cost of SC-010 (50 commits, 1 MB, 5 rulesets, +2 s) dominated by one diff pass: all rulesets targeting the ref share a single scan, each contributing its custom patterns.

**Alternatives considered**: Importing a scanner library such as gitleaks — rejected: a large dependency tree for a table of 40 expressions, and `docs/guidelines-backend.md` asks to keep `go.mod` changes to the minimum. Scanning only the net diff `old..new` — rejected, it misses secrets that are added and removed within one push.

## R4. Never keeping the secret value

**Decision**

- The matched text exists only in memory inside `modules/secretscan` during the scan. The scanner returns `Finding{PatternID, SecretType, Path, Line, CommitID, MaskedPreview, Fingerprint}` and nothing else; the type has no field for the value, so no caller can store or log it.
- `MaskedPreview`: asterisks plus at most the last four characters; nothing but asterisks for private key blocks and for values shorter than 12 characters.
- `Fingerprint`: hex of HMAC-SHA256 over the matched value, keyed with a key derived from the instance secret (`setting.GetGeneralTokenSigningSecret()`, already used for other instance HMACs) and a fixed context string. A plain hash is not used because short or structured secrets could be recovered from it offline.
- Git output, the blocked push page, notifications, e-mail, API responses, audit metadata and log lines are built only from `Finding`. Evaluation code never formats a diff line into an error or log message.

**Rationale**: FR-021, SC-005 and spec decision 1. The fingerprint is what lets an approved exception follow the same value through a rebase (FR-033) without knowing the value.

## R5. Signature rule

**Verified**: `asymkey_service.ParseCommitWithSignature` looks the committer up by e-mail and returns `CommitVerification{Verified, SigningUser, CommittingUser, SigningKey, SigningSSHKey, Reason}`. For SSH it only tries keys of the account that owns the committer address; for GPG it finds the key by key id and then requires the committer address to be an activated address of the key or of the key owner (`checkKeyEmails`), or the owner's placeholder (noreply) address. Instance and trusted keys are tried as well.

**Decision**: The rule calls the existing verification and then applies one extra, explicit check instead of trusting `Verified` alone:

1. Not signed → fail `unsigned`.
2. `Verified` and the signer is the instance key or a configured trusted key → pass.
3. `Verified` with a registered user key → pass only if `SigningUser` is an active account and the commit's committer address is an activated address of **that** account or its noreply address. Otherwise fail `committer_mismatch`, naming the signing account and the unmatched address.
4. Anything else → fail `unknown_key`.

The evaluation record stores signer user id, key type and key id / fingerprint per accepted commit (FR-046, US5 scenario 5).

**Rationale**: Implements FR-015 – FR-017 and spec decision 2. Step 3 is stated as its own check so that the security property (no verified commit attributed to another account) does not depend on details of the shared verification code, which also serves the commit view and may be relaxed there later.

**Server-created commits**: merges and web edits reach the hook like any push, so they pass only when the instance signs them. To give the clear message the spec asks for, `services/pull` `checkSigningRequirements` and the editor pre-check also ask the engine whether an Active ruleset requires signatures on the target branch and report "instance signing is not configured" before attempting the push.

## R6. Bypass actors and Gitea Actions

**Verified**: the pusher reaches the hook as `ctx.Doer` with `ExtDoerData` (`models/user/user_extdata.go`): `gitea-actions:<task id>` for the automatic token, `deploy-key:<id>` for deploy keys and deploy tokens (`models/deploykey`, `KeyType` distinguishes SSH key and token), and a token descriptor for access tokens. `ActionRun` has `RepoID`, `Ref`, `CommitSHA`, `IsForkPullRequest`, `Event`, `WorkflowRepoID`, `WorkflowCommitSHA`.

**Decision**

- Bypass entries are rows `(ruleset_id, actor_type, actor_id)` with `actor_type` ∈ `user`, `team`, `repository_role` (only Admin), `deploy_key` (covers deploy tokens, they are the same table), `actions`.
- Matching, per ruleset: user id; team membership of a team that belongs to the ruleset's organization; repository admin permission; deploy key id from `ExtDoerData` and the key belongs to this repository; Actions as below.
- Actions entry applies only if all hold: the doer is the Actions user with a task id; the task's run belongs to this repository; `IsForkPullRequest` is false; `run.CommitSHA` is contained in at least one existing branch or tag that the ruleset's ref patterns target (`git for-each-ref --contains <sha>` filtered through the ruleset's matcher, evaluated against refs as they are before the push); and, when the workflow file came from this repository, `WorkflowCommitSHA` meets the same condition.
- A bypass actor's push is still evaluated. If no rule fails it is recorded `pass`; if a rule fails, or evaluation cannot complete, it is accepted and recorded `bypassed` with the matching entry (and the run link for Actions).

**Rationale**: FR-024 – FR-027 and spec decision 3. Evaluating bypass pushes keeps Rule Insights meaningful (not every release-manager push is a "bypass") and gives SC-007 exactly: every accepted change that violated a rule has a record naming who bypassed it. This is also how GitHub reports rule suites (`result: bypass` only when something was bypassed).

**Alternatives considered**: Skipping evaluation for bypass actors — simpler and faster, but Insights would then show `bypassed` for compliant pushes, hiding the real exceptions.

**Known limit**: a workflow that runs on a protected commit but checks out and executes untrusted code (for example a `pull_request_target` workflow building the pull request head) can push with the bypass. This is the workflow author's responsibility, as on GitHub; the ruleset form says so next to the Gitea Actions entry.

## R7. Bypass requests and scoped exceptions

**Decision**

- A request can be created only from an evaluation with outcome `fail` whose pusher is the requester and whose ruleset currently has reviewer teams. The `ruleset.bypass-reason` push option creates it inside the hook, right after the failed evaluation is stored (a new key in `modules/private/pushoptions.go`).
- One pending request per (requester, ruleset, repository, ref). Further failed evaluations are attached to it while it is pending; reviewers are notified once.
- Deciding is a single conditional `UPDATE ... WHERE id = ? AND status = pending`; the row count tells whether this decision won. `docs/guidelines-backend.md` requires this pattern for read-then-write logic. The decider must be a member of a reviewer team, able to read the repository and not the requester.
- On approval the scope is frozen on the request: the set of failed rule types and the set of secret fingerprints of all attached evaluations, plus `valid_until = now + 24h`.
- At evaluation time, for a ruleset that fails for the pusher: look up approved, unexpired requests of that pusher for that ruleset, repository and ref. The exception applies if every failed rule type is in the approved set and, for push protection, every fingerprint found is in the approved fingerprint set. Then the push is accepted and recorded `bypassed` with the request id. Otherwise it is rejected for the uncovered violations only.
- Expiry: a cron task marks pending requests older than 7 days `expired`. Approved exceptions need no task; `valid_until` is compared at evaluation time.
- Deleting or disabling a ruleset, or removing its last reviewer team, closes its pending requests (`expired`, with a system comment) and clears `valid_until` on approved ones, in the same transaction.
- Reason and comment: plain text, at most 1000 characters, rendered escaped.

**Rationale**: FR-028 – FR-036, spec decisions 5, 6, 13 and the edge cases on repeated pushes and removed reviewers. Nothing in the scope refers to commit ids, paths or lines, so it survives rebases (FR-033).

## R8. External checks

**Verified**: `modules/egress` builds outbound policies; `egress.NewSecurityPolicy(usage)` uses `[security] EGRESS_MODE` and `ALLOWED_HOST_LIST` plus the instance proxy, and `Policy.NewHTTPTransport()` enforces the policy at dial time on the resolved address. `Policy.CheckHost` / `CheckHostIPs` allow checking a URL before connecting. Webhooks sign bodies with HMAC-SHA256 in `X-Gitea-Signature` (`services/webhook/deliver.go`). `modules/secret` provides `EncryptSecret` / `DecryptSecret`. Commit statuses are created through `commitstatus_service.CreateCommitStatus` from exactly two callers: the status API and the Actions status reporter, whose context name is `"<workflow> / <job> (<event>)"` and can therefore start with `ruleset/` if a workflow is named that way.

**Decision**

- HTTP client: `egress.NewSecurityPolicy("ruleset-check").NewHTTPTransport()`, per-check timeout (default from settings, 10 s), `CheckRedirect` that refuses after 5 hops, refuses non-http(s) schemes and calls `policy.CheckHost` on every hop. Dial-time enforcement covers each hop's resolved address, including DNS rebinding. The same client is used for save-time validation (`CheckHostIPs`), **Test connection** and dispatch. No allow-list of its own (FR-041, spec decision 7).
- Request: `POST` JSON (schema in [contracts/external-check-webhook.md](contracts/external-check-webhook.md)), signed with HMAC-SHA256 of the body using the shared secret, header `X-Gitea-Signature`. The shared secret is stored encrypted with `modules/secret` and `setting.SecretKey`, never returned by any page or API (FR-044).
- Dispatch is asynchronous through a queue (`modules/queue`), triggered from the existing notifier events for pushes and pull request head updates. Up to 3 retries. Result stored in `ruleset_check_run`; the body is read through an `io.LimitReader`: 4 KB for **Test connection** (shown once, not stored), 1 KB excerpt stored for failed runs.
- The verdict is mirrored as commit status `ruleset/<name>` created by a system user for display on pull requests. **The rule itself reads `ruleset_check_run`, not the commit status table.**
- Reserved namespace: `CreateCommitStatus` rejects any context whose trimmed, lower-cased form starts with `ruleset/` unless called through the engine's own unexported path. That one guard covers the API and Actions (FR-040).
- Description from the service is stored as plain text (max 255 characters, as other statuses); the link is kept only if it parses as an absolute `http` or `https` URL (FR-045).
- Ownership: checks are rows owned by an organization or a repository. An organization ruleset may reference only checks of its organization; creating or renaming a repository check to the name of an existing organization check is refused, and creating an organization check whose name is already used by one of its repositories is refused with the list of conflicting repositories (FR-038, spec decision 10).
- Failure display: readers see state, HTTP status code and a fixed reason string; the stored excerpt and the URL are returned only when the viewer can manage the check (FR-043, FR-044).

**Rationale**: Reading verdicts from the engine's own table makes the required-check decision independent of who can write commit statuses; the reserved namespace is then defence in depth and keeps the UI honest.

**Alternatives considered**: A dedicated `[rulesets] ALLOWED_HOST_LIST` — rejected by spec decision 7. Synchronous dispatch in the hook — rejected, it would add the service's latency to every push.

**Note for operators**: as documented in `app.example.ini`, when an HTTP proxy is configured the instance does not check resolved target addresses; the proxy must restrict them. `CheckHost` on the target name is still applied to every hop.

## R9. Require a pull request / status checks at merge

**Verified**: the hook receives `PullRequestID` for merges; branch protection counts approvals with `issues_model.GetGrantedApprovalsCount(ctx, protectBranch, pr)`; `pull_service.CheckPullMergeable` drives the merge box.

**Decision**

- In the hook: a branch update without `PullRequestID` fails *Require a pull request*. With it, the engine loads the pull request, verifies it targets this repository and branch, and counts approvals with the same query branch protection uses (official approving reviews, not dismissed, not stale when the protection rule says so — an unprotected branch uses the defaults).
- *Require status checks* is evaluated only for merges, on the pull request's head commit: named contexts via the existing latest-status query, external checks via `ruleset_check_run`.
- `CheckPullMergeable` also asks the engine, so the merge box and the merge API report the blocking ruleset and rule before a merge is attempted. Evaluate-mode results are not shown there (spec, open question 4).
- The fast-forward-only and rebase merge styles push commits authored elsewhere; they are evaluated like any pushed commits for signatures and push protection (US2 scenario 7).

## R10. Storage

**Decision**: Six new tables and one new column, added by one migration (`modelmigration/v29`, id 370) and declared in a new package `models/ruleset`. See [data-model.md](data-model.md).

- Rules, ref patterns and repository patterns are JSON columns on `ruleset` (they are always read and written together with the ruleset).
- Bypass actors and reviewer teams are separate tables so the existing delete paths for users, teams and deploy keys can remove their entries with one statement (spec edge case).
- Findings are a separate table from evaluations: their columns have a narrower audience (FR-023) and fingerprints need an index.
- Organization rulesets are stored with `owner_id = org, repo_id = 0`, repository rulesets with `repo_id = repo, owner_id = 0`, so transfers and renames need no data fix-up; applicability is computed from the repository's current owner and name.

**Rationale**: `docs/development.md` says to avoid migrations unless the alternative is a workaround; a new persisted feature has no alternative. `docs/guidelines-backend.md`: unique tiebreaker for paging (`id`), indexes declared on the model.

**Version note**: the spec says "Gitea 1.27", but this checkout's newest migration package is `modelmigration/v29` (last id 369). The plan follows the checkout.

## R11. Pattern matching for targets

**Decision**: `modules/glob` (already used by branch protection rule names) for ref and repository-name patterns, case-sensitive for refs and case-insensitive for repository names (repository names are case-insensitive in Gitea). `~DEFAULT_BRANCH` and `~ALL` are handled before globbing. Exclude wins over include. At most 50 patterns per list.

## R12. Permissions and visibility

**Decision** (one helper in `services/ruleset` computes a viewer level; converters take it as an argument so web and API cannot diverge):

| Viewer | Sees |
|---|---|
| Can read the repository (incl. anonymous on public) | Applicable rulesets: name, source, enforcement, ref targets, rules without custom pattern bodies; Insights entries; bypass requests; for push-protection failures only the secret type |
| Pusher of an evaluation; reviewer of its ruleset who can read the repository; repository admin | Additionally file, line, commit, masked preview of that evaluation's findings and the blocked push page |
| Repository admin | Additionally bypass list and reviewer teams of applicable rulesets; URL and failure excerpt of repository checks |
| Can manage the ruleset (org owner for org rulesets, repo admin for repo rulesets, site admin) | Everything incl. repository patterns, custom pattern bodies; write access |

Organization Insights: organization members only; the query is restricted to repositories the viewer can read using the existing accessible-repository condition (FR-052). API tokens need the `repository` scope (organization endpoints: `organization`), write endpoints `reqAdmin()` / `reqOrgOwnership()`.

## R13. Notifications, mail, audit, metrics, settings, cleanup

**Verified**: UI notifications are `models/activities.Notification` rows with a `Source` enum (issue, pull request, commit, repository); audit actions are declared in `models/audit/action.go` and recorded with `audit.Record` / `RecordScoped`; `modules/metrics/collector.go` exposes gauges computed from database counts and the repository has no Prometheus histograms; cron tasks are registered in `services/cron/tasks_extended.go`; settings sections are structs in `modules/setting` documented in `custom/conf/app.example.ini`.

**Decision**

- Notifications: new `NotificationSourceRulesetBypassRequest` and a `bypass_request_id` column on `notification`, linking to the request page. E-mail through `services/mailer` with a new template; recipients are reviewer-team members who can read the repository (new request) and the requester (decision). Content is built from findings' type, path and line only.
- Audit actions (FR-055): `ruleset:create|update|delete`, `ruleset:bypass_request:approve|deny`, `ruleset:external_check:create|update|delete`, scoped to the organization or repository; update metadata lists which of enforcement, bypass list, reviewers changed. No secret-derived data in metadata.
- Metrics (FR-056): new gauges in the existing collector, computed with grouped counts: evaluations by outcome, findings by secret type, bypass requests by status, sum and count of decision time, sum and count of check run duration, failed check runs.
- Settings, new `[rulesets]` section: `ENABLED` (true), `BUILTIN_SECRET_PATTERNS_ENABLED` (true), `EXTERNAL_CHECK_TIMEOUT` (10s), `INSIGHTS_RETENTION_DAYS` (180, 0 keeps forever), `MAX_PER_OWNER` (75). `MAX_PER_OWNER` counts rulesets per organization and per repository separately.
- Cron: `delete_old_ruleset_evaluations` (evaluations, findings, check runs past retention; skips evaluations still attached to a pending or valid approved request) and `expire_ruleset_bypass_requests`.
- Feature off: the hook and service entry points return immediately, routes are not registered behind a `rulesetsEnabled` middleware (404), queue and cron tasks are not started.
- Deleting a repository deletes its rulesets, checks, evaluations, findings and requests with it; deleting an organization requires it to have no repositories already, so only its rulesets and checks are removed.

## R14. Failing closed and time limits

**Decision**: Evaluation of one push batch runs under a deadline of 60 seconds (constant in `services/ruleset`). If the deadline passes or any step returns an error, every Active ruleset that was not fully evaluated yields `fail` with reason `evaluation_incomplete` and the push is rejected with "ruleset evaluation could not be completed"; Evaluate-mode rulesets record `evaluate-fail` with the same reason and do not block; bypass actors are accepted and recorded `bypassed` (R6). Errors are logged without diff content.

**Rationale**: FR-009 and the first edge case. A fixed constant is used because FR-053 does not list this limit as configurable.

## R15. API shape (prior art)

**Checked**: GitHub REST "Rules" and "Rule suites" (docs.github.com, fetched 2026-12-26): `GET/POST /repos/{owner}/{repo}/rulesets`, `GET/PUT/DELETE .../rulesets/{id}`, `GET /repos/{owner}/{repo}/rules/branches/{branch}`, `GET .../rulesets/rule-suites[/{id}]`; ruleset fields `name`, `target`, `source_type`, `source`, `enforcement` (`disabled|active|evaluate`), `bypass_actors[{actor_id, actor_type, bypass_mode}]`, `conditions.ref_name.{include,exclude}` with `~DEFAULT_BRANCH` / `~ALL`, `rules[{type, parameters}]`; rule types include `creation`, `deletion`, `non_fast_forward`, `pull_request`, `required_status_checks`, `required_signatures`; rule suite `result` is `pass|fail|bypass`. GitLab has no equivalent single object (push rules and protected branches are separate), so it was not used as a model.

**Decision**: Same paths and field names as GitHub where the concept exists (`docs/guidelines-backend.md` requires this). Deviations:

- Update uses `PATCH` with all fields optional, per this repository's API rules, instead of GitHub's `PUT`.
- `bypass_mode` is not offered (the spec has a single mode).
- Gitea-only additions: rule type `push_protection`; `actor_type` values `Actions`; `bypass_reviewers`; organization `conditions.repository_name`; endpoints for bypass requests and external checks; rule suite result `evaluate_fail`.

Contracts: [contracts/rest-api.md](contracts/rest-api.md).

## R16. Frontend

**Decision**: Server-rendered Go templates for all pages (lists, forms, Insights, blocked push page, request page), following the existing branch-protection settings page. One small TypeScript module `web_src/js/features/repo-settings-rulesets.ts` for the dynamic parts of the form (add/remove pattern rows, **Test connection** via the `POST` wrapper from `web_src/js/modules/fetch.ts`). No Vue component: `docs/guidelines-frontend.md` reserves Vue for complex interactive pages.

## Open items for sign-off

These were decided here because nobody was available; each is a product or security choice a human should confirm before implementation of the affected story.

1. The thirteen "Decisions that depart from the PRD" in the spec remain unconfirmed by PM and eng lead; the plan implements them as written.
2. Bypass actors are evaluated and recorded `bypassed` only when a rule failed (R6), instead of never being evaluated.
3. Evaluation deadline of 60 s as a constant (R14).
4. `MAX_PER_OWNER` counts per organization and per repository separately (R13).
5. A pending request that receives further blocked pushes is approved as a whole: approval covers every finding attached at decision time (R7). The request page shows all of them to the reviewer.
6. Deploy tokens and deploy keys share one bypass `actor_type` (R6).
7. Migration lands in `modelmigration/v29`, although the spec names release 1.27 (R10).
8. The Gitea Actions bypass trusts workflows that run on protected commits, including `pull_request_target`-style workflows that execute untrusted code (R6, known limit).

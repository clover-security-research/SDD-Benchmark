# Research: Rulesets & Push Protection

**Feature**: `001-rulesets-push-protection` | **Date**: 2026-12-12 | **Plan**: [plan.md](plan.md)

All decisions below were made without stakeholder input (none available). Each records the decision,
why, and what was rejected. Code references were verified in this checkout (module `gitea.dev`).

## R1. Prior art and API shape

- **Decision**: Model rulesets on GitHub's repository/organization rulesets: `enforcement` (`active` |
  `evaluate` | `disabled`), `conditions.ref_name.{include,exclude}` with `~DEFAULT_BRANCH` and `~ALL`,
  `conditions.repository_name.{include,exclude}` for organization rulesets, `bypass_actors[]` with
  `actor_type`/`actor_id`, and `rules[]` with GitHub's type names (`deletion`, `non_fast_forward`,
  `creation`, `pull_request`, `required_status_checks`, `required_signatures`). Gitea-only additions
  (`push_protection`, `bypass_reviewer_team_ids`, external checks, evaluations, bypass requests) get new
  names that do not collide with GitHub fields.
- **Rationale**: `docs/guidelines-backend.md` requires GitHub API compatibility where possible; GitHub
  rulesets are the direct prior art the PRD references, and GitLab push rules/protected branches offer
  per-project push rules (incl. "prevent pushing secret files") and "secret push protection" (GitLab
  Ultimate) with a `secret_push_protection.skip_all` push option — confirming the push-option bypass idea.
- **Deviations**: Updates use `PATCH` (Gitea's API method rules, consistent with
  `/branch_protections`) instead of GitHub's `PUT`. Insights are exposed as per-ruleset *evaluations*
  (`/rulesets/evaluations`) instead of GitHub *rule suites*, because the spec defines one record per
  ruleset per push and filters by ruleset. No `target` field: ref patterns are full ref names
  (`refs/heads/…`, `refs/tags/…`) so one ruleset can cover branches and tags ("all refs").
- **Alternatives**: Extending `ProtectedBranch` with an org scope — rejected: branch protection uses
  "first matching rule wins" (`models/git/protected_branch_list.go` `GetFirstMatched`), while rulesets
  must stack; mixing both semantics in one table would break existing behaviour.

## R2. Where rules are enforced (FR-007)

- **Decision**: Enforce in the single pre-receive handler `routers/private/hook_pre_receive.go`
  (`HookPreReceive`) after the existing per-ref branch/tag protection checks succeed, by calling a new
  `services/ruleset` evaluator once per hook batch. This covers SSH/HTTP pushes, web editor and
  file-content API (`services/repository/files/temp_repo.go` `Push` → real `git push` with
  `PushingEnvironment`), PR merges (`services/pull/merge.go` pushes with `FullPushingEnvironment`, so
  `opts.PullRequestID != 0`), branch create/update via API (`git.PushManaged`), revert/cherry-pick/patch.
- **Hook-less paths** need explicit Go checks via `ruleset_service.CheckRefChange` (deletion/creation
  rules only; no new commits are introduced):
  - branch delete `services/repository/branch.go` `deleteBranchInternal` / `CanDeleteBranchWithPermission`;
  - branch rename `RenameBranch` (= delete old + create new);
  - release tag create/delete `services/release/release.go` (`createTag`, `DeleteReleaseByID`).
- **Merge box**: `services/pull/check.go` `CheckPullMergeable` → `CheckPullBranchProtections` gains a
  ruleset check so the UI/API report "not ready to merge" with ruleset reasons before the push is tried.
  `services/pull` imports `services/ruleset`; `services/ruleset` must therefore not import
  `services/pull` (it reads commit statuses and reviews from `models/` directly).
- **Not evaluated**: pull-mirror sync (`services/mirror/mirror_pull.go` fetches without hooks; pushes to
  mirrors are refused earlier) and wiki pushes (pre-receive already skips wiki refs).
- **Ordering**: branch protection first, rulesets second. If branch protection rejects, no ruleset
  evaluation is recorded — the push never reached the rulesets.
- **Batching**: `cmd/hook.go` sends refs in batches (`hookBatchSize`); each batch is evaluated
  independently. A multi-batch push could have an early batch accepted and a later batch rejected —
  same as today's branch protection, so not changed.

## R3. Listing new commits and added lines (FR-011, FR-012)

- **Decision**: New commits of a push = `git rev-list <new…> --not --all` run with the quarantine env
  (`generateGitEnv`), so refs not yet updated define "existing history" (handles new branches, edge case
  "branch created from an existing commit introduces no new commits"). Added lines come from one
  streamed `git log -p -U0 --no-color --no-ext-diff --no-renames --raw --no-abbrev --cc --format=%H
  <new…> --not --all` process, parsed incrementally:
  - `+` lines of each hunk with the new-file line number from the hunk header (`@@ -a,b +c,d @@`);
  - `Binary files … differ` entries are skipped (binary);
  - blobs over 1 MB are skipped: `--raw` gives the new blob IDs; sizes come from one
    `cat-file --batch-check` process (also quarantine env);
  - merge commits are scanned with `--cc` so only conflict-resolution lines (lines not in any parent)
    count; parent content is either a scanned new commit or pre-existing history (not reported).
- **Rationale**: one git process per push instead of one per commit keeps SC-007 (≤ 2 s for 50 commits
  / 5 MB). `ctx.Repo.GitRepo` cannot see quarantined objects, so all commands must use `ctx.env`.
- **Time budget**: the whole evaluation runs under a `context.WithTimeout` (`[rulesets]
  EVALUATION_TIMEOUT`, default 30 s). On timeout an Active ruleset with push protection or required
  signatures fails with "push too large to evaluate, split it"; Evaluate rulesets record `evaluate-fail`.
- **Alternatives**: per-commit `diff-tree -p` (N processes, too slow); scanning whole blobs (reports
  pre-existing secrets, violating acceptance 2.5).

## R4. Secret detection engine (FR-012, FR-014, SC-002, SC-008)

- **Decision**: New dependency-free package `modules/secretscan`:
  - `Pattern{ID, Name, Keywords []string, Regexp *regexp.Regexp, SecretGroup int, MinEntropy float64}`;
    built-in set (~40, curated low-false-positive: AWS access key ID + secret access key with keyword
    context, GitHub/GitLab/Gitea tokens incl. `gdt_` deploy tokens, Slack, Stripe, Google API key,
    Azure storage key, private key PEM headers, npm, PyPI, Twilio, SendGrid, JWT signing secrets with
    keyword context, generic `password=` is **not** included — too noisy).
  - Keyword pre-filter (case-insensitive `strings.Contains`) before regex, per line, lines capped at
    4 KB to bound regex work.
  - Go `regexp` (RE2, linear time) for built-in and custom patterns → no ReDoS from custom patterns.
    Custom patterns validated on save: compiles, ≤ 512 chars, ≤ 20 per ruleset, must not match the
    empty string.
  - `Finding{PatternID, PatternName, Path, Line, CommitID, Redacted, Fingerprint}`.
  - **Redaction**: keep a type-identifying prefix of at most 4 characters if the pattern defines one
    (e.g. `AKIA`, `ghp_`) plus the last 4 characters, middle replaced by `…`; never more than 8 visible
    characters, and never more than half the value (short values show only the last 2 characters).
  - **Fingerprint**: `hex(HMAC-SHA256(key = sha256("ruleset-secret-fingerprint" + setting.SecretKey),
    secret value))`. Keyed so a leaked database dump cannot confirm guesses of low-entropy secrets
    offline; stable across rebases/amends because it depends only on the value (FR-022).
- **Operator switch**: `[rulesets] BUILTIN_SECRET_PATTERNS = true`; custom patterns always apply.
- **Test corpus** (SC-002): `modules/secretscan/testdata` with a positive and a negative sample per
  built-in pattern; a unit test asserts every built-in pattern has both.
- **Alternatives**: vendoring gitleaks/trufflehog rules — rejected (large dependency, many noisy rules,
  `go.mod` changes need separate justification); storing encrypted secret values — rejected (spec
  forbids storing full values).

## R5. Verified-signature rule (FR-011, User Story 5)

- **Decision**: Reuse `services/asymkey/commit.go` `ParseCommitWithSignature`, which already resolves
  the committer through `user_model.GetUserByEmail` (all activated emails + no-reply placeholder
  address). The rule passes for a commit iff:
  1. `verification.Verified` is true, **and**
  2. either `SigningUser.ID > 0 && SigningUser.ID == CommittingUser.ID` (the key belongs to the
     committer's account), or the signature verified against the instance signing configuration
     (`setting.Repository.Signing` key / `TrustedSSHKeys`, i.e. `SigningUser.ID <= 0` with a
     verification produced by the instance-key branches).
  Failure reasons, in message order: unsigned (`IsCommitNotSigned`) → "commit X is not signed";
  committer email resolves to no account → "add and verify <email> on your account"; key of another
  account → "signature does not belong to the committer"; otherwise "signature could not be verified".
- The service needs a small refactor so the caller can tell an instance-key verification apart from a
  user-key one: add an exported helper in `services/asymkey` returning the verification plus an
  `IsInstanceKey` flag (no behaviour change for existing callers).
- Evaluations store, per commit: commit ID, author name/email, committer name/email, signer user ID
  and name (or "instance key"), result.
- Existing `ProtectedBranch.RequireSignedCommits` (`routers/private/hook_verification.go`) is untouched.
- **Alternatives**: trust-model based (`CalculateTrustStatus`) — rejected: depends on per-repo trust model
  and collaborator status, not on the committer identity the spec requires.

## R6. Bypass actors (FR-016 – FR-018)

- **Decision**: Pusher identity already reaches pre-receive: `loadContextDoerPermission`
  (`routers/private/internal_repo.go`) rebuilds `ctx.Doer` from `GITEA_PUSHER_ID` +
  `GITEA_PUSHER_EXT_DOER_DATA`. Matching:
  - `User`: `doer.ID == actor_id`.
  - `Team`: `organization.IsUserInTeams(ctx, doer.ID, teamIDs)`; teams must belong to the ruleset's
    organization (org rulesets) or the repository owner org (repo rulesets of org repos).
  - `RepositoryRole` (`actor_id` = 1, "admin"): `ctx.Repo.Permission.IsAdmin()` (includes site admins).
  - `DeployKey`: `user_model.GetDeployKeyUserDeployKeyID(doer) == actor_id` and the deploy key's
    `RepoID == repo.ID` (covers SSH deploy keys and deploy tokens — both are `deploykey.DeployKey`
    rows, `KeyTypeSSH` / `KeyTypeToken`). Only allowed on repository rulesets.
  - `GiteaActions`: doer is `user_model.ActionsUserID`; task from `GetActionsUserTaskID` →
    `actions_model.GetTaskByID` → job → `ActionRun`. Matches only if `run.Event` is not a pull-request
    event (`pull_request`, `pull_request_target`, `pull_request_review*`), `!run.IsForkPullRequest`,
    `run.RepoID == repo.ID`, and `run.CommitSHA` is an ancestor of (or equal to) the head of at least
    one branch matched by the same ruleset's ref conditions (checked with `git merge-base
    --is-ancestor`, first against `run.Ref` if it is such a branch, then the other matched branches,
    capped at 50 branches). Tag-triggered release runs whose commit is on `main` therefore match.
- **Bypass is per ruleset** (edge case "bypassing one does not bypass the others").
- **Alternatives**: bypass mode `pull_request` (GitHub) — out of scope; Actions bypass for any run —
  rejected by spec assumption (feature-branch workflows could push to `main`).

## R7. Bypass requests (FR-019 – FR-024)

- **Decision**:
  - Created only for a failing evaluation of a ruleset with ≥ 1 existing reviewer team, by the user who
    pushed (real user, `doer.ID > 0`; Actions/deploy keys cannot request). Sources: blocked push page
    form, API, and push option `ruleset.bypass-reason=<text>` read from `opts.GitPushOptions`
    (already populated for pre-receive by `cmd/hook.go pushOptions()`).
  - A request stores covered rule types (the failing rules) and, for push protection, the finding
    fingerprints of the original push.
  - Expiry is computed, not swept: `ExpiresUnix` = created + 7 days while pending, decided + 24 h once
    approved. "Expired" = `status = pending AND expires_unix < now`. Decisions use a conditional
    `UPDATE … WHERE id = ? AND status = pending AND expires_unix >= now`, so the first decision wins
    and races are safe (backend guideline: guard read-then-write with conditional UPDATE).
  - Approval application at evaluation time: for a failing ruleset, look up approved, unexpired
    requests with the same requester, repo, ruleset and ref; the ruleset is *bypassed (request #N)* if
    every currently failing rule type is covered and, for push protection, every current finding
    fingerprint is in the request's set.
  - Reviewer eligibility: member of one of the ruleset's reviewer teams (teams still existing), not the
    requester. Deleted teams are ignored at check time (no cascade needed).
- **Alternatives**: a cron that flips pending→expired — unnecessary given computed expiry.

## R8. Notifications and email for requests (FR-020)

- **Decision**: Add notifier methods `RulesetBypassRequested(ctx, doer, req)` and
  `RulesetBypassDecided(ctx, doer, req)` to `services/notify/notifier.go` (+ `NullNotifier`, dispatch in
  `notify.go`). Implement in:
  - `services/uinotification`: new `activities_model.NotificationSourceRulesetBypassRequest` with a new
    `Notification.RulesetBypassRequestID` column; `HTMLURL`/`Link` point at the request page;
    `services/convert/notification.go` and `templates/user/notification/notification_div.tmpl` gain the
    new source (subject type `RulesetBypassRequest`).
  - `services/mailer`: `mail_ruleset.go` + `templates/mail/repo/ruleset_bypass_request.tmpl` and
    `ruleset_bypass_decision.tmpl` (with `.devtest.yml` previews), following `mail_repo.go`
    (per-language rendering, `IsMailable`, `setting.MailService == nil` guard).
- Recipients = members of the reviewer teams minus the requester; decision notification goes to the
  requester. Emails contain the redacted finding only (SC-008).
- **Alternatives**: reuse `NotificationSourceRepository` — rejected: no field to point at the request.

## R9. External checks (FR-025 – FR-031)

- **Decision**:
  - Outbound HTTP uses `modules/egress`: new `egress.NewRulesetCheckPolicy()` identical to
    `NewWebhookPolicy()` (webhook allow list `[webhook] ALLOWED_HOST_LIST`, `[security] EGRESS_MODE`,
    `WithLocalNeedsIPAllow`, webhook proxy). Dial-time IP checks block DNS rebinding; a
    `CheckRedirect` caps redirects at 5 and runs `policy.CheckHost` on each hop (needed for the proxy
    case where the dialer only sees the proxy). Save/Test also pre-check the URL with `CheckHost` to
    return "host not allowed by instance configuration" early.
  - Signing: body JSON, header `X-Gitea-Signature` = hex HMAC-SHA256 of the body with the shared secret,
    plus `X-Gitea-Event: ruleset_check` and `X-Gitea-Delivery` (UUID) — same scheme as
    `services/webhook/deliver.go addDefaultHeaders`.
  - Dispatch: a `rulesetNotifier` (embedding `NullNotifier`) handles `PushCommits` (branch pushes),
    `NewPullRequest` and `PullRequestSynchronized`, finds Active/Evaluate rulesets targeting the ref (PR:
    base branch) whose `required_status_checks` contain `ruleset/<name>`, and pushes
    `{checkID, repoID, sha, ref, prID}` to a unique queue `ruleset_external_check`
    (`queue.CreateUniqueQueue`, started in `routers/init.go`). The worker posts `pending` first, then
    calls the service with up to 3 retries (backoff 2 s, 4 s, 8 s) within the check timeout
    (`[rulesets] EXTERNAL_CHECK_TIMEOUT`, default 10 s, per-check override ≤ 60 s).
  - Result → commit status via `services/repository/commitstatus.CreateCommitStatus` with context
    `ruleset/<name>`, creator = new system user `RulesetCheckUserID = -6` ("gitea-rulesets") added to
    `models/user/user_system.go`. Non-2xx/unparsable → `failure`, description = first 1 KB of the body
    (commit status description column is TEXT; the checks panel shows it).
  - Reserved prefix (FR-030): `CreateCommitStatus` refuses contexts with prefix `ruleset/` unless the
    creator is the ruleset system user → API returns 422.
  - Shared secret stored with `modules/secret.EncryptSecret(setting.SecretKey, …)` (like Actions
    secrets), never serialized to API/UI; editing with an empty secret keeps the old one.
  - Names: `^[A-Za-z0-9._-]{1,50}$`, unique per owner+repo. A repository check name may not equal an
    organization check name of its owner (and vice versa), so `ruleset/<name>` is unambiguous.
- **Alternatives**: `NewSecurityPolicy` (`[security] ALLOWED_HOST_LIST`) — rejected: spec says "same
  allow list and egress mode as webhooks"; reusing the webhook delivery table/queue — rejected: webhook
  tasks are fire-and-forget payloads without result parsing.

## R10. Storage layout

- **Decision**: four new tables in one migration (`modelmigration/v29/v370.go`,
  `newMigration(370, "Add rulesets tables", v29.AddRulesetTables)`) plus one column on
  `notification`. Conditions, rules, bypass actors and per-rule details are JSON columns (`TEXT JSON`),
  like `ProtectedBranchConfig`. Rulesets are loaded per push with two indexed queries (org rulesets by
  `owner_id` with `repo_id = 0`; repo rulesets by `repo_id`), then matched in Go; the per-owner limit
  (75) bounds this to ≤ 150 rows. See [data-model.md](data-model.md).
- **Alternatives**: normalized target/rule/actor tables — rejected: never queried independently, and
  JSON keeps the rule schema evolvable without migrations.

## R11. Insights recording and retention (FR-032 – FR-035, SC-004)

- **Decision**: Evaluations are inserted synchronously in pre-receive (one insert per evaluated ruleset
  per ref, batched in one transaction), so they are visible immediately (SC-004) and exist even though
  the push is rejected. All evaluations of one hook call share a random `PushUUID`; the blocked push
  page is `/{owner}/{repo}/rules/blocked/{push_uuid}`. If the push later fails for a reason outside
  rulesets (e.g. ref out of date), the *pass* record remains — acceptable, it reflects the evaluation.
  Merge-box pre-checks (`CheckPullMergeable`) are **not** recorded; only the actual merge push is.
  Ref changes from hook-less paths (R2) are recorded too.
- Retention: cron task `delete_old_ruleset_evaluations` (`services/cron/tasks_extended.go`,
  `OlderThanConfig`, default `OLDER_THAN = 4320h` = 180 days, `@every 24h`), locale key
  `admin.dashboard.delete_old_ruleset_evaluations`. Bypass requests are kept (they are small and audit
  relevant).
- Visibility (FR-034): details are filtered at render/convert time — finding path/line/redacted value
  only for users with code write, the pusher, or a reviewer of that ruleset.

## R12. Settings and feature switch (FR-036)

- **Decision**: new `modules/setting/rulesets.go` section `[rulesets]` loaded with `MapTo` from
  `LoadSettings()`:
  `ENABLED = true`, `BUILTIN_SECRET_PATTERNS = true`, `EXTERNAL_CHECK_TIMEOUT = 10s`,
  `MAX_RULESETS_PER_OWNER = 75`, `EVALUATION_TIMEOUT = 30s`. Retention lives in
  `[cron.delete_old_ruleset_evaluations] OLDER_THAN`. Documented in `custom/conf/app.example.ini`
  (cheat-sheet companion PR in the docs repository per `docs/development.md`).
- When disabled: evaluator returns immediately, web/API routes are guarded by a
  `rulesetsEnabled` middleware (404), navbar entries hidden; data kept.
- "Per owner" means per ruleset owner: an organization (its org rulesets) or a repository (its repo
  rulesets).

## R13. Audit (FR-037)

- **Decision**: new action IDs in `models/audit/action.go` via `define(...)`:
  `repository:ruleset:add|update|remove`, `organization:ruleset:add|update|remove`,
  `repository:ruleset:bypass_request:approve|deny`, `repository:ruleset:external_check:add|update|remove`,
  `organization:ruleset:external_check:add|update|remove`, with `ScopedActions` presets in
  `services/audit/scoped.go` and calls from the ruleset service (so UI and API share them).

## R14. UI technology

- **Decision**: Go templates with Fomantic form styles, like `templates/repo/settings/protected_branch.tmpl`;
  a small TS feature module `web_src/js/features/repo-settings-ruleset.ts` adds/removes pattern,
  actor and custom-pattern rows (vanilla TS, `fetch-action` for submit/test connection). One shared
  editor template `templates/shared/ruleset/edit.tmpl` is used by repo and org settings. No Vue: the
  form is a plain list editor.
- Rule Insights: repo page `/{owner}/{repo}/activity/rules` (new entry in `templates/repo/navbar.tmpl`,
  readable by anyone who can read code); org page `/{org}/-/rules` (members only).

## R15. Testing approach

- **Unit**: `modules/secretscan` (patterns corpus, redaction, fingerprint, diff parser), ruleset
  condition matching and rule logic in `services/ruleset` with fixtures, bypass-request state transitions
  in `models/ruleset`, egress/redirect checks for external checks with `httptest`.
- **Integration** (`tests/integration/`): push rejection over HTTP for each rule, push protection
  output, bypass request flow, Actions-token bypass, signature rule (reuse `gpg_ssh_git_test.go`
  helpers), external check via `httptest` server with an allow-listed loopback, API CRUD + swagger.
- **E2E**: one Playwright test for creating an org ruleset and viewing inherited read-only state.
- **Migration**: `modelmigration/v29/v370_test.go`.

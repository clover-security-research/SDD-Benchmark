# Research: Rulesets & Push Protection

**Feature**: `001-rulesets-push-protection` | **Date**: 2026-12-12 | **Plan**: [plan.md](plan.md)

Each section records a decision, why it was made and what else was considered. Nobody was available for clarification, so decisions marked *(decided)* were made by the planner from the spec, the existing codebase and prior art. Code references are to this repository (`gitea.dev`).

## Prior art

### GitHub rulesets

- Repository and organization rulesets with enforcement `active` / `evaluate` / `disabled`. Conditions: `ref_name {include, exclude}` with `~DEFAULT_BRANCH` / `~ALL` and full ref patterns (`refs/heads/main`, `refs/tags/v*`). For organizations, also `repository_name {include, exclude}`.
- Rule types: `creation`, `update`, `deletion`, `non_fast_forward`, `required_signatures`, `pull_request {required_approving_review_count, dismiss_stale_reviews_on_push, …}`, `required_status_checks {required_status_checks: [{context}]}`, `required_linear_history`, and others.
- `bypass_actors: [{actor_id, actor_type: Team|Integration|OrganizationAdmin|RepositoryRole|DeployKey, bypass_mode: always|pull_request}]`.
- REST: `GET/POST /repos/{o}/{r}/rulesets`, `GET/PUT/DELETE /repos/{o}/{r}/rulesets/{id}`, `GET /repos/{o}/{r}/rules/branches/{branch}`, `GET /repos/{o}/{r}/rulesets/rule-suites[/{id}]` (Insights), plus the same under `/orgs/{org}/rulesets`.
- Delegated bypass for push protection: bypass requests with reviewers, approve or deny, and a time-limited window.
- Push protection runs over secret patterns, and the rejection output links to a page that allows a bypass request.

### GitLab

- Push rules (per project or group, instance default): "prevent pushing secret files", commit message regex, "reject unsigned commits", "reject commits not verified by committer email". Secret push protection (gitleaks-based patterns) scans only the added diff of pushed commits, skips large and binary blobs, and allows a `[skip secret push protection]` / `secret_push_protection.skip_all` push option that is audited.
- Protected branches are per project and group. There is no direct equivalent of evaluate mode.

### What we adopt

GitHub's data shape (conditions, typed rules, bypass actors, enforcement states, `rule-suites` naming) for API familiarity, as `docs/guidelines-backend.md` asks for GitHub API compatibility. We also adopt GitLab's approach of diff-only scanning of new commits that skips binary and large blobs. Deviations from GitHub are listed in [contracts/rest-api.md](contracts/rest-api.md).

## R1. Where rulesets are enforced

**Decision**: Enforce in the existing pre-receive hook (`routers/private/hook_pre_receive.go`), after the existing per-ref branch and tag protection checks. Add explicit service-level checks on the write paths that do not run the hook:

- branch delete (`services/repository/branch.go` `DeleteBranch` / `CanDeleteBranch`)
- branch rename (`RenameBranch`)
- tag create (`services/release/release.go` `createTag`)
- tag delete (`DeleteReleaseByID`)

PR mergeability (`services/pull/check.go` `CheckPullMergeable` → `services/pull/merge.go` `CheckPullBranchProtections`) also calls the ruleset engine so the merge box can explain why a merge is blocked. The hook still re-checks at merge time.

**Rationale**: Every git push, web-editor commit, contents-API commit, PR merge, rebase-update and branch-from-commit already goes through the hook with the pusher identity (`modules/repository/env.go`). Deletes, renames and tag operations through the web/API run `git` directly and would otherwise be unprotected.

**Alternatives considered**:
- Only the hook: leaves branch delete and tag create/delete via web/API unprotected, which violates FR-011.
- A separate update hook: more processes per push, and the pusher context would have to be duplicated.

## R2. Interaction with branch protection

**Decision**: Rulesets are evaluated in addition to, and independently from, `ProtectedBranch` / `ProtectedTag` (FR-005). A ref update must pass both. The existing protection check runs first. If it rejects the push, rulesets are not evaluated for that ref (the push fails anyway), so no Insights record is written for that ref. *(decided)*

**Rationale**: This is the cheapest ordering and keeps the existing behavior untouched. Insights records are about ruleset outcomes. A push rejected by branch protection is already reported to the user.

**Alternative**: Evaluate rulesets first. This would add cost to every push, including those already rejected, for no enforcement gain.

## R3. Ref and repository targeting

**Decision**:
- Ref conditions store full ref patterns (`refs/heads/release/*`, `refs/tags/v*`) plus the specials `~DEFAULT_BRANCH` (resolves to `refs/heads/<repo.DefaultBranch>` at evaluation time) and `~ALL` (every branch and tag), as in GitHub.
- Patterns use the in-house `modules/glob` with `/` as separator, matched case-sensitively. Exclude wins.
- Repository name conditions (organization rulesets only) use `modules/glob` without a separator, matched case-insensitively because repository names are case-insensitive.
- Rulesets apply only to `refs/heads/*` and `refs/tags/*`. Wiki pushes are already skipped by the hook (`cmd/hook.go`), and rulesets do not target wikis. `refs/for/*` (AGit) and `refs/pull/*` are not targeted. *(decided)*

**Rationale**: GitHub compatible, and the glob code is already used for protected branches and status contexts. `~DEFAULT_BRANCH` is resolved at evaluation time, so it follows renames (edge case).

**Alternative**: Separate "branch" and "tag" ruleset targets, as GitHub's `target` field does. This was rejected because story 5 needs one ruleset that targets both `main` and `v*` tags so that the Gitea Actions bypass can check that the triggering tag was targeted.

## R4. Storage shape

**Decision**: One `ruleset` table with JSON columns for conditions, rules, bypass actors and reviewer team IDs, following the precedent of `ProtectedBranch.Config` (`models/git/protected_branch.go`, migration 360). Separate tables for evaluations (Insights), bypass requests and external checks, which are queried, filtered and paginated. See [data-model.md](data-model.md).

**Rationale**: There are at most 75 rulesets per owner. They are always loaded whole for a repository and never queried by rule parameters, so JSON keeps the schema small and makes new rule types schema-free. Insights and requests need indexed filters (repo, ruleset, actor, outcome, ref, time).

**Alternative**: Normalized `ruleset_rule`, `ruleset_target` and `ruleset_bypass_actor` tables. That means more joins and migrations for no query that needs them.

## R5. Push protection scanner

**Decision**:
- New pure package `modules/secretscan`:
  - built-in pattern table: ID, display name, keyword prefilter, Go `regexp`
  - custom pattern compilation
  - line scanner
  - masking (type, length, first 4 characters)
- Scanning runs in the hook once per ref update, as a single streamed `git log -p -U0 --no-color --no-ext-diff --no-renames --raw --no-abbrev --diff-merges=dense-combined --format=<marker>%H <new> --not --all` with the quarantine env. Only `+` lines are scanned.
- Binary files are skipped using git's own `Binary files … differ` output, which respects `.gitattributes`.
- Blobs over 1 MB are skipped. Their sizes come from the `--raw` blob IDs through the existing `CatFileBatch` `QueryInfo`.
- Merge commits are scanned only for their combined (conflict-resolution) changes, because the commits they merge are scanned on their own.

**Rationale**:
- `--not --all` in pre-receive excludes everything reachable from existing refs. This implements "only commits not reachable from any existing ref" for both creations and updates.
- Per-commit diffs catch a secret that is added and then removed later in the same push (US2-3).
- RE2 runs in linear time, so neither repository admins' custom patterns nor attacker-controlled file content can cause ReDoS. The `regexp2` dependency already in `go.mod` is backtracking and is deliberately not used.
- Streaming bounds memory.

**Alternatives considered**:
- `services/gitdiff.ParsePatch`: builds full diff objects with highlighting limits. It is heavier, and its truncation limits could silently skip lines.
- `typesniffer` per blob: needs an extra blob read. Git already decides binary-ness.
- Vendoring gitleaks: a large dependency and a different regex engine. The spec asks for about 40 high-precision patterns, which is maintainable in-tree.

**Built-in patterns** *(decided)*:
- Ship about 40 high-precision patterns in the categories FR-016 names: AWS access key ID and secret access key (with key-name context), GCP API key and service-account private key, Azure storage key (with context), GitHub tokens (`ghp_`, `gho_`, `ghu_`, `ghs_`, `ghr_`, `github_pat_`), GitLab tokens (`glpat-`, `gldt-`, `glrt-`, …), Gitea deploy tokens (`gdt_`), npm (`npm_`), PyPI (`pypi-AgEIcHlwaS5vcmc…`), PEM/OpenSSH/PGP private key blocks, Slack tokens and webhooks, Stripe live keys.
- Gitea personal access tokens are 40 hex characters with no prefix (`models/auth/access_token.go`). Matching that alone would cause false blocks, so they are only matched with context (`GITEA_TOKEN=`, `gitea_token:`).
- Test fixtures build matching strings by concatenation so that the repository itself does not trip secret scanners.

**Limits** *(decided)*:
- At most 20 custom patterns per ruleset, each at most 512 characters, validated with `regexp.Compile` on save (edge case "invalid custom pattern").
- Lines longer than 64 * 1024 bytes are scanned only up to that length.
- If a ref update brings more than 10 000 new commits, rulesets with signature or push-protection rules reject it with "too many commits to evaluate". In Evaluate mode this records `evaluate-fail`. It never silently passes (edge case). The cap is a constant with a short comment, not a setting, because no realistic regular push reaches it.

## R6. Finding identity for approved bypasses

**Decision**:
- Each finding stores only its masked preview, type, file, line and commit, plus `fingerprint = HMAC-SHA256(key, patternID + "\x00" + value)`.
- The key is derived from `setting.SecretKey`, or the internal token when that is empty, using the existing `modules/secret` helpers.
- An approved request holds the fingerprints of the findings it approved. A later push is allowed for those findings regardless of commit, file or line (FR-027).
- Fingerprints are never exposed in the UI or API.

**Rationale**: Satisfies FR-019 / SC-009, since the value is never stored. Approval survives rebase and amend, and a different secret produces a different fingerprint (US3-4). Plain SHA-256 would be enough for high-entropy secrets. HMAC also protects low-entropy custom-pattern matches against offline guessing from a DB dump.

## R7. Signature rule and attribution

**Decision**:
- Add `services/asymkey.VerifyCommitSignatureForUsers(ctx, commit, candidates []*user_model.User) *CommitSignatureAttribution`. It verifies the signature directly against the candidates' keys, without the committer-email pre-checks (`checkKeyEmails`, the `canValidate` email gate):
  - GPG: `asymkey_model.HashAndVerifyWithSubKeysCommitVerification`
  - SSH: `verifyCommitSignBySSHPublicKey`
- If no candidate key verifies, it falls back to the instance signing key, `TrustedSSHKeys` and the git-global signing key, as the existing code does. These are reported as "instance key".
- Candidates are the pusher plus the accounts owning the commit's author email and committer email (`user_model.GetUserByEmail`). Only active, non-prohibited accounts count. A key counts only when `Verified` is true: proven ownership via the token signature (`gpg_key_verify.go`, `ssh_key_verify.go`).
- The hook verifies every new commit (same `--not --all` set as R5) and stores per commit `{sha, signer_user_id | instance, author, committer}` in the evaluation details.
- A signature that verifies only against a non-candidate account's key fails with reason *signed by an unrelated account* (US4-5). This check is a second lookup by key ID or fingerprint, run only on failure.

**Rationale**: Meets FR-014 and FR-015 and the spec's assumption on unverified keys. The existing `ParseCommitWithSignature` stays unchanged for the UI and branch protection.

**Alternative**: Relax `ParseCommitWithSignature` globally. That would change the commit UI's trust semantics and branch protection's `RequireSignedCommits` behavior, which is out of scope.

## R8. Pull request rule

**Decision**:
- *Require a pull request* rejects any hook update of a matching branch unless `opts.PullRequestID != 0` (the merge or rebase-update path through `FullPushingEnvironment`), and the PR's base branch is that ref.
- At merge (both in `CheckPullMergeable` and again in the hook), it requires at least N reviews of type Approve where:
  - the review is not dismissed;
  - `review.CommitID == pr head commit`, so stale approvals never count, regardless of the branch protection `DismissStaleApprovals` setting;
  - the reviewer is not the PR poster;
  - the reviewer currently has write access to the code unit (`access.GetUserRepoPermission`).
- Only the latest review per reviewer counts.

**Rationale**: Implements FR-012 exactly, without depending on `ProtectedBranch` whitelists or the `official` flag, which is computed from branch protection settings.

## R9. Required status checks

**Decision**:
- Rule parameters are a list of exact status contexts plus a list of external check names (each meaning the context `ruleset/<name>`). Exact match, as in GitHub's `required_status_checks.context`. *(decided)*
- PR merges add these contexts to `services/pull/commit_status.go` `EffectiveRequiredContexts`. Glob-quoted, they behave as exact matches in the existing `MergeRequiredContextsCommitStatus`, so pending, missing or failed contexts block.
- Direct pushes without a PR rule use `git_model.GetLatestCommitStatus(repo, newCommit)` and require all contexts to be `success` (edge case, GitHub behavior).
- Statuses from `workflow_dispatch` keep being excluded as they are today.

**Rationale**: Reuses the existing merge-gating path and its UI.

## R10. Bypass actors

**Decision**: Actors are matched in the hook and in merge checks from the doer rebuilt by `user_model.GetDoerPermissionUser`:

| Entry | Match |
|---|---|
| `user` | `doer.ID == actor.ID` |
| `team` (org rulesets and repo rulesets of org repos) | `organization.IsTeamMember(orgID, teamID, doer.ID)` |
| `repository_role: admin` | doer's permission on the repository is admin. This includes org owners and site admins. Site admins already have admin permission in Gitea. |
| `deploy_key` (repo rulesets only, since keys are per repository) | `GetDeployKeyUserDeployKeyID(doer) == actor.ID`. This covers SSH deploy keys and `gdt_` deploy tokens (same `deploy_key` table, `KeyType` SSH or Token). |
| `gitea_actions` | `GetActionsUserTaskID(doer)` → `GetTaskByID` → `LoadJob` → `LoadRun`. Requires all of: run belongs to this repository, `!run.IsForkPullRequest`, and `run.Ref` matches this ruleset's ref conditions (FR-022). |

**Rationale**: Uses the existing `ExtDoerData` mechanism (`models/user/user_extdata.go`), which already carries task and deploy-key identity into the hook. No new env vars.

## R11. Bypass requests

**Decision**:
- Requests are created from a failed evaluation (`evaluation_id`). The requester must be the evaluation's actor (FR-024), and the ruleset must have reviewers, or be in a personal repository, where admins review.
- Duplicate submissions for (requester, ruleset, ref) while one is pending return the existing request. This is serialized with `modules/globallock` on `ruleset_bypass:<ruleset>:<user>:<ref>`.
- Decisions use a conditional `UPDATE … WHERE id=? AND status=pending AND created_unix > now-7d AND requester_id <> decider`, so the first decision wins (FR-026) and expiry is race-free (`docs/guidelines-backend.md`: guard read-then-write with a conditional UPDATE).
- `expired` is derived on read (pending and older than 7 days) and persisted by the retention cron.
- An approved request stores `approved_rules` (the rule types that failed) and `approved_fingerprints`. It is valid for requester + ruleset + ref while `decided_unix + 24h > now`.
- Push option `ruleset.bypass-reason=<text>`: on a blocked push, the hook creates the request after recording the evaluation and adds its URL to the rejection output. Push options with `=` are preserved by `cmd/hook.go pushOptions()`.
- Reviewers:
  - Org rulesets: members of the reviewer teams, plus org owners (edge case: team deleted or emptied).
  - Repo rulesets of org repos: reviewer teams, plus repository admins.
  - Personal repos: repository admins (owner and admin collaborators).

## R12. Notifications and mail

**Decision**:
- Add `NotificationSourceRulesetBypassRequest` (= 5) and a column `ruleset_bypass_request_id` on `notification`. Wire it through `HTMLURL`/`Link`, `services/convert/notification.go`, the API subject type `RulesetBypassRequest` and the notification list template.
- Emails use a new `templates/mail/repo/ruleset_bypass_request.tmpl` and `ruleset_bypass_decision.tmpl`, with `.devtest.yml` samples, following `services/mailer/mail_repo.go` (group by language, `IsMailable`, `SendAsync`).
- The service calls these directly. A notifier-interface method isn't needed because no other notifier consumes them.

**Rationale**: Notifications need a target link. Reusing `IssueID` or `CommentID` would break existing joins. Adding one column to `notification` is a cheap `ADD COLUMN`.

**Alternative**: Mail only. This was rejected because FR-025 and FR-028 require in-app notifications.

## R13. External checks

**Decision**:
- HTTP client: `egress.NewSecurityPolicy("ruleset-external-check").NewHTTPTransport()` (`modules/egress/policies.go`).
  - Applies `[security] ALLOWED_HOST_LIST` and `EGRESS_MODE`, the instance proxy, and dial-time IP checks against DNS rebinding.
  - `CheckRedirect` stops after 5 redirects. Each hop is re-checked at dial time.
  - Saving and testing a check also run `policy.CheckHostIPs` so the admin gets an immediate "host is not allowed by the instance configuration" message (US7-4).
- Request: JSON body ([contracts/external-check-protocol.md](contracts/external-check-protocol.md)) with `X-Gitea-Signature-256: sha256=<HMAC-SHA256(secret, body)>`, the same scheme as webhooks.
- Secret: stored with `secret.EncryptSecret(setting.SecretKey, …)` and shown only once.
- Execution: a `modules/queue` work queue `ruleset_external_check`, so the hook and PR updates never wait on the network.
  - The worker posts status `pending`, then calls the service with timeout `[ruleset] EXTERNAL_CHECK_TIMEOUT` (default 10s).
  - On network errors or 5xx it retries up to 3 times with 1s/2s/4s backoff (FR-033).
  - Non-2xx or unparsable responses record `failure` with the first 1 KB as description (FR-035; descriptions are truncated to the column limit, and the full first 1 KB is kept in the Insights details).
- Triggers:
  - post-receive for updates of refs targeted by an Active or Evaluate ruleset that requires the check;
  - every PR open or head update (`notify` `NewPullRequest` and `PullRequestSynchronized`) whose base branch is targeted.
- Statuses are written as a new system user `RulesetUserID = -6` (`gitea-rulesets`), following `ActionsUserID` and `CliUserID`. This keeps statuses attributable and distinct from humans and Actions.
- A `pending` response stays pending until the next trigger, so services should answer synchronously. *(decided)*
- Timeout is instance-level only (the spec entity lists timeout). A per-check override is not needed for 1.27. *(decided)*

**Reserved context**: `services/repository/commitstatus.CreateCommitStatus`, the single choke point for the API, Actions and internal callers, refuses contexts with the case-insensitive prefix `ruleset/` unless the call carries an internal option set only by the ruleset service. The API returns 422 (FR-036).

## R14. Rule Insights

**Decision**:
- One `ruleset_evaluation` row per (ref update or merge, ruleset), written synchronously in the hook in one batch insert per hook call. Synchronous writes give the git output a stable blocked-push URL and satisfy SC-006.
- Details are JSON. Evaluate-mode failures are recorded as `evaluate-fail` and never block.
- Disabled rulesets write nothing.
- A pre-receive "pass" record is written even if a later hook stage or the client aborts. Insights records evaluations, not ref updates. *(decided)*
- Org view: filtered by `repo_id IN (repos the viewer can read)` using `repo_model.AccessibleRepositoryCondition(viewer, unit.TypeCode)`.
- Retention: a cron task `cleanup_ruleset_insights` (`OlderThanConfig`, enabled, `@every 24h`, `OLDER_THAN = 4320h`, which is 180 days) deletes evaluations and decided or expired requests older than the cutoff. Its `[cron.cleanup_ruleset_insights] OLDER_THAN` is the operator setting for FR-042. *(decided: reuse the cron config instead of adding a duplicate `[ruleset]` key)*
- Visibility: anyone with Code read access sees Insights, the evaluation detail (blocked push page) and the rulesets that apply (FR-009, FR-039). Findings are masked (R6).

## R15. Settings, feature toggle and limits

**Decision**: New `[ruleset]` section in `modules/setting/ruleset.go`, using struct tags with `MapTo` like `actions.go`, loaded in `loadCommonSettingsFrom` because the hook command reads it too:

| Key | Default |
|---|---|
| `ENABLED` | `true` |
| `BUILTIN_SECRET_PATTERNS` | `true` |
| `EXTERNAL_CHECK_TIMEOUT` | `10s` |
| `MAX_RULESETS_PER_OWNER` | `75` |

- When disabled: no evaluation, the web and API routes return 404 through a `rulesetsEnabled` middleware, and data is kept.
- Document the keys in `custom/conf/app.example.ini`, with the required companion docs PR (`docs/development.md`).

## R16. Audit and metrics

**Audit**: new `models/audit/action.go` definitions recorded with `services/audit.Record` / `RecordScoped`:

- `organization:ruleset:add|update|remove` and `repository:ruleset:add|update|remove`. Metadata includes name, and old and new enforcement.
- `repository:ruleset:bypassrequest:approve|deny`
- `repository:externalcheck:add|remove`

**Metrics**: there is no live-counter precedent. The existing collector (`modules/metrics/collector.go`) only emits DB-derived gauges. FR-045 needs counters and latency, so add `modules/metrics/ruleset.go` with:

- `prometheus.NewCounterVec`:
  - `gitea_ruleset_evaluations_total{outcome}`
  - `gitea_ruleset_push_protection_blocks_total{secret_type}`
  - `gitea_ruleset_bypass_requests_total{status}`
- `NewHistogram`: `gitea_ruleset_bypass_decision_seconds`
- `NewHistogramVec`: `gitea_ruleset_external_check_duration_seconds{result}`

They are registered next to `prometheus.MustRegister(metrics.NewCollector())` in `routers/web/web.go` under `setting.Metrics.Enabled`. The hook handler runs in the web process (`routers/private`), so the counters are in-process.

## R17. Web UI technology

**Decision**: Server-rendered Go templates with Fomantic forms, like `templates/repo/settings/protected_branch.tmpl`.

- Pattern and check lists are textareas with one entry per line.
- Bypass actors and reviewer teams use the existing user and team search dropdowns.
- A small `web_src/js/features/ruleset-editor.ts` shows and hides rule parameter blocks.
- Insights lists use the existing paginated list and filter-bar styles.
- No Vue component. The pages are forms and tables (`docs/guidelines-frontend.md`: Go templates for simple pages).

## R18. Testing approach

**Decision** (`docs/testing.md`, AGENTS.md "fewest, fastest tests"):

**Unit tests**:
- `modules/secretscan`: every built-in pattern, with positive and negative cases built by concatenation, masking, and custom pattern validation.
- `models/ruleset`: condition matching, including `~DEFAULT_BRANCH`, `~ALL`, exclude-wins and repo name case.
- `services/ruleset`:
  - rule evaluation on fixtures
  - bypass actor matching
  - approved-request filtering
  - request state machine, including concurrent decisions
- `services/asymkey`: signature attribution with fixture keys.
- `modelmigration/v29/v370_test.go`.

**Integration tests**:
- `tests/integration/ruleset_test.go`: one push-based test per user story path (direct push rejection with message, force push, delete via API, secret block with output, bypass request, approve and re-push after rebase, signature by pusher key, Actions bypass with tag-triggered task fixture).
- `tests/integration/api_ruleset_test.go`: CRUD, permissions, reserved status context.
- An external check against an `httptest` server allowed through `ALLOWED_HOST_LIST=loopback`.

**E2E**: one Playwright test for the ruleset editor save and the blocked-push page "Request bypass" flow.

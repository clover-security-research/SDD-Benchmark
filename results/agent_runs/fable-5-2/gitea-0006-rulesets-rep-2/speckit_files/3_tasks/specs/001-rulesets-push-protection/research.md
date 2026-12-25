# Research: Rulesets & Push Protection

Phase 0 output for [plan.md](plan.md). No `NEEDS CLARIFICATION` item remains in the Technical Context. Nobody was available to answer questions, so every choice below was made here; those that a product owner should confirm are collected in [the last section](#decisions-that-need-confirmation).

## Verified facts about the codebase

Checked by reading the code in this checkout.

| Fact | Where |
|---|---|
| Module path is `gitea.dev`; Go 1.27 | `go.mod` |
| Migrations for the current development version go to `modelmigration/v29`; last ID is 369. Gitea 1.27.0 and 28.0.0 are already cut in `migrations.go`, so the PRD's "target release 1.27" cannot be met from this branch | `modelmigration/migrations.go` |
| Pushes, web editor, API file changes, branch creation, `UpdateBranch`, merges, update-by-rebase and merge-upstream push with hook environment and reach the pre-receive handler | `modules/repository/env.go`, `services/pull/merge.go`, `services/repository/branch.go`, `routers/web/repo/editor_util.go`, `services/repository/files/temp_repo.go` |
| Branch delete, branch rename, and tag create/delete through releases change refs **without** hooks and check protection in the service | `services/repository/branch.go` (`DeleteBranch`, `RenameBranch`), `services/release/release.go` (`createTag`, `DeleteReleaseByID`) |
| The pre-receive handler stops at the first rejected ref and returns early on allowed branch-protection paths | `routers/private/hook_pre_receive.go` |
| The pull request ID of a merge reaches the hook through `GITEA_PR_ID`; SSH sets it to 0, HTTP does not set it | `cmd/serv.go`, `routers/web/repo/githttp.go`, `cmd/hook.go` |
| The pusher's identity for deploy keys/tokens and Actions tasks is carried in `ExtDoerData` (`deploy-key:<id>`, `gitea-actions:<task id>`). Deploy tokens are rows of the deploy key table with a token key type | `models/user/user_extdata.go`, `models/user/user_system.go`, `models/deploykey/deploykey_token.go` |
| Action runs record the repository and commit their workflow content came from, the trigger user, the event and fork-PR state | `models/actions/run.go` (`WorkflowRepoID`, `WorkflowCommitSHA`, `TriggerUserID`, `Event`, `IsForkPullRequest`) |
| Outbound requests of webhooks go through an egress policy enforced at dial time, with allow list, lax/strict mode and "local needs IP allow"; rejections wrap `policy.ErrDenied` | `modules/egress/policies.go`, `modules/egress/policy/policy.go`, `services/webhook/deliver.go` |
| Commit verification already separates `SigningUser` from `CommittingUser`. GPG keys are found by key ID across the instance when the key has an activated email; SSH signatures are only tried against the committer's own verified keys. Neither path checks key expiry or the owner's account state | `services/asymkey/commit.go`, `models/asymkey/gpg_key_commit_verification.go` |
| Official approvals are counted against a branch protection rule; without a rule, reviewers with write access are official | `models/issues/review.go`, `models/issues/pull.go` |
| Required status contexts for a pull request are assembled in one function | `services/pull/commit_status.go` (`EffectiveRequiredContexts`) |
| All commit status creation goes through one service function | `services/repository/commitstatus/commitstatus.go` (`CreateCommitStatus`) |
| Audit actions are declared with `define(...)`; repo/org variants are selected with `ScopedActions` and `RecordScoped` | `models/audit/action.go`, `services/audit/scoped.go` |
| UI notifications are bound to an issue, commit or repository; there is no generic subject | `models/activities/notification.go` |
| Secrets at rest use `secret.EncryptSecret(setting.SecretKey, …)` | `modules/secret/secret.go`, `models/webhook/webhook.go` |
| Metrics are a Prometheus collector of database counts; no counters or histograms exist yet | `modules/metrics/collector.go`, `routers/web/web.go` |
| Teams have a visibility that decides who may see them | `models/organization/team_list.go` (`VisibleTeamVisibilitiesFor`) |
| No ruleset or secret scanning code exists | repository-wide search |

## Prior art

From knowledge of the public GitHub and GitLab documentation; not re-fetched during this step.

- **GitHub repository rulesets**: organization and repository rulesets layered with branch protection; `enforcement` of `active`/`evaluate`/`disabled`; `target` `branch` or `tag`; conditions `ref_name` and `repository_name` with `include`/`exclude` and the tokens `~DEFAULT_BRANCH` and `~ALL`; `bypass_actors`; rules such as `deletion`, `creation`, `non_fast_forward`, `pull_request`, `required_status_checks`, `required_signatures`; "rule suites" as the Insights API; delegated bypass with reviewer teams and bypass requests. Push protection blocks pushes with detected secrets and offers a bypass.
- **GitLab**: push rules and secret push protection (skippable by push option), external status checks (HMAC-signed requests to an external service gating merges), branch rules.

The design adopts GitHub's vocabulary and API shape where Gitea's API guideline asks for it, and GitLab's external status checks as the model for external checks.

## Decisions

### D1. Package layout

- **Decision**: `models/ruleset`, `modules/secretscan`, `services/ruleset`; handlers in existing router trees; shared web handlers/templates for repo and org.
- **Rationale**: Matches the layering in `docs/guidelines-backend.md`. The scanner has no database or git dependency and is unit-testable in isolation.
- **Alternatives considered**: Extending `models/git/protected_branch.go` — rejected, organization scope, bypass and Insights do not fit a per-repository rule table, and branch protection must keep working unchanged.

### D2. Storage of ruleset contents

- **Decision**: One `ruleset` row per ruleset; targets, rules, bypass actors and reviewer team IDs are JSON columns holding typed structs.
- **Rationale**: Rulesets are loaded whole, are few (75 per owner), and are matched in memory by glob. Branch protection recently moved its settings to JSON the same way (migration 360). Dangling user/team IDs simply match nobody.
- **Alternatives considered**: Normalized tables per rule and actor — more queries per push and more migration surface, no query needs them.

### D3. Targeting

- **Decision**: A ruleset has a `target` of `branch` or `tag`. Ref patterns and repository-name patterns are include/exclude lists of globs compiled with `modules/glob` (`/` separator for refs), plus the tokens `~DEFAULT_BRANCH` and `~ALL`. Repository names match case-insensitively. An organization ruleset applies to a repository when its owner is the organization, a repository pattern includes it and none excludes it.
- **Rationale**: Same model as GitHub, and the same glob engine branch protection uses.
- **Alternatives considered**: Selecting repositories by ID list — out of scope for the spec.

### D4. Where evaluation runs

- **Decision**: One service entry point called from the pre-receive handler and from the four services that change refs without hooks (table in plan.md). Order: access control → branch/tag protection → rulesets.
- **Rationale**: Covers every path in FR-008 with the least duplication; keeps branch protection behavior byte-for-byte.
- **Alternatives considered**: A git `update` hook for per-ref results — a new internal endpoint and one round trip per ref for no functional gain given D5.

### D5. Multi-ref pushes

- **Decision**: All refs of a push are evaluated and every violation is reported, then the whole push is rejected if any ref of it is rejected. Evaluations are recorded for every ref; the refs that passed are recorded as *pass*.
- **Rationale**: This is how the pre-receive hook works in git and how branch protection behaves today. The spec's "rejected refs do not move" holds.
- **Alternatives considered**: Letting the accepted refs of a mixed push move (update hook). Not required by the spec's wording; see confirmation list.

### D6. Commit range for commit-level rules

- **Decision**: For an updated ref, the commits in `old..new`. For a created ref, the commits not reachable from any existing ref (`new --not --all`), as the spec's edge case states and as branch protection's signature check does. Merge commits are scanned for the lines the merge itself introduces.
- **Rationale**: Follows the spec. Merges into a covered branch are updates, so everything a pull request brings in is checked at merge.
- **Known gap**: Commits first pushed to an uncovered branch are not checked when a *new* covered ref is created on top of them. *Restrict creations* closes this for rulesets that enable it. Listed for confirmation.

### D7. Rule semantics

| Rule | Decision |
|---|---|
| Restrict deletions / creations | Reject when new/old commit is the empty object ID. Rename = deletion of the old name and creation of the new one |
| Block force pushes | Reject when `old` has commits not in `new` (same `rev-list` test as branch protection) |
| Require a pull request | Accept only a change that is a merge of a pull request whose base repository and base branch are this ref, with at least N approvals. Approvals counted: latest review per reviewer is an approval, not dismissed, not stale, reviewer has write access to code, reviewer is not the pull request author |
| Require status checks | At merge and in the pull request's merge box: every named context is `success` on the head commit, and every selected external check has a successful run record for that commit |
| Require verified signatures | D9 |
| Push protection | D8 |

- **Rationale for approvals**: The existing "official" flag is computed against branch protection and may be absent or allow-listed differently; computing from reviews keeps rulesets independent of branch protection (FR-004).

### D8. Secret scanning

- **Decision**: `modules/secretscan` holds the 40 built-in patterns (ID, display name, RE2 expression, optional keyword prefilter) and the scanner. `services/ruleset/scan.go` streams the added lines of new commits from git (with the quarantine environment) into it. Skipped: binary files, files over 1 MB, the part of a line beyond 64 KiB. Per-push time budget from settings; when exceeded the result is "scan incomplete", which rejects in Active and is recorded in Evaluate.
- **Custom patterns**: At most 20 per ruleset, 512 bytes each; must compile as RE2, must not match the empty string, and must not match a small fixed corpus of ordinary source lines ("too broad"). Go's `regexp` guarantees linear time, which is what makes the bound hold (FR-016).
- **Masked preview**: At most the first 4 and last 2 characters, never more than a quarter of the value, the rest replaced by a fixed-length mask so the length is not revealed. Private key blocks show the block type only.
- **Fingerprint**: HMAC-SHA256 over pattern ID, file path and secret value, keyed by a key derived from `SECRET_KEY`. Identifies the same finding across rebases (FR-027) without storing it; never exposed.
- **Rationale**: No dependency; deterministic bounds; nothing reversible stored.
- **Alternatives considered**: Embedding an external scanner (gitleaks/trufflehog as library or binary) — new dependency and licence review, unbounded rule sets, harder to bound. Plain SHA-256 fingerprints — short or structured secrets could be brute-forced from a database dump.

### D9. Verified signatures

- **Decision**: A new function in `services/asymkey` verifies a commit for rulesets: (1) the instance signing key and configured trusted keys, as today; (2) any GPG or SSH key registered on the instance whose signature verifies, provided the key's ownership is proven (the key is marked verified, or for GPG has an activated email of its owner), the key is not expired, and its owner is active and allowed to log in. The result's signer is the key owner. With *Signer must be the named committer*, the commit's committer email must be an activated email or the no-reply address of the signer; instance-key commits always pass.
- **Display**: Where the signer differs from the named committer, the badge reads "Signed by A" using the existing signer/committer distinction; it is never rendered as verified for the committer. Rule Insights stores the signer per commit (capped at 100 commits per evaluation, with a truncation marker).
- **Rationale**: Matching by key removes the email false blocks (G3). Requiring proven ownership prevents an account from registering someone else's public key and having that person's commits recorded as signed by it.
- **Alternatives considered**: Accepting any registered key regardless of proof — rejected for the reason above.

### D10. Bypass actors

- **Decision**: Entry types `user`, `team` (organization rulesets), `repo_admin`, `deploy_key` (covers deploy keys and deploy tokens, which share a table), `actions`. Resolved from the pusher identity the hook already has. Bypass is evaluated per ruleset after the rules ran, so Insights records which rules would have failed.
- **Actions**: Bypass only if the task belongs to this repository, the run's workflow repository is this repository, the run's event is not a pull request event and it is not a fork pull request run, and the workflow commit is an ancestor of (or equal to) the pre-push tip of a branch covered by the ruleset. For tag rulesets, which cover no branch, the default branch is used. Insights records workflow file and trigger user.
- **Rationale**: Implements FR-023 with data the run already stores.
- **Alternatives considered**: Requiring the run's ref itself to be a covered branch — would break tag-triggered release workflows (User Story 5).

### D11. Bypass requests

- **Decision**: A request belongs to one rejected evaluation (repository, ruleset, requester, ref, blocking rule types, finding fingerprints). Creation from the blocked push page, the API, or the push option `ruleset.bypass-request=<reason>`. A repeat of the same rejection finds the open request by a dedup hash under a `globallock`, so no duplicate and no second notification. Pending requests expire after 7 days (computed from creation time; the cleanup task also flips the stored status). Approval is valid 24 hours.
- **Exemption**: At evaluation, an approved, unexpired request of the pusher for this ruleset and ref exempts only the rule types it names. For push protection, only findings whose fingerprint is in the request are exempt, and the request stays usable until it expires. For other rules, the request is consumed by the first accepted push (conditional update at the end of the pre-receive handler, when the whole push is accepted).
- **Reviewers**: Active members of the ruleset's reviewer teams who can read the repository's code, evaluated at decision and at view time. Not the requester. Only for organization-owned repositories.
- **Rationale**: Direct translation of FR-024 to FR-028.

### D12. Notifications and mail

- **Decision**: A new notification source for bypass requests with a new nullable column on `notification`, and two mail templates (request to reviewers, decision to requester). Mails to reviewers carry repository, branch, rule, secret type, file, line and reason; never the preview or value.
- **Rationale**: The existing notification row cannot point at anything but an issue, commit or repository.
- **Alternatives considered**: Reusing the repository source — the notification could not link to the request. Reusing `comment_id` to hold the request ID — a hack that existing queries would misread.

### D13. External checks

- **Decision**: Checks are defined per repository or per organization. On a push to a targeted ref and on pull request head updates, a `notify.Notifier` enqueues one run per required check into a unique queue; a worker posts the JSON payload with an HMAC-SHA256 signature header (same scheme as webhooks), waits up to the timeout, retries 3 times, and stores the result as a run record and as commit status `ruleset/<name>`. Contract in [contracts/external-check.md](contracts/external-check.md).
- **Egress**: `egress.NewExternalCheckPolicy()` built from the same settings and proxy selection as the webhook policy; its transport enforces the policy on every dial, including redirect hops. `CheckRedirect` stops after 5 hops and on non-http(s) schemes. `CheckHostIPs` is called on save and test for an immediate, readable error.
- **Gate**: The requirement is satisfied by the run record, not by the status row; see plan.md.
- **Rationale**: Reuses the vetted SSRF protection instead of writing a second one.
- **Alternatives considered**: Implementing external checks as a webhook type — webhooks are fire-and-forget and their responses do not gate anything.

### D14. Protecting organization rulesets from repository admins

- **Decision**: `ChangeRepositoryName` and the default-branch change compute the Active organization rulesets covering the repository (for the default branch: covering it through `~DEFAULT_BRANCH`) before and after the change; if any is lost and the doer is not an owner of the organization (or a site admin), the change is refused naming the ruleset. Transfers are not restricted, as the spec states.
- **Rationale**: FR-006.

### D15. Rule Insights

- **Decision**: `ruleset_evaluation` rows with a JSON details column and a separate `ruleset_finding` table. Repository view for code readers, organization view for members with the accessible-repository condition in the query. Filters: ruleset, actor, outcome, branch. Retention by a cron task.
- **Rationale**: A separate findings table lets restricted columns be left unloaded for unauthorized viewers.

### D16. Settings, feature switch, limits

- **Decision**: New `[rulesets]` section, enabled by default; see [contracts/settings.md](contracts/settings.md). When disabled, evaluation returns immediately, routes answer 404 and navigation entries are hidden; data stays.
- **Rationale**: FR-040; with no ruleset defined, enabled-by-default changes nothing after upgrade.

### D17. Audit and metrics

- **Decision**: Audit actions for ruleset add/update/remove, bypass request approve/deny and external check add/update/remove, in repository and organization variants via `ScopedActions`. Metrics as Prometheus counters and histograms registered by `services/ruleset` when metrics are enabled: evaluations by outcome, push-protection blocks by pattern ID (custom patterns share one label), bypass requests by status, time to decision, external check latency and failures. No repository or user labels.
- **Rationale**: FR-041, FR-042. Event counts cannot be derived from table counts once retention deletes rows.

### D18. API shape

- **Decision**: GitHub's paths and field names where they exist (`/repos/{owner}/{repo}/rulesets`, `/orgs/{org}/rulesets`, `rule-suites`, `enforcement`, `conditions`, `bypass_actors`, `rules[].type`). Edits use `PATCH` with optional fields, as Gitea's API guideline requires, where GitHub uses `PUT`.
- **Rationale**: `docs/guidelines-backend.md`.

### D19. Frontend

- **Decision**: Go templates with `fetch-action` forms; one TypeScript feature module for adding/removing pattern and actor rows; existing user/team dropdown templates.
- **Rationale**: The pages are forms and tables; the frontend guide reserves Vue for complex interactive pages.

### D20. Tests

- **Decision**: Unit tests for scanner, pattern validation, masking, fingerprint, targeting, bypass scoping, signature verification; one integration test file for push behavior and one for API permissions, each scenario kept short; one e2e test for the settings form and blocked push page; one migration test.
- **Rationale**: `docs/testing.md`.

## Decisions that need confirmation

Taken here because nobody was available. None blocks implementation; each changes behavior a product owner may care about.

1. **Target release.** The PRD names Gitea 1.27; this branch develops the version after 28.0.0. The migration lands in `modelmigration/v29`.
2. **Mixed pushes are rejected as a whole** (D5), as branch protection does today.
3. **New covered refs created on top of commits already in the repository are not scanned or signature-checked** (D6), per the spec's edge case. Mitigation is *Restrict creations*. The alternative, checking everything not reachable from refs the same ruleset already covers, is safer but can make the first `release/*` branch of a large repository hit the scan budget.
4. **Key-based signature matching requires proven key ownership** (D9), which is slightly narrower than "any registered key".
5. **Approvals for *Require a pull request*** exclude the author, stale and dismissed reviews, and reviewers without write access (D7).
6. **Gitea Actions bypass on tag rulesets** is tied to the default branch (D10).
7. **Pull mirrors** are not evaluated (spec). An admin of a pull-mirror repository can therefore change what its refs point to by changing the mirror source; organization owners should exclude or accept such repositories.
8. **An approved request for a non-secret rule is consumed when Gitea accepts the push**, even if git fails to complete it afterwards (D11); the contributor would need a new request.
9. **External check response format** (D13, contract) is defined here; the spec only fixes `success` versus everything else.
10. **API edits use PATCH** where GitHub uses PUT (D18).

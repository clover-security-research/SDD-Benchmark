# Research: Rulesets & Push Protection

**Feature**: `001-rulesets-push-protection` | **Date**: 2026-12-24

Nobody was available to answer questions during planning. Every item below is a decision taken for the plan; the ones marked **Needs review** change or narrow something the specification says and should be confirmed by the PM and engineering lead.

Code references are to the checkout at commit `23836eb610`.

## Decisions needing review

| # | Decision | Where |
|---|----------|-------|
| N1 | Gitea Actions bypass is narrower than FR-020: the workflow commit must be in the default branch or in the branch being pushed to, not in "any branch the ruleset targets". | R6 |
| N2 | A repository external check whose name collides with an organization check gets a different status context; enforcement goes by check ID, not by context. | R10 |
| N3 | Bypass request and reviewer pages live outside the repository routes, because a reviewer may have no access to the repository. | R8 |
| N4 | Ruleset update uses `PATCH`, GitHub uses `PUT`. | R13 |
| N5 | A ruleset targets either branches or tags, not both (as on GitHub). | R2 |
| N6 | *Require a pull request* does not block creating a branch at a commit the repository already has; *Restrict creations* does. | R5 |
| N7 | A pending bypass request can only be decided for the rejection the reviewer was shown; a resubmission in between refuses the decision. | R8 |
| N8 | External checks answer synchronously with `success` or `failure` only; there is no callback and no service-supplied description. | R10 |
| N9 | Rulesets are not evaluated for wiki repositories. | R4 |

## R1. Constitution and project rules

- **Decision**: `.specify/memory/constitution.md` is the unfilled template, so the gates in plan.md come from `AGENTS.md` and `docs/guidelines-backend.md`, `docs/guidelines-frontend.md`, `docs/testing.md`, `docs/development.md`.
- **Rationale**: These are the rules reviewers of this repository enforce.
- **Alternatives considered**: Filling in the constitution here; that is a separate Spec Kit step.

## R2. Prior art

- **GitHub rulesets** (REST docs `repos/rules`, `repos/rule-suites`, checked 2026-12-24): rulesets have `name`, `target` (`branch`, `tag`, `push`), `enforcement` (`disabled`, `active`, `evaluate`), `bypass_actors` (`actor_type` of `RepositoryRole`, `Team`, `Integration`, `OrganizationAdmin`, `DeployKey`, `User`), `conditions.ref_name.include/exclude` with `~DEFAULT_BRANCH` and `~ALL`, organization-level `conditions.repository_name`, and `rules` with `type` values `creation`, `deletion`, `non_fast_forward`, `required_signatures`, `pull_request`, `required_status_checks`. Evaluations are "rule suites" with result `pass`, `fail`, `bypass`. Delegated bypass requests expire after 7 days.
- **GitLab external status checks** (API docs `status_checks`): a named check with `external_url` and optional `shared_secret` (HMAC); the service is called on merge request changes and reports back through an API call.
- **Decision**: Reuse GitHub's ruleset JSON shape, rule type names, special ref values and endpoint paths wherever the feature overlaps, as `docs/guidelines-backend.md` asks. One ruleset targets branches or tags (**N5**). Add what GitHub does not have as new fields and types: `push_protection` rule, `evaluate-fail` outcome, `GiteaActions` and `DeployKey`-by-ID actors, external checks.
- **Alternatives considered**: A ruleset targeting both ref kinds at once: rules like *Require a pull request* have no meaning for tags, so the form and validation would need per-rule exceptions.

## R3. Storage

- **Decision**: Seven new tables in a new package `models/ruleset`, created by one migration `modelmigration/v29/v370.go` (latest registered migration is 369). Rules, ref patterns and repository patterns are JSON columns on the ruleset, as `ProtectedBranch` stores its whitelists; bypass actors and reviewer teams are rows so they can be removed when a user, team or deploy key is deleted. See data-model.md.
- **Rationale**: Rules are always read and written with their ruleset and are capped at 75 rulesets per owner, so there is nothing to query inside them. Evaluations, findings, requests and check runs are queried and filtered, so they are tables.
- **Alternatives considered**: Extending `protected_branch`: it is per repository, has first-match semantics and no organization scope, and the specification keeps branch protection unchanged.

## R4. Where push evaluation happens

- **Finding**: `routers/private/hook_pre_receive.go` `HookPreReceive` is called by `gitea hook pre-receive` for git over SSH and HTTP, and for every internal push that goes through `git.PushManaged` / `git.PushFromLocal` (web editor, file API, branch create and update, restore branch, merge upstream, pull request merge). The pusher arrives as `ctx.Doer` with `ExtDoerData` identifying an access token, a deploy key or deploy token (`DeployKeyUserID` + key ID) or an Actions task (`ActionsUserID` + task ID). The quarantine environment makes the incoming objects readable.
- **Decision**: Evaluate rulesets in `HookPreReceive` for each branch and tag ref after the existing permission and branch-protection checks pass, through a new service `services/ruleset`. Results for the batch are written when the batch is decided: failures immediately, passes and bypasses once no ref in the batch was rejected. Wiki pushes are skipped (**N9**), as the hook command already drops wiki refs.
- **Rationale**: One place sees every transport, the real credential and the unreleased objects. Branch protection stays first so its behaviour and messages do not change.
- **Alternatives considered**: A notifier after the push: too late to reject. Evaluating before branch protection: would change which message users of branch protection see today.

## R5. Ref changes that do not pass the hook

- **Finding** (verified in code, specification decision 9):

  | Path | Code | Hook today |
  |------|------|-----------|
  | Branch delete from web, API, and after merge | `services/repository/branch.go` `DeleteBranch` → `git.DeleteBranch` | no |
  | Branch rename from web and API | `services/repository/branch.go` `RenameBranch` → `git.RenameBranch` | no |
  | Tag create from web, API and release publish | `services/release/release.go` `createTag` → `gitRepo.CreateTag` / `CreateAnnotatedTag` | no |
  | Tag delete with or without release | `services/release/release.go` `DeleteReleaseByID` → `git tag -d` | no |
  | Pull mirror sync | `services/mirror` fetch | no, and exempt by specification |

- **Decision**: Each of the four service functions calls the same evaluator, `ruleset_service.EvaluateRefChange`, before touching the ref, with the same doer, old and new commit a push would carry. Rename is evaluated as deletion of the old name plus creation of the new one. A unit test lists the ref-writing functions and fails when a new one appears without the call.
- **Rationale**: Smallest change that gives identical results. All callers of these four functions (web, API, auto-delete after merge) are covered at once.
- **Alternatives considered**: Routing these operations through `git push` so the hook covers them: changes post-receive side effects and feeds for existing users.
- **Decision** (**N6**): *Require a pull request* rejects a branch update or creation that brings commits the repository does not have yet, unless it is the merge of a qualifying pull request. Creating a branch at an existing commit is governed by *Restrict creations*.
- **Decision**: A merge is recognised by `HookOptions.PullRequestID`, which only server-side code sets. The evaluator additionally requires that the pull request's base repository and base branch are the ref being updated, because `services/pull/update_rebase.go` pushes the head branch with the same ID.

## R6. Bypass actor matching

- **Decision**: Actor kinds and how they match the doer of a change:

  | Kind | Matches when |
  |------|--------------|
  | `User` | doer ID equals the entry and the doer is a real user |
  | `Team` | doer is a member of the team; the team belongs to the organization that owns the ruleset or repository |
  | `RepositoryRole` (admin) | doer's permission on the repository is admin |
  | `DeployKey` | doer is the deploy key user and its key ID equals the entry (`deploy_key.id` covers SSH keys and `gdt_` tokens) |
  | `GiteaActions` | see below |

  Matching happens at evaluation time, so removing a member or key ends the bypass at once; a recreated deploy key has a new ID and does not match.
- **Decision** (**N1**): The Gitea Actions entry matches when the doer is the Actions user, the task's run has `WorkflowRepoID` equal to the repository, `IsForkPullRequest` false, and `WorkflowCommitSHA` is contained in the default branch or in the branch being updated as it was before the push.
- **Rationale**: FR-020 allows "a branch the ruleset targets". With a ruleset targeting `~ALL`, a branch a contributor just created is targeted, so a workflow added there could push anything to `main` under the bypass, which is the route specification decision 6 set out to close. Release workflows on `main` or on the release branch they push to keep working (SC-011).
- **Alternatives considered**: FR-020 as written: unsafe for `~ALL` and wide patterns. Default branch only: breaks workflows kept on long-lived release branches.

## R7. Verified signatures rule

- **Finding**: `asymkey_service.ParseCommitWithSignature` starts from the committer email, looks up that account's keys, and for OpenPGP keys that are not ownership-verified requires the committer email to be listed on the key. That is the source of the false blocks, and the result does not say reliably who signed.
- **Decision**: A new function in `services/asymkey` used only by the ruleset rule works from the signature: find the registered key that made it (OpenPGP by issuer key ID, SSH by the public key embedded in the signature), take the owning account, require it to be active, then require the committer email to be an activated address or the noreply address of that account. Signatures by the instance signing key or its trusted rotation keys pass. The result carries the signing account for Insights.
- **Rationale**: Implements FR-012 exactly and leaves the commit-view badge and branch protection's *Require signed commits* untouched.
- **Alternatives considered**: Changing `ParseCommitWithSignature`: alters verification display and branch protection for every repository.
- **Decision**: The commits checked are `old..new` for an existing ref and `new --not --all` for a new ref, as `routers/private/hook_verification.go` does today.

## R8. Bypass requests

- **Decision**: A request points at one failed evaluation of the requester. For push protection its scope is the fingerprints of that evaluation's findings; for another rule it is that rule type. Approval sets `valid_until` to 24 hours later. At evaluation, an approved, unexpired request of the same doer, ruleset, repository and ref removes exactly the covered findings or rule from the failures; whatever remains still fails. A push that passes only because of a request is recorded as bypassed with the request ID.
- **Decision**: Pending requests older than 7 days are treated as expired when read and are marked and notified by a cron task. One pending request per requester, ruleset and ref: resubmitting repoints it to the newer evaluation without notifying again.
- **Decision** (**N7**): The decision form and API carry the evaluation ID the reviewer saw; the update is conditional on status pending and that evaluation ID, so the first decision wins and a swapped request cannot be approved unseen.
- **Decision** (**N3**): Reviewer-facing pages and API are not under the repository routes: `/-/bypass-requests` and `/api/v1/user/bypass_requests`. Access is decided per request: requester, repository admin, organization owner or member of a reviewer team of the ruleset. They show repository, ref, rule, reason and findings without the value.
- **Rationale**: FR-022 gives reviewers access to requests and nothing else, and a reviewer team need not have access to a private repository, so repository middleware would answer 404.
- **Decision**: The push option is `ruleset.bypass-reason=<text>`. When a push is rejected by a ruleset with reviewer teams and the option is present, the request is created from the rejection and the git output says so.
- **Decision**: Reasons and comments are plain text, at most 1000 characters.
- **Decision**: Notifications use the existing notification table with a new source for bypass requests, and the mailer with new templates under `templates/mail/repo/`.

## R9. Push protection scanning

- **Decision**: A dependency-free package `modules/secretscan` holds the built-in patterns (ID, display name, Go regular expression, sample used by its test), the matcher, masking and fingerprinting. `services/ruleset` streams `git log -p -U0 --diff-merges=first-parent` over the new commits and feeds added lines to it.
- **Rationale**: Go's `regexp` is linear-time, so custom patterns cannot cause catastrophic backtracking; a pattern is valid when it compiles. One git process per ref keeps a 50-commit push well inside SC-010.
- **Decision**: New commits are `old..new` for an existing ref, so merging an unprotected branch that carries a secret is caught on the protected one (User Story 2, scenario 6), and `new --not --all` for a new ref.
- **Decision**: Limits: files over 1 MB and binary files are skipped and counted; at most 20 custom patterns of 512 characters per ruleset; scan time is bounded by `[rulesets] PUSH_PROTECTION_SCAN_TIMEOUT` (default 60 s), after which the evaluation counts as not completed.
- **Decision**: Fingerprint is HMAC-SHA256 over secret type and value with a key derived from `SECRET_KEY`. Masked preview shows at most the first 4 and last 4 characters and never more than a third of the value; private key blocks show the key type only.
- **Rationale**: A plain hash of a short or structured credential can be brute-forced from a database copy; the keyed hash cannot. The fingerprint ignores path, line and commit, so it survives rebases and amends (FR-023).
- **Decision**: The value exists only in memory during the scan. Finding structs have no value field, so it cannot reach logs, the database, mail or the API.
- **Alternatives considered**: Embedding gitleaks or trufflehog: a large dependency tree and patterns not written for linear-time matching, against the repository's dependency rules.

## R10. External checks

- **Decision**: Checks are rows owned by a repository or an organization. The secret is stored encrypted with `secret.EncryptSecret` as webhooks do and is never returned.
- **Decision**: Requests are sent from a unique queue `ruleset_external_check`, triggered by the existing notifier events for pull request open and synchronise and for pushes. The HTTP client uses `egress.NewWebhookPolicy().NewHTTPTransport()`, so every dial, including each redirect hop, is checked at connect time; redirects are limited to 5. Saving and testing call `CheckHostIPs` first and report a `policy.ErrDenied` as "destination not allowed". Only `http` and `https` URLs are accepted.
- **Decision** (**N8**): The request is a signed JSON `POST` (headers as for webhooks: `X-Gitea-Event`, `X-Gitea-Delivery`, `X-Gitea-Signature`). A `2xx` answer with JSON `{"state": "success" | "failure"}` is the result; anything else is retried 3 times and then recorded as failure. See contracts/external-check-protocol.md.
- **Rationale**: FR-029 shows only a generic reason to everyone, so a service-supplied description has no place to go. A callback API would need its own credential model; the specification describes an answer, not a callback.
- **Decision** (**N2**): Each attempt's outcome is a row in `ruleset_external_check_run`, and the *Require status checks* rule reads the latest run by check ID and head commit. The result is also written as commit status `ruleset/<name>` for display. If a repository check has the name of a check of its organization, the organization's check keeps `ruleset/<name>` and the repository's is shown as `ruleset/<name> (repository)`.
- **Rationale**: Two checks writing the same context would overwrite each other and let a repository admin fake an organization requirement (FR-025, User Story 7 scenario 5). Refusing the name instead would let a repository admin block an organization owner from using it.
- **Decision**: `commitstatus_service.CreateCommitStatus` refuses contexts starting with `ruleset/` (compared case-insensitively); the external check service writes through a separate internal function. This covers the status API and Actions.
- **Decision**: The per-check timeout defaults to and is capped by `[rulesets] EXTERNAL_CHECK_TIMEOUT` (10 s).

## R11. Required status checks and merges

- **Decision**: `services/pull/check.go` `CheckPullMergeable` and the pre-receive merge path both ask the evaluator. Listed commit status contexts are read with the existing `GetLatestPullCommitStatuses`; external checks as in R10. Branch protection's force merge and admin override do not apply to rulesets; only the ruleset's own bypass list does. The merge box shows the blocking ruleset and rule.
- **Decision**: Approvals are counted with the existing official, non-dismissed, non-stale review query used by `GetGrantedApprovalsCount`.

## R12. Rule Insights visibility and retention

- **Decision**: Repository view: anyone with code read access. Organization view: members, with rows limited by `repo_model.AccessibleRepositoryCondition(viewer, unit.TypeCode)` in the query, so counts and pages never include other repositories. Findings (path, line, preview) are loaded only for the actor, repository admins, organization owners and reviewers of the ruleset.
- **Decision**: Rows keep the ruleset name and origin so they stay readable after the ruleset is deleted. No update or delete function is exposed outside the retention cron task `delete_old_ruleset_insights`, which follows `delete_old_audit_events`.
- **Decision**: Organization rulesets are resolved by the repository's current owner at evaluation time, which gives the transfer and rename behaviour in the specification without extra code.

## R13. API

- **Decision**: GitHub-compatible paths under `/repos/{owner}/{repo}` and `/orgs/{org}` for rulesets, branch rules and rule suites; new paths for external checks and bypass requests. Editing uses `PATCH` returning the object (**N4**), as `docs/guidelines-backend.md` prescribes for edits; GitHub's `PUT` replaces the whole ruleset. The same serializer serves readers and managers and drops the restricted fields for readers. See contracts/rest-api.md.

## R14. Operator settings, audit and metrics

- **Decision**: New `[rulesets]` section in `modules/setting/rulesets.go` and `custom/conf/app.example.ini`: `ENABLED`, `MAX_RULESETS`, `BUILTIN_SECRET_PATTERNS_ENABLED`, `PUSH_PROTECTION_SCAN_TIMEOUT`, `EXTERNAL_CHECK_TIMEOUT`, `INSIGHTS_RETENTION_DAYS`. See contracts/configuration.md.
- **Decision**: Audit actions are added to `models/audit/action.go` with `ScopedActions` in `services/audit/scoped.go`, as webhooks and branch protection do.
- **Decision**: Counters and histograms are registered on the Prometheus default registry that `/metrics` already serves (`routers/web/web.go`). Custom patterns are labelled `custom` so label cardinality stays fixed.

## R15. User interface

- **Decision**: Go templates with Fomantic form classes, as the branch protection settings page; a small TypeScript feature module handles adding and removing pattern, rule and actor rows. No Vue component and no new frontend dependency.
- **Rationale**: The pages are forms and tables; `docs/guidelines-frontend.md` reserves Vue for complex interactive pages.

# Research: Rulesets & Push Protection

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Date**: 2026-12-24

Each entry records a decision, why it was made, and what else was considered. Entries marked
"Repo fact" were checked against the code at commit `23836eb610`. No open `NEEDS CLARIFICATION`
items remain.

## R1. Where rules are evaluated

**Decision**: One evaluator in a new service package (`services/rulesets`), called from the
existing pre-receive hook (`routers/private/hook_pre_receive.go`), which already runs for every
ref update made through git.

**Rationale**: Repo fact: the web editor and contents API push through `TemporaryUploadRepository.Push`
(`services/repository/files/temp_repo.go`) with `repo_module.PushingEnvironment(doer, repo)`. Pull request
merges push with `repo_module.FullPushingEnvironment` (`services/pull/merge.go`). Both therefore reach
pre-receive. One evaluation point satisfies the "non-git pushes are evaluated the same way" edge case
without a second code path. It also rejects before the ref moves (SC-003).

**Alternatives considered**:

- A separate check in each of the web editor, contents API and merge services. Rejected: three code
  paths to keep in step, and a missed one silently skips the rules.
- Git's own `pre-receive` script installed in each repository. Rejected: requires writing hook files
  on disk and does not reach the evaluation database directly.

**Caveat to verify in implementation**: the pull request merge push must carry the merging user as the
hook's actor, so bypass lists match the right identity. The current pre-receive code already reads the
doer from the environment.

## R2. Combining several rulesets

**Decision**: Every Active ruleset that targets the ref is evaluated. A push passes only if each one
passes, unless the pusher is on that ruleset's bypass list or holds a live approved bypass request for
that ruleset and branch. Evaluate-mode rulesets are always recorded and never block. Disabled rulesets
are ignored. Branch protection (`models/git/protected_branch.go`) stays a separate, additional check.

**Rationale**: Matches FR-004, FR-017, the edge case "a bypass that applies to one ruleset does not skip
the others", and the spec's note that existing branch protection is not changed.

**Alternatives considered**: Merging rulesets into a single effective rule set. Rejected: it hides which
ruleset blocked a push, and FR-036 requires naming the ruleset.

## R3. Organization rulesets: store once, resolve at evaluation time

**Decision**: An organization ruleset is one row, owned by the organization, with repository include and
exclude patterns. The evaluator finds the applicable rulesets for a repository by its owner and name
(`owner_id` plus glob match). Nothing is copied into each repository. Repository rulesets are rows with
`repo_id`. Repository admins see inherited organization rulesets as read-only entries.

**Rationale**: SC-001 asks for one ruleset across 300 or more repositories in under 5 minutes. A single
row meets that, and a later change to the ruleset applies immediately with no fan-out. Glob matching
reuses the library already used for protected branch patterns.

**Alternatives considered**: Copying the ruleset into every matching repository. Rejected: 300 rows per
change, and drift when a repository is renamed or excluded.

## R4. Secret scanning at push time

**Decision**: A new package `modules/secretscan` holds a compiled, curated set of patterns. It covers the
FR-013 categories: cloud provider access keys, Gitea, GitHub and GitLab tokens, npm and PyPI tokens,
private key blocks, and Slack and Stripe keys. The total is about 40 patterns, chosen to cover the
high-volume categories with low false-positive rates. The operator can switch the built-in set off
(FR-040). Custom patterns come from the ruleset.

Input is the set of new commits from `git rev-list <old>..<new>` (or `<new> --not --all` for a new ref,
as `routers/private/hook_verification.go` already does). For each commit the added lines of its diff are
scanned. Binary files and files over 1 MB are skipped. The skipped file count is recorded in the
evaluation (FR-014).

**Rationale**: No secret scanner exists in the repository today. Writing the patterns in-house keeps the
dependency footprint at zero. The approach follows the scanning pattern the repository already uses for
commit verification.

**Alternatives considered**:

- Adding a third-party scanner library (for example, a gitleaks-style rule engine). Rejected: a large
  rule set and a new dependency for a fixed, curated list.
- Scanning the full tree on every push. Rejected: the spec scopes scanning to new commits, and the tree
  can be large.

**Performance note**: The scan runs only when a targeted ruleset has push protection active for that ref.
A repository without rulesets pays no cost (FR-042).

## R5. Signature recognition by key, not by email

**Decision**: Add a key-first verifier in `services/asymkey` used only by the rulesets evaluator. It parses
the signature, finds the signing key among keys registered on the instance (GPG key ID or fingerprint, SSH
key fingerprint), verifies the signature against that key, and accepts it. The recognized signer is the key's
owner. The commit's author and committer emails are not used. The instance's own signing key is accepted as
a recognized signer, as the existing code already allows.

**Rationale**: Repo fact: `ParseCommitWithSignature` (`services/asymkey/commit.go`) resolves the committer by
`c.Committer.Email`, and `parseCommitWithGPGSignature` and `parseCommitWithSSHSignature` only accept a key
when the email matches one on the key's owner. That is the cause of the 41% false blocks in the pilot
(spec User Story 3). Existing display logic stays unchanged so commit pages keep their current trust-model
output.

**Alternatives considered**:

- Relaxing the email match in the existing verifier. Rejected: it changes how commits show as verified in
  the UI and in the existing `verifyCommits` path that branch protection uses.
- Trusting any signature that verifies against any key. Rejected: FR-012 requires a registered key.

**Edge case**: A key removed from an account after signing is not found at push time, so the push is
rejected. This matches the spec.

## R6. Gitea Actions bypass

**Decision**: A bypass entry of type "Gitea Actions" matches when the pusher is the system user
`user_model.ActionsUserID`. Repo fact: workflow tokens authenticate as that user (`services/auth/oauth2.go`,
`services/auth/basic.go`). Only that identity matches, so a human maintainer's push is unaffected (FR-018).

**Alternatives considered**: Matching on the task ID inside the push. Rejected: the hook receives the user,
not the task, and the user identity already isolates workflow pushes.

## R7. Bypass requests and approvals

**Decision**: A rejected push stores a finding row with its evaluation ID. The requester's bypass request
references that row, so only the user whose push was rejected can file it (FR-024). Reason, reviewer
decision and 7-day expiry are stored on the request. Approval sets `approved_until` to decision time plus
24 hours and is tied to (requester, repository, ruleset, branch). It is not tied to commits. The request can
also be created from a push option. A cron task expires pending requests after 7 days.

Reviewer notifications use the existing notify and mailer services (`services/notify`,
`services/mailer`). The mail summarizes repository, branch, rule, finding and reason (FR-020).

**Rationale**: Matches FR-019 to FR-024 and the edge cases on rebase and deleted rulesets.

**Alternatives considered**: Tying approval to a commit hash. Rejected by FR-022.

## R8. External checks: calling the service

**Decision**:

- Check configuration is one table per repository (name, URL, timeout, encrypted secret). The secret is
  encrypted with `modules/secret` (`EncryptSecret`) and never returned by the API.
- Calls run on the existing queue framework (`modules/queue`), triggered after a push to a targeted ref
  and on pull request head updates. Each call retries up to 3 times with backoff.
- Requests are signed with HMAC-SHA256 in the same form as webhooks (`X-Gitea-Signature`). The signing
  helper in `services/webhook/deliver.go` moves to a shared location so both use it.
- The result is written as commit status `ruleset/<name>`, using `services/repository/commitstatus`.
- Test connection makes one call and returns the status and first 4 KB of the body. It writes no status.

**Rationale**: Calls cannot run inside pre-receive: they take seconds, and FR-011 says status checks gate
merge, not push. Storing the secret encrypted matches FR-025.

**Alternatives considered**: Calling the check synchronously in pre-receive. Rejected: a slow or unreachable
service would block every push.

## R9. External checks: reaching private networks

**Decision**: External checks use a new egress policy, `egress.NewRulesetCheckPolicy()`, next to the existing
ones in `modules/egress/policies.go`. Unlike the webhook and security policies, it does not set
`WithLocalNeedsIPAllow()`, so private and internal addresses are reachable with no instance configuration
(FR-028). It keeps the standard outbound proxy (`proxy.Proxy()`), follows at most 5 redirects, and uses a
10-second default timeout. The operator controls the timeout through a new setting.

The operator's restriction lever is the existing `[security] EGRESS_MODE`. Under `strict`, only hosts listed
in `ALLOWED_HOST_LIST` are reachable. This answers the assumption in the spec that the operator needs a way to
restrict these destinations. It is a planning decision and should go to security review before release.

**Alternatives considered**: Reusing the webhook policy. Rejected: it blocks local and private addresses
unless each is listed in `ALLOWED_HOST_LIST`, so it would break Ostara's and Brightwater's requirement.

## R10. Rule Insights storage and retention

**Decision**: One evaluation row per push or merge check per ruleset, with time, actor, ref, old and new
commit, outcome (pass, fail, bypassed, evaluate-fail) and a JSON list of per-rule results. Findings are rows
linked to the evaluation, holding type, file, line, commit, a masked value, and the full value encrypted with
`modules/secret`. Only the pusher can decrypt the full value on the blocked push page. Entries are deleted by
a cron task after 180 days (FR-035). The period is an operator setting.

Writes happen synchronously in pre-receive, so Insights is current when the push finishes (SC-005).

**Masked form**: first 4 characters followed by asterisks. Chosen so a reviewer can tell which key it is without
exposing the credential.

**Alternatives considered**: Storing only the masked value. Rejected: the blocked push page must show the full
value to the pusher (FR-015) and the object is gone once the push is rejected.

## R11. Limits, operator settings and audit

**Decision**: New `[rulesets]` section in `modules/setting` with: built-in secret patterns on/off, external
check timeout (10 s), Insights retention (180 days), maximum rulesets per owner (75). Creation of a ruleset is
refused when the owner is at the limit (FR-041). Changes to rulesets, decisions and external checks emit audit
events through `services/audit` when audit is enabled (FR-039).

Each new option is documented in `custom/conf/app.example.ini` and in the config cheat sheet, as
`docs/development.md` requires.

## R12. Database and migrations

**Decision**: New tables: `ruleset`, `ruleset_rule`, `ruleset_target`, `ruleset_bypass_actor`,
`ruleset_evaluation`, `ruleset_finding`, `ruleset_bypass_request`, `external_check`. A new migration under
`modelmigration/v30` registered as migration 370, the next free ID after 369 in `modelmigration/migrations.go`,
with a migration test. Nothing is written for repositories until a ruleset exists (FR-042).

**Alternatives considered**: Storing rules as one JSON column on the ruleset. Partly adopted: rule parameters
are JSON, but targets, bypass actors and evaluations are tables so they can be queried and filtered
(FR-033).

## R13. API and web surfaces

**Decision**: REST routes under `/api/v1/repos/{owner}/{repo}/rulesets`, `/api/v1/orgs/{org}/rulesets` and
`/api/v1/repos/{owner}/{repo}/external_checks`. Bypass requests and decisions are on the ruleset routes. Insights
is on `/api/v1/repos/{owner}/{repo}/rules/insights` and the org equivalent. Every web action has a matching API
action (FR-038). Web UI uses Go templates, with Vue only for the rule editor, following
`docs/guidelines-frontend.md`.

## Prior art

AGENTS.md asks for prior art to be checked in GitHub and GitLab. Repository rulesets and push protection
(GitHub) and push rules (GitLab) cover the same ground. The decisions above follow the spec's scope, which
already sets the main behaviour. A web check of those products was not run in this planning pass. Behaviour
to match them (for example, Evaluate mode and the 24-hour approval window) comes from the spec, not from a
product comparison. Record the comparison in the implementation tasks if it changes a decision.

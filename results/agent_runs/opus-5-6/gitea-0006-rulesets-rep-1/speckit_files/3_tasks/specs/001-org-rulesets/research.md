# Phase 0 Research: Organization Rulesets & Push Protection

All findings marked *verified* were read in this checkout. Decisions were made without stakeholder input, as instructed.

## R1. Where enforcement happens

**Decision**: One evaluator, `services/ruleset`, called from two kinds of place:

1. `HookPreReceive` (`routers/private/hook_pre_receive.go`), once per batch, after the existing per-ref protection checks have passed for all refs.
2. A guard, `ruleset_service.GuardRefChange`, in the service functions that change refs without running hooks.

*Verified* inventory of ref writes initiated by users:

| Path | Runs pre-receive? | Enforcement |
|---|---|---|
| git over HTTP/SSH | yes | hook |
| Web editor, contents/patch API (`services/repository/files/temp_repo.go`) | yes | hook |
| PR merge, auto-merge, forced merge (`doMergeAndPush`) | yes | hook + pre-check (R3) |
| PR branch update by merge/rebase (`update.go`, `update_rebase.go`) | yes | hook |
| Branch create/restore/update, fork sync (`git.PushManaged`) | yes | hook |
| Branch rename (`RenameBranch` → `git branch -m`) | **no** | guard: delete `from` + create `to` |
| Branch delete, web/API/after merge (`DeleteBranch` → `git branch -D`) | **no** | guard |
| Tag create: tag API, release create/publish/edit, web "create tag" (`createTag`) | **no** | guard |
| Tag delete (`DeleteReleaseByID` with `delTag`) | **no** | guard |

Not evaluated, per the spec's scope: repository creation from init/template/import (`FetchRemoteCommitUpdateRef`), mirror sync, server-side changes, wikis, and internal refs (`refs/pull/*`, `refs/actions/*`).

**Rationale**: The hook is the only point that sees every pushed ref with quarantined objects. Guarding in services rather than routers covers web and API together.

**Traps to handle** (*verified*):

- `createTag` authorizes `rel.PublisherID`. When someone publishes another user's draft, that is not the acting user. `createTag` needs an explicit `doer`, including its Actions/deploy-key identity.
- `GITEA_PR_ID` is also set when a PR's *head* branch is updated (the "reverse PR"), and is `-1` for fork sync. A push counts as a PR merge only if the PR exists, is unmerged, and `BaseRepoID` and `BaseBranch` equal the repository and ref being pushed.
- The PR head may move between the pre-check and the push. The merge passes the exact head commit it merged in a new `GITEA_PR_HEAD_COMMIT_ID` variable; approvals and statuses are evaluated for that commit.
- `HookPreReceive` is called per batch of refs, so a later batch can reject a push that an earlier batch passed (see R8, R9).
- Pushes to an empty repository can choose the default branch (`syncDefaultBranch`). If the pushed refs do not include `repo.DefaultBranch`, every pushed branch is treated as `~DEFAULT_BRANCH`.

**Alternatives considered**: Converting rename/delete/tag code to pushes (large behavior change to unrelated features); a git `reference-transaction` hook (would also catch internal and mirror updates, with no doer).

## R2. Evaluating commits new to a ref

**Decision**: `git rev-list --stdin` with the new tip, excluding the old tip, the tips of other refs the *same ruleset* covers, and, on creation, the default branch tip. Refs come from `git for-each-ref`, not the branch table. All commands use the quarantine environment.

**Rationale**: This is FR-010. The existing `verifyCommits` excludes `--all`, which allows commits to be parked on an unprotected branch, so it cannot be reused. `GIT_NO_REPLACE_OBJECTS=1` is already set by `gitcmd` (*verified*), so pushed replace refs cannot disguise commits.

A branch with commits present only on an uncovered branch is therefore still fully evaluated.

## R3. Pull request merges

**Decision**: Three steps share the evaluator.

1. **PR page** (FR-046): dry run of head against base. Not recorded. Cached by PR, doer-independent inputs, base/head commit and ruleset `updated_unix`.
2. **Merge attempt**: `CheckPullMergeable` runs the check after its `db.WithTx` block returns, not inside it. `forceMerge` does not skip it. It returns `ErrBlockedByRuleset` carrying the result; interactive web/API callers record it and link to the blocked page. Auto-merge retries do not record repeatedly.
3. **Pre-receive**: authoritative, sees the final commits including the merge commit.

**Rationale**: *Verified*: `CheckPullMergeable` runs in a transaction that rolls back on refusal, so recording inside it would lose the record. Without step 2 a refused merge never reaches the hook, so the user could not request a bypass (FR-026). Scheduling an auto-merge stays allowed while rules are pending. "Mark as manually merged" moves no ref.

**Approvals** (FR-012) are counted directly, not through `Official`/`HasEnoughApprovals`, which depend on a branch protection rule. Count the latest non-dismissed approve/reject review per reviewer if it is an approval, the reviewer is a real active account (no Actions or other system user) with *current* code write access, and is not the PR author. Unless stale approvals are allowed, `Review.CommitID` must equal the merged head commit. `Review.Stale` is not used: it is updated after the push and ignores changes Gitea considers equivalent.

## R4. Target patterns

**Decision**: Use `modules/glob` with `/` as separator, as branch protection does: `*` stays within one path segment, `**` crosses. Special values `~ALL` and `~DEFAULT_BRANCH`. A ruleset targets either branches or tags. Patterns may be written with `refs/heads/` or `refs/tags/`, which is stripped. Invalid globs are rejected on save. Repository names and ref includes match case-insensitively; ref excludes are case-sensitive.

**Rationale**: Same shape as GitHub (`target`, `conditions.ref_name`, `conditions.repository_name`). Case folding errs toward coverage: existing branch protection folds plain names too, and `Main` and `main` can be one ref on case-insensitive file systems. Policies for branches and tags need two rulesets, as on GitHub.

**Alternatives considered**: Literal fallback for bad globs as in `ProtectedBranch.loadGlob` (silently covers nothing).

## R5. Preventing repository admins from escaping (FR-006, FR-007)

**Decision**: `ruleset_service.CheckCoverageChange(ctx, doer, repo, change)` compares coverage before and after, for Active organization rulesets. It requires an organization owner for:

- a repository rename that removes the repository from a ruleset;
- a default-branch change, or rename of the default branch, that changes coverage of the old or new branch **in either direction**;
- a rename of a covered branch to an uncovered name;
- a transfer out of the organization of a covered repository.

Call sites: `ChangeRepositoryName`, `SetRepoDefaultBranch` (gains a `doer`), `RenameBranch`, `StartRepositoryTransfer`, and the API repository edit handler. *Verified*: that handler (`routers/api/v1/repo/repo.go`) changes the default branch itself and never calls `SetRepoDefaultBranch`; it must do so for non-empty repositories.

**Rationale**:

- *Either direction*: with patterns `main` + `~DEFAULT_BRANCH`, making an unreviewed branch the default would make it "covered", and then valid code for a workflow bypass (R7).
- *Transfer*: *verified*, `CanDoerManageRepoDangerZone` lets an organization team's repo admin transfer a repository. Transferring out, pushing and transferring back would defeat FR-006. The spec's edge case only says what happens after a transfer.

Deleting and recreating a repository is not guarded: it destroys the protected content.

**Organization owner** means membership of the Owners team or being a site administrator, as in `reqOrgOwnership`. This is administration access only; it gives no bypass at push time.

## R6. Bypass actor matching

**Decision**: Match on the identity already carried by `user_model.User.ExtDoerData`:

| Entry | Match |
|---|---|
| User | `doer.ID`, real accounts only |
| Team | `organization.IsUserInTeams`; team must belong to the ruleset's organization |
| Repository Admin | `access_model.IsUserRealRepoAdmin`, which excludes site administrators without repository access |
| Deploy key / token | `GetDeployKeyUserDeployKeyID`; repository rulesets only |
| Actions workflow | `GetActionsUserTaskID` → task → run, then R7 |

**Rationale**: *Verified*: deploy keys and HTTP deploy tokens share one table and ID space (`models/deploykey`), and the hook receives their ID in `UserExtDoerData`. `perm.IsAdmin()` is not used because it is true for site administrators.

## R7. Actions workflow bypass (FR-025)

**Decision**: All of these must hold, evaluated at push time:

- the task is running, and `run.RepoID` is the pushed repository;
- `run.WorkflowID` is a named file, `IsScopedRun` is false and `WorkflowRepoID` is the same repository;
- neither `Event` nor `TriggerEvent` is a pull request, review or PR-comment event, and `IsForkPullRequest` is false; for `workflow_run`, the same is required of the originating run, found by walking the chain as `notifier_helper.go` does; an unresolvable chain does not match;
- both `run.CommitSHA` and `run.WorkflowCommitSHA` are reachable from a branch that qualifies.

A branch qualifies when an Active *organization* ruleset covering it has *Require a pull request*. For repository rulesets, an Active repository ruleset with that rule also qualifies, or branch protection with `CanPush == false` and no unprotected file patterns.

**Rationale**: *Restrict creations* is implied, because *Require a pull request* rejects creation too (FR-012: "every change"), so nobody can create a qualifying branch from unreviewed code. `UnprotectedFilePatterns` allows direct pushes to matching files, which could include the workflow. The UI warns when the qualifying rule needs 0 approvals.

## R8. Recording, and the `applied` state

**Decision**: One `ruleset_evaluation` row per ruleset and ref change, written before the hook answers, in one transaction per batch. All rows from a batch share a random `push_id`. Post-receive, or the guard after success, sets `applied`. If rows cannot be written, Active rulesets and bypasses refuse the change; Evaluate rulesets log and continue.

**Rationale**: A push that passed can still be refused by a later batch or by git, so passing is not proof of landing. Insights shows such rows as "not applied".

Overall deadline is 30 s per batch, with Active rulesets evaluated before Evaluate ones. On timeout Active rulesets reject with a retry message. A matching bypass actor is still let through, with the row marked `incomplete`, because enforcement is skipped for them and a record exists.

## R9. Bypass requests and approvals

**Decision**:

- A request stores *items*. Push protection: credential fingerprint + file path. Other rules: rule type + hash of its options (so tightening a rule after approval invalidates the item) + the failed detail, for example the check name.
- Creation is serialized by `globallock` on requester/ruleset/repository/ref, then checked for a pending row.
- A decision is `UPDATE … WHERE id = ? AND status = pending AND created_unix > now-7d`; zero rows affected means already decided or expired.
- Items other than push protection are single use. The pre-receive hook *reserves* the approval for the `push_id` with a conditional update once the whole batch would pass. Post-receive marks it used. A reservation older than 10 minutes is resolved by looking at the ref: if it contains the reserved commit, the approval is used, otherwise it is free again.
- Expiry is always computed from timestamps when read; a cron task only updates the stored status and metrics.
- Reasons and comments are scanned with the ruleset's patterns and refused if they contain a credential (FR-019).

**Rationale**: *Verified*: `docs/guidelines-backend.md` requires conditional updates or locks for read-then-write. Reserving avoids losing an approval to a push that git later refuses, and prevents two simultaneous pushes from both using it.

At decision time the decider must be a member of a *currently* configured reviewer team, able to read the code, and not the requester. Site administrators have no exemption. At use time the ruleset must still be Active and the requester must still have write access.

## R10. Push protection scanning

**Decision**: New standalone `modules/secretscan` using Go `regexp` (RE2). No new dependency. For each evaluated commit:

1. `git diff-tree --stdin -r -c --root --raw -M` lists changed blobs. For merges, `-c` lists only files that differ from every parent.
2. `cat-file --batch-check` drops blobs over 1 MB; these are recorded as *not scanned*. Blobs with a NUL in the first 8000 bytes are binary, likewise recorded.
3. Each distinct blob is scanned once with all patterns.
4. Only for files with a match, `diff-tree -p --text -U0` decides whether a matched line is new relative to every parent.

**Rationale**:

- Scanning blobs instead of textual diffs means a pushed `.gitattributes` with `-diff` cannot turn files "binary" and hide them. Such an attribute is contributor-controlled.
- Every commit is scanned, so add-then-remove is caught.
- Whole blobs allow multi-line matches. A private key match must span the full block, not just `BEGIN`: otherwise all keys would share one fingerprint and one approval would admit any key.
- Renames without changes are not re-reported.

**Findings**: `secretscan` returns a finding with type, line, masked preview and fingerprint; the raw match never leaves the package. Preview: first 4 characters if the match has at least 20, none for private keys. File paths and ref names that themselves match a pattern are redacted.

**Fingerprint**: HMAC-SHA-256 with a key derived from `SECRET_KEY` and a purpose label, over repository ID and value. It is never exposed by the API or UI. A plain hash was rejected because short tokens can be guessed offline.

**Custom patterns**: at most 20 per ruleset, 512 characters each; must compile, must not match the empty string. RE2 guarantees linear time. For the fingerprint, a custom match is widened to the surrounding non-whitespace, so that a pattern like `ACME-` does not make all tokens equal.

**Prior art**: GitLab also scans changes, skips binaries and files over 1 MiB, and reports commit, path, line and type. It skips very large pushes entirely; this feature does not, because that is a bypass.

**Alternatives considered**: gitleaks as a library (large dependency tree, and its findings carry raw secrets).

## R11. Signature rule

**Decision**: Add `asymkey_service.VerifyCommitSigner`, which starts from the *key*, not the committer email:

- instance key: `SIGNING_KEY` or `TRUSTED_SSH_KEYS`;
- SSH: read the public key from the signature blob, look it up by fingerprint, require `Verified` and type user key;
- GPG: look up by key ID, reusing `HashAndVerifyForKeyID` and its email/ownership checks.

It then applies FR-014 to the account found, returning a distinct reason per failed condition. `user_model.GetUserByEmail` decides who owns the committer email.

**Rationale**: *Verified*: the current SSH path only tries keys of the account matching the committer email. That is the cause of the pilot's false blocks. Existing verification, badges and branch protection are left unchanged (FR-049). `sshsig` exports `WrappedSig` but documents no accessor for a decoded signature's key, so the blob is decoded with `ssh.Unmarshal`.

**Instance-signed commits (FR-016)**: a `ruleset_signed_commit` row (commit, repository, account) is written where Gitea signs: `CommitTree`, and the merge/squash/rebase commits. In strict mode the performing account is the signer, so author and committer must belong to it; a committer equal to the instance identity is accepted. With no row, fall back to the account owning the committer email, else reject.

**Consequence**: with *signer must match author*, squashing or rebasing someone else's PR is refused; use a merge commit or fast-forward, which keep the author's signature. Exempting instance-signed commits was rejected: the contents API accepts any author identity (*verified*, `IdentityOptions`), so a contributor could have Gitea sign a commit in someone else's name.

## R12. Status checks

**Decision**: Named statuses match by exact context on the latest status of the commit; only `success` counts, so `skipped` and `warning` do not. `(workflow_dispatch)` results are ignored, as for branch protection. Names beginning with `ruleset/` cannot be entered; external checks are referenced by ID.

The rule reads `ruleset_check_run`, never the commit status. The `ruleset/<name>` status is for display and shows the worst state among runs with that name on the commit, as an organization and a repository check may share a name.

`git_model.NewCommitStatus` refuses contexts starting with `ruleset/` (trimmed, case-insensitive) unless an internal option is set. *Verified*: both the API and Actions go through it, and an Actions context begins with the workflow's `name:`.

## R13. External checks

**Decision**: `ruleset_check` (definition) and `ruleset_check_run` (one per check, repository, commit and target ref). Runs are scheduled in the database (`next_attempt_unix`), picked up by a graceful background loop, leased with a conditional update and processed by a unique `ruleset_check` queue. Triggers:

- PR opened, synchronized, or its target changed;
- accepted push to a covered ref (post-receive);
- rejected push whose commit is already in the repository, or a PR page view, when the required run does not exist;
- manual re-run by a writer.

**Rationale**: The third trigger is needed for tags and direct pushes: no PR ever targets a tag, so the check could otherwise never succeed. A commit that exists only in the rejected push cannot be fetched by the service; the message asks to push it to another branch first.

**HTTP**: reuse `egress.NewWebhookPolicy()`, which applies `ALLOWED_HOST_LIST`, `EGRESS_MODE` and the proxy, and checks the address at connect time (*verified*, `dialContext`). Webhook `SKIP_TLS_VERIFY` applies; `DISABLE_WEBHOOKS` also stops checks, which then fail. URLs are also checked with `CheckHostIPs` when saved. Redirects are followed manually: up to 5, no https→http, the signed POST is re-sent unchanged. Go's client would turn a 302 into a body-less GET.

**Retries**: connection errors, timeouts, 429 and 5xx are retried after 10 s, 30 s and 90 s. Any other non-2xx status, or an unreadable body, fails at once. `pending` is polled from 30 s, doubling to 30 min, for 24 hours.

**Test connection**: 6 per minute per check, counted in `cache`. Secrets use `secret.EncryptSecret` and are mandatory.

## R14. Notifications and email

**Decision**: New `NotificationSourceRulesetBypass` with a `ruleset_bypass_request_id` column; two new `Notifier` methods, implemented by `uinotification` and `mailer`. Emails contain repository, branch, rule, location, reason and a link, never the preview.

**Rationale**: *Verified*: `Notification` can only link to an issue, commit or repository. Recipients are filtered to those who can read the repository's code and are not the requester.

## R15. API shape

**Decision**: Follow GitHub's paths and field names for rulesets (`/orgs/{org}/rulesets`, `/repos/{owner}/{repo}/rulesets`, `rule-suites`), including `PUT` for updates returning 200. Rule types: `creation`, `deletion`, `non_fast_forward`, `pull_request`, `required_status_checks`, `required_signatures`, plus Gitea's `push_protection`. Bypass requests and external checks are Gitea additions.

**Rationale**: `docs/guidelines-backend.md` asks for GitHub's endpoints where possible; that outranks its general "PATCH edits" advice. As required there, all update fields are optional. GitHub's `OrganizationAdmin`, `Integration` and `bypass_mode` have no equivalent in the spec and are rejected rather than ignored.

## R16. Storage and migration

**Decision**: Conditions, rules and bypass list are one JSON column, as `ProtectedBranchConfig` does. Migration 370 in `modelmigration/v29` creates the tables and the notification column.

**Rationale**: They are always loaded together, and JSON avoids a migration per new option. **Release note**: the PRD targets 1.27, but *verified* `migrations.go` shows 1.27 and 28 already closed and `v29` open. The plan targets the open series.

Entries for deleted users, teams or keys simply never match (IDs are not reused); the UI shows them as deleted and warns about missing reviewers. Transfer actively removes old-team entries, as the spec requires.

## R17. Metrics and audit

**Decision**: Prometheus counters and histograms in `modules/metrics`, registered with the existing collector when metrics are enabled. The hook is served by the web process, so counts are complete per process. Audit events via `define(...)` and `ScopedActions`. Labels are limited to outcome, credential type (custom patterns are all `custom`), request status and check result.

## R18. UI

**Decision**: Server-rendered Go templates with the existing `fetch-action`, one small TypeScript module for adding/removing rows in the editor. No Vue. Insights is under the repository's Activity tab and in the organization menu.

## Interpretations of the spec to confirm

| Topic | Interpretation |
|---|---|
| Empty repository under *Require a pull request* | First push is refused. Initialize the repository on creation, or use a bypass actor. |
| "every push to a covered ref" (FR-032) | Accepted pushes, and rejected ones whose commit is already in the repository. |
| Second block while a request is pending | The existing request is shown; a reviewer must decide it before a new one can be made. |
| Strict signatures and squash/rebase | Refused when merger and author differ (R11). |
| Transfer of a covered repository | Needs an organization owner (R5). |
| `ruleset/` status names (FR-033 vs FR-049) | Reserved as soon as the feature is enabled, even without rulesets. |

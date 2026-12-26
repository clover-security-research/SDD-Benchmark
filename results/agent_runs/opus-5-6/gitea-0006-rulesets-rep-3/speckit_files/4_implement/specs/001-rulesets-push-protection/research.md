# Research: Rulesets & Push Protection

**Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

Paths and behaviors below were read in the working tree at `23836eb610`, unless a source is linked. Items marked **Spec reading** settle something the spec leaves open.

## Prior art

| Topic | GitHub | GitLab | Taken here |
|---|---|---|---|
| Rule and field names | [`/repos/{owner}/{repo}/rulesets`](https://docs.github.com/en/rest/repos/rules), `enforcement`, `conditions.ref_name`, rule types such as `non_fast_forward` | Separate push rules and protected branches | GitHub names, extended only where the spec needs more |
| Signatures on merges | [Head commits are checked too, even for squash](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets) | n/a | Same (FR-018) |
| Losing coverage | Default branch cannot be changed or renamed by admins when force pushes are blocked | n/a | FR-008 is broader: any lost coverage |
| Secret blocking | Blocked push page and delegated bypass | [Pre-receive scan of commit diffs, files over 1 MiB and binaries skipped, scan timeout accepts the push](https://docs.gitlab.com/user/application_security/secret_detection/secret_push_protection/) | Diff scan and limits as GitLab, but a timeout rejects (FR-021) |
| External checks | Commit statuses, optionally tied to an app | [External status checks](https://docs.gitlab.com/user/project/merge_requests/status_checks/): webhook out, API call back, never blocking the wrong head | The answer is in the HTTP response as specified, tied to the head commit |

## R1. One evaluation engine, two entry points

- **Decision**: `services/ruleset.CheckRefUpdates(ctx, opts)` evaluates all ref updates of one operation, records the results and returns `*ErrRejected` when an Active ruleset fails. `HookPreReceive` calls it once after its existing per-ref loop. Operations that never run the hook call it directly before touching git.
- **Rationale**: The hook covers git over HTTP and SSH, the web editor, file and branch API, PR merges, auto-merge and merge-upstream, since all of them push. These do **not** run it:

  | Operation | Code | Guard goes |
  |---|---|---|
  | Branch deletion (web, API, after merge) | `services/repository/branch.go` `DeleteBranch` → `git.DeleteBranch` | In `DeleteBranch`, before `db.WithTx2` |
  | Branch rename | `services/repository/branch.go` `RenameBranch` → `git.RenameBranch` | Before `git_model.RenameBranch`, as delete plus create |
  | Tag creation (release, tag API, web) | `services/release/release.go` `createTag` | Before `CreateTag`/`CreateAnnotatedTag` |
  | Tag deletion | `services/release/release.go` `DeleteReleaseByID` with `delTag` | Before `git tag -d` |

- **Constraints**:
  - The guard must run **outside** a database transaction. Otherwise the recorded rejection is rolled back.
  - `createTag` uses `rel.Publisher`, which `LoadAttributes` can reload by ID and so lose the Actions or deploy key identity. `CreateRelease` and `createTag` get an explicit `doer`.
  - Existing branch and tag protection runs first. If it rejects, rulesets are not evaluated and nothing is recorded.
- **Not covered**: wikis, mirror sync, migrations and `git.UpdateRef` calls on `refs/pull/*` and Actions refs. **Spec reading**: initial content written while creating, forking, generating or adopting a repository is repository creation, not a ref change. `initRepoCommit` fetches without hooks, so an Active `*` ruleset does not break repository creation.
- **Alternatives**: Pushing for deletions and renames so the hook always runs. Rejected: changes post-receive side effects, notifications and error handling of every caller. Checking only in route handlers: misses auto-merge and post-merge cleanup.

## R2. Recognizing a real pull request merge

- **Decision**: A push counts as a PR merge only if `HookOptions.PullRequestID` is set **and** the PR's base repository and base branch equal the pushed repository and ref. A new env value `GITEA_PR_HEAD_SHA`, set in `doMergeAndPush`, carries the head that was merged. The hook requires it to equal `refs/pull/N/head`, and otherwise rejects with "the pull request was just updated, try again".
- **Rationale**:
  - "Update branch" pushes to the PR's **head** branch with the same PR ID (`reversePR` in `services/pull/update.go`, and `update_rebase.go`). Trusting the ID alone would let that button satisfy *Require a pull request* on a covered head branch.
  - `createTemporaryRepoForMerge` fetches the live head branch, while `refs/pull/N/head` is updated asynchronously. For squash and rebase, checking a stale ref would miss a just-pushed unsigned commit or secret.
- **Alternatives**: Deriving the head from the merge commit: impossible for squash.

## R3. Merge pre-checks must not replace the recorded evaluation

- **Decision**: `CheckPullMergeable` does not reject on ruleset failures. The merge box lists unmet ruleset conditions (approvals, required checks) from a read-only `PreviewMerge`, and leaves the merge button usable. The attempt goes to the hook, which records it and returns the blocked push link. Auto-merge uses `PreviewMerge`, without honoring bypasses, to keep waiting instead of retrying and recording failures.
- **Rationale**: A pre-check rejection would leave no evaluation, so the contributor could not request a bypass (FR-030). "Force merge" only skips branch protection. It has no effect on rulesets because the hook ignores it.
- **Alternatives**: Recording from `CheckPullMergeable`: it runs in a transaction and is also called for display.

## R4. Which commits are evaluated

- **Decision**: `git rev-list <new> --not <old> <tips of other covered refs>`, with refs passed on stdin and the quarantine environment set. "Covered" is per ruleset. For merges, `refs/pull/N/head` is added as a positive revision. Per-commit scan and signature results are cached for the request, so several rulesets share one pass.
- **Rationale**: Matches the edge case for new refs. `verifyCommits` today uses `--not --all`, which would accept commits staged on an uncovered branch.
- **Spec reading**: moving a tag to a commit that does not descend from the old one is a force push.

## R5. Secret scanning

- **Decision**: New package `modules/secretscan` with about 40 built-in Go regular expressions, each with a literal keyword pre-filter and, where the format is weak (AWS secret keys), a required context word and entropy check. No new dependency. Input is one streamed command:

  `git diff-tree --stdin -r -c -p --root -U0 --no-renames --no-ext-diff --no-textconv`, with `core.bigFileThreshold=1m` and `GIT_ATTR_SOURCE=<empty tree>`

- **Rationale**:
  - Go's `regexp` is linear in input size, which satisfies FR-021 for any pattern. Custom patterns are also limited to 50 per ruleset and 1,024 characters, and must compile and not match the empty string.
  - With `-c`, a line prefixed `+` in **every** parent column comes from no parent, which is the rule for merge commits.
  - Repository attributes can hide a file: a `*.env -diff` entry makes git print "Binary files differ". Verified with git 2.50.1: with `attr.tree=HEAD` the secret disappeared from the output, and with `GIT_ATTR_SOURCE` set to the empty tree it was found. Older versions ignore the variable, and the supported minimum is 2.34. Verified with git 2.34.8: a bare repository there does not read attributes from its tree, so the secret in `a.env` was found, and a 1.3 MB text file was reported as binary.
  - Files over the threshold are reported as binary, verified with a 1.2 MB text file. Both cases are listed as *not scanned*.
- **Alternatives**: `gitleaks` as a library: large dependency tree and config surface for 40 patterns. Scanning whole blobs: reports old secrets, which is out of scope.

## R6. Masking and recognizing the same secret

- **Decision**:
  - **Preview**: the format's public literal prefix if it has one (`AKIA`, `ghp_`), then eight fixed asterisks. Custom pattern matches show only asterisks. No trailing characters and no length.
  - **Identifier**: HMAC-SHA256 of the normalized secret, keyed by a key derived from `setting.GetGeneralTokenSigningSecret()` with a fixed purpose string and the repository ID. Never in templates, API or logs.
  - The value exists only in memory in `secretscan`. The finding type given to other packages has no field for it.
- **Rationale**: A plain or salted hash can be guessed from a database dump for weak custom matches. `SECRET_KEY` falls back to a public default when unset (`modules/setting/security.go`), so it is unsuitable. Rotating the signing secret only invalidates open approvals.
- **Private keys**: the finding is reported at the `BEGIN` line, but the identifier covers all lines up to `END`. Hashing only the header would make approving one test key approve every private key.
- **Other leaks**: bypass reasons and recorded file paths pass through the same matcher. A reason containing a secret is refused, and a match in a path is masked.

## R7. Signature rule

- **Decision**: New `services/asymkey.VerifyCommitSigner`, separate from `ParseCommitWithSignature`, which keeps serving the UI and branch protection. It looks the key up by signature, not by committer:
  - **GPG**: issuer key ID → registered key or subkey. The key or its primary must be `Verified`, and the signature time must be within the key's validity.
  - **SSH**: decode the armored signature into `sshsig.WrappedSig`, compute the fingerprint, find a `Verified` key of type user, then call `sshsig.Verify` with namespace `git`. Deploy keys and principals never match.
  - **Instance keys**: the configured key, the global git key and `TRUSTED_SSH_KEYS`.
  - The owner must be active and allowed to log in. Then the committer email check of FR-016 and the author option of FR-017 apply.
- **Rationale**: `parseCommitWithSSHSignature` only tries keys of the account found by committer email, which is the false block seen in the pilot. GPG already looks up by key ID, but accepts keys whose ownership was only inferred from an activated email.
- **On whose behalf**: file APIs let the caller choose the author identity, so the author of an instance-signed commit proves nothing. New table `instance_signed_commit` records commit, doer and PR poster at the two places that create signed commits: `CommitTree` in `services/repository/files/temp_repo.go`, and `doMergeAndPush` before its push. With the option on, an instance-signed commit without a row is rejected with that reason.
- **Consequence**: a rebase merge of a PR containing another person's commits fails the option, because the instance signs them. This follows FR-017 literally.

## R8. Approvals and required checks

- **Decision**:
  - Approvals use `issues_model.HasEnoughApprovals` with a copy of the matching branch protection rule, or an empty one, whose `RequiredApprovals` is replaced. This keeps official-reviewer and stale-approval handling identical (FR-013).
  - Required statuses match the context exactly and need state `success`. External checks are evaluated from `external_check_run` by check ID, commit and target ref, not from the commit status.
- **Rationale**: Statuses named `ruleset/...` may already exist from before the upgrade, and a check can be deleted and recreated under the same name. Using the run makes both harmless.
- **Spec reading**: `skipped` is not `success`, although branch protection accepts it. FR-014 says `success`. Mention it in the editor help.
- **Spec reading**: in an empty repository, *Require a pull request* and *Require status checks* pass, since no pull request can exist. Creating a covered branch elsewhere passes them only when it adds no new commits (R4).

## R9. Gitea Actions as a bypass actor

- **Decision**: Match when the doer is the Actions user with a task ID, the task's repository is the pushed one, `IsForkPullRequest` is false on task and run, `run.WorkflowRepoID` is this repository, and `run.WorkflowCommitSHA` is an ancestor of a branch the ruleset covers, or of the default branch for tag rulesets. An empty or foreign value does not match.
- **Rationale**: `ActionRun` already stores the commit the workflow file came from. For a tag on a commit of `main`, that commit is on `main`. For a changed workflow on an unmerged branch it is not. Scoped workflows come from another repository and so do not match.
- The branch tips used are those before the push, so a push cannot qualify itself.

## R10. Bypass requests and approvals

- **Decision**: A request stores the failing rule types and finding identifiers. On a later push, each failing rule needs an unexpired approval of the same requester, repository, ref and ruleset listing that rule, and each finding needs one listing its identifier. Deciding is a conditional update (`WHERE id = ? AND status = pending`) and checks the affected row count. Expiry is computed from timestamps when read, and cron only updates the stored status.
- **Duplicates**: `globallock` on ruleset, repository, ref and requester, then return the pending request if it covers the same rules and findings.
- **Rationale**: Meets FR-031 to FR-037 without depending on commits or on cron timing.

## R11. Outbound requests for external checks

- **Decision**: A client in `services/externalcheck` built on `egress.NewWebhookPolicy().NewHTTPTransport()`, with the webhook TLS setting. `CheckRedirect` stops after 5 hops and removes all signature headers when scheme, host or port differ from the configured URL. Saving calls `CheckHostIPs`, and the dialer checks again at connection time.
- **Rationale**: The policy already checks the address actually dialed and the webhook proxy. Go forwards custom headers across hosts, so the signature must be removed explicitly.
- **Messages**: a denied address and a name that does not resolve give the same text pointing to the operator, so the form cannot probe internal names (FR-045).
- **Scheduling**: `external_check_run` holds the state and `next_unix`. A unique queue sends requests, and a cron task every 30 seconds queues due retries and re-polls, so restarts lose nothing.
- **Alternatives**: Creating webhooks internally: hook tasks are asynchronous, store full bodies and have no response semantics.

## R12. Reserved status names

- **Decision**: `commitstatus_service.CreateCommitStatus` rejects contexts that start with `ruleset/` after trimming, ignoring case. External checks use a separate function. The API returns 422. Actions, whose context starts with the workflow name, logs and skips the status.
- **Rationale**: Only the API and Actions call this function, so one check covers users, tokens and workflows (FR-040).

## R13. Storage and visibility

- **Decision**: Ruleset settings are one JSON column, as `ProtectedBranch` now does. An evaluation row stores the ruleset name and its results, so it survives edits and deletion. Signers go into their own table because a push can contain thousands of commits. Evaluations are tied to the repository, and organization Insights joins `repository` and applies `AccessibleRepositoryCondition` to lists, counts and filter values alike.
- **Migration**: number 370 in `modelmigration/v29`, the next free one.
- **Failure to record**: treated as "cannot be evaluated", since a bypass must never go unrecorded.

## R14. Preventing loss of coverage

- **Decision**: `ruleset_service.CheckCoverageChange(ctx, doer, repo, newName, newDefaultBranch)` compares the covered existing branches and tags of each Active organization ruleset before and after. It is called in `ChangeRepositoryName`, `SetRepoDefaultBranch` and `RenameBranch`.
- **Finding**: `updateBasicProperties` in `routers/api/v1/repo/repo.go` changes the default branch **without** `SetRepoDefaultBranch`. It must call the check once, for name and default branch together, before changing either.

## R15. Site administrators

- **Decision**: Site administrators can manage organization rulesets, as they are treated as organization owners everywhere in Gitea (`reqOrgOwnership`, `ctx.Org.IsOwner`). They never bypass a ruleset unless listed, and cannot decide requests unless they are in a reviewer team.
- **Rationale**: FR-001 says "no other role". A site administrator can add themselves as owner anyway, and a special case would be inconsistent. Recorded for product confirmation.

## R16. Metrics

- **Decision**: Counters and histograms in `modules/metrics/ruleset.go`, registered next to the collector in `routers/web/web.go`. Labels are limited to outcome, secret type, status and failure category. Custom patterns use the label `custom`.
- **Rationale**: The existing collector reads totals from the database at scrape time and cannot express latency.

## R17. Target release

- **Finding**: the PRD targets 1.27, but this tree is already on migrations for v29 and has `v1_27` and `v28` behind it. The plan targets the current development version. A backport to 1.27 would need a different migration number and is not planned.

No NEEDS CLARIFICATION items remain.

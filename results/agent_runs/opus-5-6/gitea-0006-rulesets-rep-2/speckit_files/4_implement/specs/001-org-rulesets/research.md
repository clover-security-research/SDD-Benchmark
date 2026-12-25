# Research: Rulesets & Push Protection

Findings come from reading this checkout unless a source is linked. Paths are relative to the repository root.

## R1. Prior art

**Decision**: Follow GitHub's ruleset vocabulary in the API: `enforcement` (`active`, `evaluate`, `disabled`), `target` (`branch`, `tag`), `conditions.ref_name` and `conditions.repository_name` with `include` and `exclude`, `rules[].type` with `parameters`, and `bypass_actors`. Add Gitea-only fields where GitHub has none.

**Rationale**: `guidelines-backend.md` asks for GitHub-compatible fields. GitHub also accepts `~DEFAULT_BRANCH` and `~ALL`, and returns 201 and 422.

**Differences that the spec requires**:

- GitLab accepts the push when its scan times out. The spec requires Active rulesets to reject (FR-010).
- GitLab lets the pusher skip scanning with a push option or commit message. Here the option only creates a request.
- GitHub checks signatures on a new branch against all other branches. FR-020 compares only with the default branch and refs the same ruleset targets.

**Sources**: [GitHub organization rules API](https://docs.github.com/en/rest/orgs/rules), [GitHub available rules](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets), [GitLab secret push protection](https://docs.gitlab.com/user/application_security/secret_detection/secret_push_protection/)

## R2. Where evaluation lives

**Decision**: A new `services/ruleset` package with two entry points: `Evaluate`, which records and may consume approvals, and `DryRun`, which does neither.

**Rationale**: `services/repository` already imports `services/pull`, so both can import `services/ruleset` as long as it imports neither. It needs only models, `services/asymkey`, `services/repository/commitstatus`, `services/notify` and `services/audit`. `GetLatestPullCommitStatuses` moves from `services/pull` to `services/repository/commitstatus`, because both packages need it.

**Alternatives considered**: Extending `ProtectedBranch`: it is first-match per repository, whereas rulesets are additive and owner-level. Logic in `routers/private`: unreachable from branch rename, tag deletion and merge pre-checks.

## R3. Every way a ref moves

**Decision**: Evaluate in the hook where it runs, and call the evaluator explicitly where it does not.

| Path | Runs the hook? | Action |
|---|---|---|
| Git over HTTP and SSH | Yes | Hook |
| Web editor, file API, branch create, restore and update | Yes (`PushManaged`, `temp_repo.go`) | Hook |
| Merge, automatic merge, fork sync | Yes | Hook, plus dry run before merging |
| Pull request update by merge or rebase | Yes | Hook; see the warning below |
| Branch rename | **No** (`git branch -m`) | Evaluate deletion of the old name and creation of the new one |
| Branch deletion by web, API or after merge | **No** (`git branch -D`) | Evaluate before the database transaction |
| Tag or release creation | **No** (`git tag`) | Evaluate in `createTag` |
| Tag deletion | **No** (`git tag -d`) | Evaluate in `DeleteReleaseByID` |
| `refs/pull/*`, `refs/for/*`, run refs, wiki, pull mirrors | n/a | Not evaluated |
| New repository from migration, fork, template or adoption | No | Not evaluated: this creates a repository and does not update a ref |

The tag rows are missing from the spec's list in FR-008 but are required by its wording.

**Warning on `GITEA_PR_ID`**: updating a pull request's head also sets this variable, with the original pull request's ID. A non-zero ID therefore does not prove a merge. *Require a pull request* accepts a push as a merge only if:

- the pull request's base repository and base branch match the ref;
- it is open and unmerged;
- its stored `MergedCommitID` equals the new commit. `recordMergeIntent` writes this just before the push.

The commit that was actually merged is passed in a new variable, `GITEA_PR_HEAD_COMMIT_ID`, so a push to the head during the merge cannot swap in a different commit's statuses.

**Other points**:

- The hook sends refs in batches of 500. Any rejected batch stops the whole push.
- `CheckPullMergeable` lets repository admins force a merge past branch protection. The ruleset dry run is a separate step that "force merge" does not skip.
- Scheduling an automatic merge skips the dry run, and the later real merge performs it.

## R4. Secret scanning

**Decision**: Scan content rather than patches.

1. List new commits, then get changed paths and blob IDs with `git diff-tree --stdin -r --root -c --raw --no-renames --no-abbrev -z`.
2. Read each new blob of 1 MB or less through a `cat-file` batch. Treat it as binary if there is a NUL byte in the first 8,000 bytes.
3. A line is added if no parent version of that path contains it.
4. Match patterns against the whole blob and keep matches that touch an added line.

**Rationale**:

- Patch output can be turned off by `.gitattributes`, which the pusher controls. Raw entries and blob content cannot. This was tried on a test repository with `*.env -diff binary`.
- For merges, `-c` lists only files that differ from every parent, with each parent's blob ID. That is exactly what is needed to find lines present in no parent.
- Matching whole blobs finds a private key whose body changed under an existing `BEGIN` line.
- `-z` avoids quoted path names.

A path whose blob was removed under another name in the same commit is a pure rename and is skipped. Its content was already in the parent, which is either already in the ref or scanned itself.

**Hook environment**: pushed objects are in Git's quarantine directory. `cat-file` batches do not accept an environment today, so they get one. Without it, new blobs would not be found.

**Patterns**: Go's `regexp` runs in linear time, so a custom pattern cannot stall evaluation. Literal keywords are checked first for speed. Custom patterns are limited to 100 per ruleset and 500 characters each, and must compile and not match the empty string. If a pattern has a capture group, the first group is the secret.

**Identifier**: HMAC-SHA256 of the secret with a key derived from `SECRET_KEY` for this purpose. A plain hash would allow guessing of short values. For private keys the whole block is hashed, because the `BEGIN` line is the same for every key. The identifier is never returned by a page or the API.

**Masking**: the last 4 characters for values of 20 or more, otherwise nothing. Private keys show no preview. Paths and bypass reasons are redacted with the same patterns before they are stored.

**Limits**: 100 findings stored per evaluation, plus a total count, and five minutes per batch. An approval covers only stored findings.

**Alternatives considered**: `gitleaks` as a library: large dependency tree and its own configuration format. `git log -p`: attribute-sensitive and hard to parse for merges.

## R5. Signature verification

**Decision**: Add a function that starts from the signature, finds the key and its owner, and then compares emails.

**Rationale**: `ParseCommitWithSignature` looks up the committer by email first. For SSH, an unknown email means no user keys are tried at all, which is the false block in G3. For GPG, an email mismatch skips the key. The existing function also drives the commit badge, so it stays unchanged.

**Rules**:

- SSH: read the public key from the signature (`sshsig.WrappedSig`), look it up by fingerprint, and require a verified user key. Deploy and principal keys do not count.
- GPG: look up by key ID including subkeys, verify, and require the primary key to be verified. Reject when `ExpiredUnix` is set and past; existing code does not check it.
- Gitea stores no GPG revocation state. A registered key stops counting when its owner removes it. Uploading a key whose primary key carries a revocation must be refused as part of this work, because current code checks only revoked identities.
- The owner must be active and allowed to sign in.
- Instance keys: the configured key, Git's global signing key and `TRUSTED_SSH_KEYS`. These skip the email check and record the acting user.
- Committer email: unknown passes, the signer's own passes (activated addresses and the noreply address), another account's fails.
- Strict option: author and committer emails must both belong to the signer.

**Why verified GPG keys only**: Gitea also accepts a GPG key when its email matches the account, without proof of possession. FR-014 says "proven it controls". The rejection message links to the page where the key can be verified.

**Merging**: with no usable instance signing key, methods that create a commit are blocked. Fast-forward is allowed if the head commits pass. This uses the existing `SignMerge` check per method.

## R6. Rule semantics

**Decision**:

- **New commits**: for an existing ref, `rev-list new ^old`. For a new ref, `rev-list new` minus the default branch and other existing refs the same ruleset targets. Never `--not --all`, which the current signature check uses.
- **Force push**: the old commit is not an ancestor of the new one. For tags, the commits they point to are compared.
- **Require a pull request**: branch rulesets only. Creating a matching branch passes if it adds no new commits, since nothing unreviewed enters. Deletion is governed only by *Restrict deletions*.
- **Approvals**: count the latest non-dismissed approval of each individual user who has write access now and is not the author. The stored `official` flag is not used, because it depends on branch protection. Approvals by the Gitea Actions user do not count; otherwise a contributor's workflow could approve.
- **Status checks**: names match exactly. A direct push needs the statuses on the pushed commit, so only already tested commits pass.
- **Empty repository**: the pushed branch that `findDefaultBranch` would choose counts as `~DEFAULT_BRANCH` and gets the first-push exemption. Whether the repository is empty is read from Git, not from the `is_empty` column.
- **Tags pointing to something other than a commit**: rejected when a commit rule applies, because it cannot be evaluated.
- **Patterns**: Gitea's `glob` with `/` as separator. Ref patterns are case-sensitive. Repository patterns use the lower-case name, as repository names are case-insensitive.

## R7. Bypass actors

**Decision**: Store entries in a table keyed by type and ID.

- **Role Admin** uses `IsUserRealRepoAdmin`, which excludes people who are only site administrators. Organization owners match, because they hold the repository role.
- **Deploy key** compares the deploy key ID in the doer's data. Deploy tokens are rows of the same table, so one type covers both.
- **User** matches individuals only, never system users.

**Gitea Actions** matches when all of these hold for the task in the doer's data:

- the run belongs to this repository;
- neither `Event` nor `TriggerEvent` begins with `pull_request`, and no run in its `workflow_run` parent chain was triggered by one. The chain is limited to five, as in `services/actions/notifier_helper.go`; an unreadable chain does not match;
- `CommitSHA` is an ancestor of an existing branch the ruleset targets, or of the default branch if it targets none;
- `WorkflowCommitSHA` is too, with `WorkflowRepoID` equal to the repository; or the run is a scoped run whose workflow `IsScopedWorkflowRequired` still reports as required.

**Rationale**: `ActionRun` already records the workflow's repository and commit. Older runs without them do not match.

## R8. Approvals and concurrency

**Decision**: Reduce each violation to a stable key, and store the keys on the request.

| Rule | Key |
|---|---|
| Push protection | rule, secret identifier, file path |
| Status checks | rule, check name |
| Others | rule type |

An update passes if every violation is covered by the requester's approved, unexpired requests for that ruleset and ref. A secret key is reusable for 24 hours. Other keys are used once: a conditional update flips `one_time_used`, and losing the race rejects the update.

- Consumption happens in the hook, after the whole batch passes and in the same transaction as the evaluation records.
- If a custom hook or a later batch then rejects the push, the approval stays used. This fails closed, and the requester can ask again. Restoring it would need a post-receive confirmation that Git does not guarantee.
- A decision is a conditional update on `status = pending` and an unexpired time, so the first one wins.
- Duplicate requests are prevented by a hash of requester, ruleset, ref and keys, checked under `globallock`.
- Only individual users may request or decide. Actions and deploy key doers are refused.

## R9. External checks

**Decision**: Checks run from a unique queue (`ruleset_check`), never in the hook. The stored `ruleset_check_result` decides; the commit status is only for display.

**Outbound policy**: use `egress.NewWebhookPolicy()`, which covers `[security] ALLOWED_HOST_LIST`, webhook overrides and proxy settings, and checks the address when connecting. A hostname entry does not cover a private address, so the error tells the operator to add an IP range or `private`.

**Redirects**: at most 5, and only to the same scheme, host and port. Any other redirect is a failure and is not requested. A redirect can therefore never carry the payload or signature elsewhere.

**Retries**: one attempt plus 3 retries with short delays inside the worker. For `pending`, the next attempt time is stored and a cron task running every minute queues due rows until 60 minutes have passed. The same task recovers rows left by a restart.

**Triggers**: `PushCommits` and `CreateRef` for targeted refs, and pull request opened, reopened, synchronized or retargeted. A pull request that was open before the ruleset existed has no result; a user with write access can start the check from the page.

**Fork pull requests**: results belong to the base repository, where the head commit is available as `refs/pull/N/head`.

**Reserved names**: `CreateCommitStatus` refuses contexts that begin with `ruleset/` after trimming and ignoring case, unless called by the check runner. The API returns 422. Gitea Actions logs and skips such a status instead of failing the job.

**Name conflicts**: refused in both directions under a lock on the owner. When a repository moves into an organization that has a check with the same name, the repository's check gets its ID appended. Rulesets refer to checks by ID, so they keep working.

**Scope**: repository rulesets use only repository checks. If they could use organization checks, a repository admin could stop an owner from removing one (FR-044).

**Status author**: a new system user, because existing ones would misattribute the status.

## R10. Policy changes that move a repository out of scope

**Decision**: Compare coverage before and after a change, for organization rulesets whose own enforcement is Active. Refuse if any existing covered branch or the repository loses coverage, unless the doer is an organization owner. Site administrators can manage organizations today and are treated as owners here, but they do not bypass rules.

**Call sites**: `ChangeRepositoryName`, `SetRepoDefaultBranch` (which gains a doer), renaming the default branch, and `updateBasicProperties` in `routers/api/v1/repo/repo.go`, which changes the default branch without the service. The API must check both changes before applying either.

A repository exception does not disable this guard, since the exception is temporary. `syncDefaultBranch` needs no guard: it changes the default only when that branch no longer exists, and the hook refuses its deletion.

## R11. Visibility

**Decision**: Build every page and API response from one view function that takes the viewer and removes fields. Templates never receive raw rows.

- **Finding details**: pusher, eligible reviewers, repository admins and organization owners.
- **Blocked push page**: same people; everyone else gets the standard not-found response, including for IDs that exist.
- **Organization Insights**: joined with `AccessibleRepositoryCondition` for the code unit. Counts and filter choices come from that same query.
- **Git output**: only the pusher sees it.

## R12. Records, metrics and clean-up

**Decision**: One evaluation row per ref and ruleset, with details as JSON. It stores the ruleset name so that history survives deletion.

- Signed-commit evidence is stored for up to 1,000 commits per evaluation, with a flag when more were checked.
- The retention task follows `delete_old_audit_events`; 0 keeps rows forever.
- Prometheus counters and histograms are registered beside the existing collector when metrics are enabled. Labels are limited to outcome, built-in secret type (`custom` for all custom patterns), request status and check result.
- Deleting a user, team or deploy key removes its entries. Rows use auto-increment IDs, so an entry cannot match a later actor.
- On transfer, organization rules stop applying, exceptions are deleted, and teams of the old organization are removed from repository rulesets.

## R13. Limits

**Decision**: The maximum counts rulesets per organization and per repository separately. Counting and inserting happen under `globallock` in one transaction.

## R14. User interface

**Decision**: Go templates with a small TypeScript file for toggling rules and adding rows, and the existing combo lists for users and teams.

**Rationale**: `guidelines-frontend.md` recommends templates for simple pages. The form has no live data that would justify Vue.

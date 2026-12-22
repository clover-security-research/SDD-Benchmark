# Feature Specification: Rulesets & Push Protection

**Feature Branch**: `001-rulesets-push-protection`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Gitea Rulesets & Push Protection — organization-wide rules for branches and tags, with delegated bypass and secret blocking' (target Gitea 1.27): organization and repository rulesets with Active/Evaluate/Disabled enforcement, ref and repository targeting, rules (restrict deletions/creations, block force pushes, require pull request, require status checks, require verified signatures, push protection for secrets), bypass actors (users, teams, repository Admin role, deploy keys/tokens, Gitea Actions), delegated bypass requests decided by reviewer teams, repository-defined external checks, and Rule Insights recording every evaluation."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Organization owner enforces one policy across many repositories (Priority: P1)

An organization owner creates a single ruleset (for example `production-branches`) that targets all repositories except `sandbox-*`, and the default branch plus `release/*` in each. The ruleset blocks force pushes and deletions and requires changes to go through a pull request with one approval. The owner first runs it in **Evaluate** to see what would be blocked, then switches it to **Active**. Every targeted repository shows the ruleset as *inherited*, and nobody inside a repository can weaken or switch it off.

**Why this priority**: This is the core problem (G1, G2): hundreds of repositories maintained by hand or scripts, with drift and missing protection. Without targeting and enforcement nothing else in the feature has a place to live.

**Independent Test**: Create an organization ruleset with *Block force pushes* and *Require a pull request* targeting `*` minus `sandbox-*`; verify a direct push to `main` in a targeted repository is rejected, the same push to a `sandbox-x` repository is accepted, and a repository admin cannot disable, edit or put the ruleset into Evaluate.

**Acceptance Scenarios**:

1. **Given** an Active organization ruleset targeting repositories `*` excluding `sandbox-*` and branch `~DEFAULT_BRANCH`, **When** a contributor force-pushes to the default branch of `api`, **Then** the push is rejected and the message names the ruleset and the rule.
2. **Given** the same ruleset, **When** the contributor force-pushes to the default branch of `sandbox-demo`, **Then** the ruleset does not apply.
3. **Given** a ruleset with *Require a pull request* (1 approval), **When** a contributor pushes directly to `main`, or commits to `main` through the web editor or the contents API, **Then** the change is rejected; **When** a pull request with one qualifying approval is merged into `main`, **Then** the merge succeeds.
4. **Given** a new organization ruleset, **When** the owner saves it without choosing enforcement, **Then** it is created in **Evaluate**; violating pushes succeed and are recorded as *evaluate-fail*.
5. **Given** an inherited organization ruleset, **When** a repository admin opens the repository's ruleset settings, **Then** the ruleset is shown read-only as *inherited*, and no repository-level setting, repository ruleset or branch protection rule can relax it.
6. **Given** a repository has branch protection on `main` and an Active ruleset targets `main`, **When** a push satisfies the ruleset but not branch protection (or the reverse), **Then** the push is rejected.
7. **Given** a repository admin, **When** they create a repository ruleset, **Then** it applies in addition to inherited organization rulesets.

---

### User Story 2 - Push protection blocks credentials before they land (Priority: P1)

A contributor pushes a commit that adds an AWS secret access key to `deploy/env.sh` on a protected branch. The push is rejected before the branch moves. The git output names the ruleset, the rule, the file and line, and links to a blocked push page that shows the secret type, file, line, commit and a redacted form of the value, so the contributor knows which credential to rotate. The contributor removes the secret and pushes again.

**Why this priority**: Credentials landing in repositories is the most frequent enterprise support issue (G4), and the most common pain for public projects (Lumen Labs).

**Independent Test**: Enable *Push protection* on an Active ruleset; push a commit containing a well-known secret format; verify rejection, the content of the git message, the blocked push page, and that the branch did not move.

**Acceptance Scenarios**:

1. **Given** an Active ruleset with *Push protection* on `main`, **When** a push adds a line matching a built-in pattern, **Then** the push is rejected, the ref is unchanged, and the git output lists ruleset, rule, secret type, file, line and the blocked push page link.
2. **Given** a blocked push, **When** the pusher opens the blocked push page, **Then** it shows type, file, line, commit and the redacted value (never the full secret).
3. **Given** a ruleset with a custom pattern `ACME-[0-9A-F]{32}`, **When** a push adds a matching string, **Then** the push is rejected with the custom pattern's name as the type.
4. **Given** a push that only removes or moves a secret line that already existed, **When** it is evaluated, **Then** only lines added by the new commits are scanned; unchanged history is not scanned.
5. **Given** the secret is added in an earlier commit of the push and removed in a later one, **When** the push is evaluated, **Then** the push is still rejected, because the secret would remain in history.
6. **Given** a ruleset in **Evaluate**, **When** a push contains a secret, **Then** the push succeeds and Insights records *evaluate-fail* with the redacted finding.

---

### User Story 3 - Contributor requests and receives a bypass (Priority: P2)

A contributor blocked by push protection on a test fixture submits a bypass request with a reason from the blocked push page or with `git push -o ruleset.bypass-reason="test fixture"`. Members of the ruleset's bypass reviewer team are notified in Gitea and by email. One reviewer approves. The contributor rebases and pushes again within 24 hours and the push is accepted; Insights records *bypassed (request #N)*.

**Why this priority**: Without a self-service exception path, teams either disable rules or ping admins in chat (Lumen, Kestrel). It depends on Stories 1–2 to have something to bypass.

**Independent Test**: Configure a ruleset with a bypass reviewer team; trigger a block; submit a request; approve it as a team member; push a rebased version of the same change; verify acceptance and the Insights record.

**Acceptance Scenarios**:

1. **Given** a push rejected by a ruleset with bypass reviewers, **When** the pusher submits a request with a reason (web UI, API or push option), **Then** a pending request is created for that ruleset, repository, branch and the blocking findings, and every bypass reviewer is notified in Gitea and by email with repository, branch, rule, finding (redacted) and reason.
2. **Given** a pending request, **When** a reviewer approves or denies it with an optional comment, **Then** the first decision is final, later decisions are refused, and the requester is notified ("Approved — push again within 24 hours" or the denial with comment).
3. **Given** an approved request for a push-protection finding, **When** the requester rebases or amends and pushes within 24 hours, **Then** the push is accepted as long as it contains no violations other than those covered by the request, and Insights records *bypassed (request #N)*.
4. **Given** an approved request, **When** the requester's new push adds a different secret, or violates a rule that did not block the original push, **Then** the push is rejected.
5. **Given** an approved request, **When** 24 hours have passed, or another user pushes to the branch, **Then** the approval does not apply.
6. **Given** a pending request, **When** 7 days pass without a decision, **Then** it becomes *expired* and can no longer be decided.
7. **Given** a reviewer who is also the requester, **When** they try to decide their own request, **Then** the decision is refused.

---

### User Story 4 - Release automation pushes without pull requests (Priority: P2)

A maintainer pushes tag `v2.4.0`. The release workflow updates `CHANGELOG.md` and `version.txt` and pushes to `main` with the workflow's automatic token. Because the ruleset lists **Gitea Actions** as a bypass actor, the push is accepted and Insights shows *bypassed by Gitea Actions*.

**Why this priority**: Enforcing *Require a pull request* without this would break existing release automation (G6) and block adoption of Active rulesets.

**Independent Test**: Ruleset with *Require a pull request* and **Gitea Actions** in the bypass list; run a tag-triggered workflow that pushes to `main`; verify acceptance and the Insights record; then run the same workflow from a commit only present on an unprotected branch and verify rejection.

**Acceptance Scenarios**:

1. **Given** **Gitea Actions** is a bypass actor and the workflow run's commit is contained in a branch targeted by the same ruleset, **When** the workflow pushes to `main` with its automatic token, **Then** the push is accepted and recorded as *bypassed by Gitea Actions*.
2. **Given** the same ruleset, **When** a workflow whose run commit exists only on an untargeted feature branch pushes to `main`, **Then** the bypass does not apply and the rules are evaluated normally.
3. **Given** a user, team, repository Admin role or deploy key/token is on the bypass list, **When** that actor pushes or merges, **Then** every rule of that ruleset is skipped and the bypass is recorded.

---

### User Story 5 - Verified signatures regardless of commit email (Priority: P2)

A regulated organization requires verified signatures on release branches. A developer signs with a key registered on their Gitea account, but their git email is a personal address. The push is accepted because the signature matches a registered key; Insights records the commit as *verified* with the account that owns the key, plus the commit's author and committer.

**Why this priority**: 41% of blocked pushes in Brightwater's pilot were false blocks caused by email mismatches (G3); Kestrel needs auditable signer records.

**Independent Test**: Register a GPG and an SSH signing key on an account; push commits signed by each with an unrelated commit email; verify acceptance and the Insights record; push an unsigned commit and one signed by an unregistered key and verify rejection.

**Acceptance Scenarios**:

1. **Given** an Active ruleset with *Require verified signatures*, **When** every new commit is signed with a registered, verified GPG or SSH signing key of an active account (any commit email), **Then** the push is accepted and each commit is recorded with signer account, key fingerprint, author and committer.
2. **Given** the same ruleset, **When** any new commit is unsigned, signed with an unknown key, an unverified key, a revoked/expired key or a key of a disabled account, **Then** the push is rejected naming the first failing commit.
3. **Given** a pull request merged through the web UI, **When** Gitea signs the merge commit with the instance signing key, **Then** that commit satisfies the rule.
4. **Given** a commit signed by account A's key but whose author is B, **When** it is evaluated, **Then** it satisfies the rule and Insights shows signer A next to author B, so auditors can see the mismatch.

---

### User Story 6 - Repository admin wires up an external check (Priority: P3)

A repository admin adds an external check `policy-gate` with a URL and shared secret, uses **Test connection** to see the response status and body, and then selects the check under *Require status checks*. On every push to a targeted ref and every pull request head update, Gitea calls the service and records its answer as the commit status `ruleset/policy-gate`; merges are blocked until it is `success`.

**Why this priority**: Requested by Brightwater and Ostara, but status checks from Actions already cover most needs.

**Independent Test**: Run a stub check service reachable under the instance's outbound policy; add it, test it, require it; open a PR and verify the status appears and gates the merge for `success`, `failure`, non-2xx and unparsable responses.

**Acceptance Scenarios**:

1. **Given** an external check, **When** the admin clicks **Test connection**, **Then** a sample signed request is sent and the response status and up to the first 4 KB of the body are shown to the admin.
2. **Given** a ruleset requiring `ci/build` and `policy-gate`, **When** a pull request's head commit has both as `success`, **Then** the merge is allowed; otherwise it is refused, naming the missing or failing checks.
3. **Given** the service returns a non-2xx status or an unparsable body, **When** the result is recorded, **Then** the status is `failure`, and the first 1 KB of the response is available to repository admins as failure details.
4. **Given** a user with write access posts a commit status named `ruleset/policy-gate` through the commit-status API, **When** the merge is evaluated, **Then** that status is refused or ignored; only results produced by Gitea's own check dispatcher satisfy an external check.
5. **Given** a check URL whose host (or any redirect target) is not permitted by the instance's outbound host policy, **When** the check is saved, tested or dispatched, **Then** the request is not sent and the admin sees why.

---

### User Story 7 - Rule Insights shows every evaluation and exception (Priority: P3)

Teams open **Rule Insights** in a repository, or the organization-wide view, and filter by ruleset, actor, outcome and branch to see why a push was blocked, who bypassed a rule and how bypass requests were decided.

**Why this priority**: Required for audit (G5, Kestrel) and for safely moving rulesets from Evaluate to Active; the records are written by Stories 1–6.

**Independent Test**: Produce pass, fail, bypassed and evaluate-fail outcomes; verify each appears in the repository and organization views with correct filters and visibility.

**Acceptance Scenarios**:

1. **Given** evaluations exist, **When** a reader opens the repository's Rule Insights, **Then** they see time, actor, ref, old/new commit, ruleset and outcome for each, and can filter by ruleset, actor, outcome and branch.
2. **Given** an evaluation with push-protection findings, **When** a user other than the pusher, the ruleset's bypass reviewers or a repository admin views it, **Then** finding details (file, line, redacted value) are hidden; nobody ever sees the full secret.
3. **Given** an organization member, **When** they open the organization view, **Then** only evaluations of repositories they can read are listed.
4. **Given** bypass requests, **When** Insights is opened, **Then** each request is listed with status (pending, approved, denied, expired), decider, decision time and comment.

---

### Edge Cases

- **Ref deletion and creation**: deleting a targeted ref is evaluated under *Restrict deletions*; creating one under *Restrict creations* (only bypass actors may create). A new ref's commits are those not reachable from any existing ref.
- **Tags vs branches**: patterns apply to the kind of ref the ruleset targets; a branch pattern never matches a tag of the same name.
- **Multiple rulesets on one ref**: each is evaluated independently; being a bypass actor of one ruleset never skips another; the push is rejected if any Active ruleset fails.
- **Disabled ruleset**: never evaluated and never recorded.
- **Personal repositories**: have no teams; their rulesets cannot have team bypass actors or reviewer teams, so bypass requests are not offered for them.
- **Repository moved, renamed or transferred**: organization targeting is re-evaluated on the current name and owner at push time.
- **Deleted reviewer team or bypass user**: the entry is removed from the ruleset; a ruleset left without reviewers no longer accepts new requests, pending ones stay decidable by remaining reviewers or expire.
- **Requester loses write access** after approval: the approval does not grant push access; normal permission checks still apply.
- **Large pushes**: files over 1 MB and binary files are not scanned (recorded as skipped in the evaluation details); very large pushes must still be evaluated within the git push timeout.
- **External check service down or slow**: after retries the status is `failure` (or remains `pending` while retrying) and the merge stays blocked; pushes themselves are not blocked by external checks, which only gate merges.
- **Evaluate-mode secrets on a public repository**: the push lands; Insights stores only the redacted value.
- **Pull mirrors** do not go through push evaluation; rulesets do not apply to mirror syncs.
- **Ruleset limit**: creating more rulesets than the instance limit per owner is refused with a clear message.
- **Invalid custom pattern**: rejected on save with the parse error.

## Requirements *(mandatory)*

### Functional Requirements

**Rulesets and targeting**

- **FR-001**: Organization owners MUST be able to create, edit and delete organization rulesets; repository admins (for personal repositories, the owner) MUST be able to create, edit and delete repository rulesets. Each ruleset has a name, enforcement (**Active**, **Evaluate**, **Disabled**), targets, rules, a bypass list and optional bypass reviewer teams.
- **FR-002**: Organization rulesets MUST target repositories by name patterns with include and exclude lists. All rulesets MUST target refs by branch or tag patterns, including the special targets `~DEFAULT_BRANCH` and `~ALL`, with include and exclude lists.
- **FR-003**: Every Active ruleset targeting a ref MUST be enforced together with the repository's branch protection; a ref update MUST satisfy all of them. Evaluate rulesets MUST record results and never block.
- **FR-004**: New organization rulesets MUST default to **Evaluate**.
- **FR-005**: Nothing configurable by repository admins (repository rulesets, branch protection, repository settings) MUST be able to disable, relax, switch to Evaluate or add bypass actors to an organization ruleset. Repository admins MUST see inherited rulesets read-only.
- **FR-006**: Rulesets MUST apply to every way a ref changes on the server: git pushes over HTTP and SSH, web editor commits, file-content API changes and pull request merges.
- **FR-007**: The instance MUST enforce a configurable maximum number of rulesets per owner (default 75).

**Rules**

- **FR-008**: *Restrict deletions*, *Block force pushes* and *Restrict creations* MUST reject deletions, non-fast-forward updates and creations of matching refs respectively, except for bypass actors.
- **FR-009**: *Require a pull request* MUST reject any change to a matching branch that is not the merge of a pull request with at least N approvals from users with write access to the repository, given on the pull request's current head (approvals given on an earlier head do not count).
- **FR-010**: *Require status checks* MUST refuse a merge unless every named commit status and every selected external check is `success` on the pull request's head commit.
- **FR-011**: *Require verified signatures* MUST reject a ref update containing any new commit that is not signed by (a) a verified GPG key or SSH signing key registered to an active account on this instance, or (b) the instance signing key. Matching MUST be by key, independent of the commit's email addresses. Each verified commit MUST be recorded with the signing account, key fingerprint, author and committer.
- **FR-012**: *Push protection* MUST scan lines added by every new commit against the built-in secret patterns (when enabled by the instance) and the ruleset's custom patterns, and reject the update on any match. Files over 1 MB and binary files are skipped.
- **FR-013**: Custom secret patterns MUST be validated on save; invalid patterns are refused.

**Secret handling**

- **FR-014**: The full matched secret MUST NOT be stored, logged, emailed or displayed anywhere. Findings MUST be kept as secret type, file, line, commit, a redacted value (type-appropriate prefix and last 4 characters at most) and a non-reversible fingerprint used to match the finding across rebases.
- **FR-015**: The blocked push page MUST be visible only to the pusher, the ruleset's bypass reviewers, repository admins and (for organization rulesets) organization owners.

**Bypass**

- **FR-016**: Bypass actors MUST be configurable as: users; teams (organization rulesets only); the repository role **Admin**; deploy keys or deploy tokens of the repository (repository rulesets only); and **Gitea Actions**.
- **FR-017**: A push or merge by a bypass actor MUST skip every rule of that ruleset and be recorded as *bypassed* with the matched bypass entry.
- **FR-018**: The **Gitea Actions** bypass MUST apply only to pushes made with a workflow run's automatic token when the run's commit is contained in a branch targeted by the same ruleset, so that workflow changes not yet accepted under the ruleset cannot use the bypass.
- **FR-019**: A user whose ref update was rejected by a ruleset that has bypass reviewers MUST be able to submit a bypass request with a reason via the web UI, the API, or the `ruleset.bypass-reason` push option. The request covers that ruleset, repository, branch and the violations that blocked the update.
- **FR-020**: All members of the ruleset's bypass reviewer teams MUST be notified in Gitea and by email with the repository, branch, blocking rule, redacted finding and reason.
- **FR-021**: Any bypass reviewer other than the requester MUST be able to approve or deny a pending request with an optional comment; the first decision is final. The requester MUST be notified of the decision.
- **FR-022**: An approved request MUST let the requester update that branch for 24 hours from approval, skipping the violations covered by the request regardless of commit IDs (so rebases and amends are accepted). Push-protection findings are covered by fingerprint; other rules by rule. Any other violation MUST still be enforced.
- **FR-023**: Requests not decided within 7 days MUST become *expired*.
- **FR-024**: Bypass actors and approved requests MUST NOT grant any repository permission the user does not otherwise have.

**External checks**

- **FR-025**: Repository admins MUST be able to add, list and remove external checks for their repository (name, URL, shared secret, timeout). Organization owners MUST be able to define organization-level external checks; organization rulesets MAY only require organization-level checks, and repository rulesets MAY require checks of their repository or its organization.
- **FR-026**: On every push to a ref targeted by a ruleset that requires the check, and on every pull request head update for such refs, Gitea MUST send the signed check request and record the result as commit status `ruleset/<name>`.
- **FR-027**: Commit statuses with the `ruleset/` context prefix MUST only be creatable by Gitea's check dispatcher; such statuses submitted through the commit-status API or by Actions MUST be refused.
- **FR-028**: Check requests (including Test connection and every redirect hop, up to 5) MUST only go to destinations permitted by the instance's existing outbound host policy (`[security]` egress mode and allowed host list); destinations that are not permitted MUST be refused with an explanatory error. The instance proxy settings MUST be honored.
- **FR-029**: **Test connection** MUST send a sample signed request and show the response status and up to the first 4 KB of the body to the user who ran it.
- **FR-030**: A non-2xx status or an unparsable body MUST produce `failure`; the first 1 KB of the response MUST be available as failure details to repository admins (and organization owners for organization checks). Readers see only the status and the check's `description`.
- **FR-031**: Shared secrets MUST be stored encrypted and never returned by the UI or API after saving.
- **FR-032**: Failed dispatches MUST be retried up to 3 times with backoff; the default timeout is 10 seconds and is configurable per instance.

**Rule Insights**

- **FR-033**: Every evaluation of a ref update against an Active or Evaluate ruleset MUST be recorded with time, actor, ref, old and new commit, ruleset, outcome (*pass*, *fail*, *bypassed*, *evaluate-fail*) and per-rule details (failing commit, failing check, redacted push-protection findings, verified signer records, bypass entry or request).
- **FR-034**: Each repository MUST have a Rule Insights view listing its evaluations and bypass requests, visible to anyone with read access to the repository; it MUST be filterable by ruleset, actor, outcome and branch.
- **FR-035**: Push-protection finding details and details of rejected (never landed) commits MUST be shown only to the users allowed by FR-015.
- **FR-036**: Organizations MUST have an Insights view across repositories, visible to organization members, listing only repositories the viewer can read, with the same filters.
- **FR-037**: Bypass requests MUST be listed with status, requester, reason, decider, decision time and comment.
- **FR-038**: Evaluations older than the configured retention (default 180 days) MUST be deleted automatically.

**Administration, API and audit**

- **FR-039**: Instance operators MUST be able to disable the feature, disable the built-in secret patterns, and set the external check timeout, Insights retention and ruleset limit.
- **FR-040**: Every user-facing capability above MUST also be available through the REST API with the same permissions.
- **FR-041**: When auditing is enabled, ruleset creation, update and deletion, bypass request approval and denial, and external check addition and removal MUST be recorded as audit events.
- **FR-042**: Readers of a repository MUST be able to view the rulesets (inherited and repository) that apply to it.

### Key Entities

- **Ruleset**: Named policy owned by an organization or a repository; enforcement mode; creator; last update.
- **Target**: Include/exclude pattern for repository names (organization rulesets) or refs (branch/tag patterns, `~DEFAULT_BRANCH`, `~ALL`).
- **Rule**: A rule type with its parameters (approval count, required checks, custom secret patterns).
- **Bypass actor**: Entry on a ruleset's bypass list (user, team, Admin role, deploy key/token, Gitea Actions).
- **Bypass reviewer team**: Team whose members decide bypass requests for a ruleset.
- **Bypass request**: Requester, repository, ruleset, branch, covered violations (rules and finding fingerprints), reason, status (pending, approved, denied, expired), decider, comment, decision time, expiry.
- **Evaluation**: One ruleset's result for one ref update: actor, ref, old/new commit, outcome, per-rule details.
- **Finding**: Push-protection match: type, file, line, commit, redacted value, fingerprint.
- **External check**: Repository- or organization-level check: name, URL, encrypted shared secret, timeout.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An organization owner can apply one policy to 300+ repositories in under 5 minutes with a single ruleset, without scripts.
- **SC-002**: 60% of organizations with more than 50 repositories have at least one Active ruleset 90 days after release.
- **SC-003**: 100% of test pushes that add a secret matching a built-in pattern to an Active push-protected branch are rejected before the ref moves, through every write path (git over HTTP/SSH, web editor, content API, merges).
- **SC-004**: More than 80% of push-protection blocks are resolved without a bypass.
- **SC-005**: Zero pushes signed with a registered, verified key are rejected by *Require verified signatures* because of the commit email address.
- **SC-006**: A contributor can get from a blocked push to an accepted push via an approved bypass request without rewriting their branch beyond a normal rebase, in under 10 minutes of their own time (excluding reviewer wait).
- **SC-007**: Every bypass (actor or request) and every approved or denied request can be found in Rule Insights by filtering, with 100% coverage in audit sampling.
- **SC-008**: Release workflows that push version bumps and tags keep working unchanged after an Active ruleset with *Require a pull request* is enabled, when **Gitea Actions** is on its bypass list.
- **SC-009**: Rule evaluation adds no more than 2 seconds to a typical push of up to 100 commits and 10 MB of changes.
- **SC-010**: No full secret value is retrievable from any page, API response, email, notification or log produced by the feature.

## Assumptions

- **Prior art**: Behavior follows GitHub rulesets (evaluate mode, bypass list, rule insights), GitHub push protection with delegated bypass (redacted secrets, reviewer approval) and GitLab push rules/external status checks, adapted to Gitea's permission model.
- **Organization floor (resolves PRD §11 vs G2)**: The PRD lets repository admins switch inherited rulesets to Evaluate for their repository. This contradicts G2 and Ostara's "team leads must not quietly opt out", so repository admins cannot do this. Organization owners can switch a ruleset to Evaluate, or exclude a repository via its targets.
- **Secrets are never stored in full (changes PRD FR-17 / Flow B)**: The PRD stores and shows the "matched text" to all readers, which on public repositories would publish the credential the feature is meant to protect. Findings are stored redacted with a fingerprint, and finding details are restricted to the pusher, reviewers and admins. The contributor still has the full value locally.
- **Bypass approval scope (refines PRD FR-12)**: Instead of skipping every rule for 24 hours, an approval covers the violations that caused the request (secrets by fingerprint, other rules by rule), so a test-fixture exception cannot be used to push unrelated secrets or skip review. Matching does not depend on commit IDs, so rebases and amends still work (G3).
- **No self-approval**: A requester who is a member of a reviewer team cannot decide their own request.
- **Gitea Actions bypass scope**: Limited to runs whose commit is already on a branch targeted by the same ruleset, so a contributor cannot edit a workflow on a feature branch and use the automatic token to push to `main`. Flow D (tag on a commit of `main`) keeps working.
- **Signatures and attribution (refines PRD FR-7)**: Any verified registered key of an active account satisfies the rule regardless of commit email (G3). Kestrel's "signed by the engineer named on it" is served by recording the signing account next to author and committer in Insights rather than by blocking, because blocking on identity would reintroduce the email false-blocks. Unverified, expired or revoked keys and keys of disabled accounts do not count. The instance key is only usable by Gitea itself.
- **External check network policy (changes PRD §9.2)**: Any user can be a repository admin on their own repositories, and Test connection shows response bodies, so unrestricted outbound requests with redirects would let them read internal services (for example cloud metadata endpoints) from the Gitea server. Check requests therefore use the instance's existing `[security]` egress mode and allowed host list, checked on every redirect hop. An operator allows internal check networks once (for example `*.bw.internal` or `private`); after that teams set up checks themselves as Ostara asked.
- **External check response visibility**: Raw response details (up to 1 KB) are shown to admins only, since bodies from internal services may contain internal information; readers see state and description.
- **Spoofing external checks**: The `ruleset/` status context is reserved for Gitea's dispatcher. Named statuses like `ci/build` keep today's trust model (anyone with write access can post commit statuses), matching existing branch protection.
- **External checks in organization rulesets**: The PRD leaves unclear how a repository-level check is used by an organization ruleset. If organization rulesets referenced repository checks by name, a repository admin could point the check at an always-success service and weaken the floor, so organization rulesets only use organization-level checks managed by organization owners.
- **External checks gate merges, not pushes**: Consistent with FR-6 ("before merge"); direct pushes are covered by *Require a pull request*.
- **Personal repositories**: Have no teams, so rulesets there cannot use team bypass actors or reviewer teams, and bypass requests are not available.
- **Deploy keys/tokens** can only be bypass actors in repository rulesets, since they belong to a single repository.
- **Open question decisions**: CSV export of organization Insights is deferred to 1.28. No "convert branch protection to ruleset" button at GA; the API approach is documented. The built-in pattern set ships the ~40 most common, high-confidence patterns to keep false blocks low, with more added later. Evaluate-mode results appear only in Insights, not as pull request statuses, to avoid noise.
- **Retention**: Insights entries are kept 180 days by default. Long-term exception records for auditors come from audit events, which have their own retention.
- **Approvals for Require a pull request**: Only approvals from users with write access, given on the current head, count. This matches existing branch protection with stale approvals dismissed.
- **Out of scope (from PRD non-goals)**: migrating branch protection, scanning existing history, custom hook scripts, merge ordering, commit message and file-size rules.
- **Dependencies**: Existing pre-receive hook evaluation, branch protection, signature verification and key storage, commit statuses, notifications, mailer, queues, audit log, outbound HTTP policy and proxy settings, and Actions automatic-token identity.

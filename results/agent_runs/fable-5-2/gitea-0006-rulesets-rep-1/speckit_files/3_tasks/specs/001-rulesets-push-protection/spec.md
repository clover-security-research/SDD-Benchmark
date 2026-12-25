# Feature Specification: Rulesets & Push Protection

**Feature Branch**: `001-rulesets-push-protection`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Gitea Rulesets & Push Protection — organization-wide rules for branches and tags, with delegated bypass and secret blocking" (PRD, approved for build, target release Gitea 1.27)

## Overview

Rulesets let an organization owner define once how branches and tags across many repositories may change: which branches need a pull request, which checks must pass, whether commits must be signed, and whether pushes containing credentials are blocked. Repository admins can add their own rulesets on top. Named people, teams and automation can bypass a ruleset, a blocked contributor can ask a reviewer team for an exception, and every evaluation is recorded in Rule Insights.

Rulesets sit next to the existing per-repository branch protection. Both apply; a change must satisfy both.

Where the PRD's goals conflict with each other or with the safety of the instance, this specification picks one side. Each such decision is listed under [Decisions that differ from the PRD](#decisions-that-differ-from-the-prd) and needs confirmation from the PM before planning is final.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - One policy for many repositories (Priority: P1)

An organization owner creates a ruleset named `production-branches`, targets all repositories except `sandbox-*`, targets the default branch and `release/*`, and turns on *Require a pull request* (1 approval), *Block force pushes* and *Restrict deletions*. Once the ruleset is Active, every targeted repository enforces it, and nobody inside a repository can switch it off.

**Why this priority**: This is the core of the feature (G1, G2). Without it, organizations keep copying branch protection by hand.

**Independent Test**: Create an organization ruleset targeting two of three repositories, then attempt a direct push, a force push and a branch deletion in each repository as a contributor and as a repository admin.

**Acceptance Scenarios**:

1. **Given** an Active organization ruleset with *Require a pull request* targeting `main` in repository A, **When** a contributor pushes directly to `main` in A, **Then** the push is rejected and the message names the ruleset and the rule.
2. **Given** the same ruleset, **When** a pull request with the required approvals is merged into `main`, **Then** the merge succeeds.
3. **Given** the same ruleset excludes `sandbox-*`, **When** a contributor pushes directly to `main` in `sandbox-demo`, **Then** the push is not affected by the ruleset.
4. **Given** an Active organization ruleset applies to repository A, **When** a repository admin of A opens the repository's ruleset settings, **Then** the ruleset is shown as inherited and offers no control to edit, disable, downgrade or delete it.
5. **Given** an Active organization ruleset with *Restrict deletions* on `release/*`, **When** a contributor deletes `release/1.0` from the web interface, through the API or with git, **Then** every attempt is rejected.
6. **Given** a ruleset in Evaluate mode, **When** a push violates one of its rules, **Then** the push is accepted and the violation is recorded in Rule Insights.
7. **Given** a repository has both branch protection and an Active ruleset on `main`, **When** a push satisfies one but not the other, **Then** the push is rejected.

---

### User Story 2 - Credentials are blocked at push time (Priority: P1)

A contributor pushes a commit to `main` that adds a cloud access key to `deploy/env.sh`. The push is rejected before the branch moves. The git output names the ruleset, the rule, the file and the line, and links to a blocked push page that tells the contributor which credential was found and where.

**Why this priority**: Leaked credentials are the most frequent support escalation behind this feature (G4), and this story delivers value even with a single repository ruleset.

**Independent Test**: With *Push protection* active on a branch, push commits containing a sample of each built-in secret type and a commit containing none.

**Acceptance Scenarios**:

1. **Given** *Push protection* is Active on `main`, **When** a push adds a line matching a built-in secret pattern, **Then** the push is rejected, the branch is unchanged, and the git output shows ruleset, rule, secret type, file, line and a link to the blocked push page, without printing the secret.
2. **Given** a rejected push, **When** the pusher opens the blocked push page, **Then** they see the secret type, file, line, commit and a masked preview of the value that is enough to recognise which credential to rotate.
3. **Given** a rejected push, **When** someone who is not the pusher, a repository admin, an organization owner or a bypass reviewer of the ruleset opens the blocked push page, **Then** they are refused.
4. **Given** a ruleset with a custom pattern, **When** a push adds a line matching it, **Then** the push is rejected like a built-in match.
5. **Given** *Push protection* is Active, **When** a push only removes a line containing a secret or leaves it unchanged, **Then** the push is accepted.
6. **Given** a branch that is not targeted contains a commit with a secret, **When** that branch is merged into a targeted branch, **Then** the merge is rejected.

---

### User Story 3 - Bypass actors and release automation (Priority: P2)

An organization owner adds the team `release-managers` and **Gitea Actions** to the bypass list. A release manager can push a hotfix directly. When a maintainer pushes tag `v2.4.0`, the release workflow already on `main` updates the changelog and version file and pushes to `main` without a pull request. Both are recorded as bypasses.

**Why this priority**: Without a bypass list, an Active ruleset breaks existing release automation (G6) and leaves no route for emergencies.

**Independent Test**: Add a user, a team, a deploy key and Gitea Actions to a bypass list and push as each of them and as someone not on the list.

**Acceptance Scenarios**:

1. **Given** a team is on a ruleset's bypass list, **When** a member with write access pushes a change that violates the ruleset, **Then** the push is accepted and Rule Insights records it as *bypassed* with the actor and the bypass entry that matched.
2. **Given** Gitea Actions is on the bypass list, **When** a workflow whose definition is already on a branch the ruleset protects pushes with its automatic token, **Then** the push is accepted and recorded as *bypassed by Gitea Actions* with the workflow run.
3. **Given** Gitea Actions is on the bypass list, **When** a contributor adds or edits a workflow on an unprotected branch or in a pull request and that workflow pushes to a protected branch, **Then** the push is evaluated like the contributor's own push and is not bypassed.
4. **Given** a user is on the bypass list of ruleset X only, **When** they push a change that violates ruleset Y or the repository's branch protection, **Then** the push is rejected.
5. **Given** a user on the bypass list has no write access to a repository, **When** they push, **Then** the push is refused as before; the bypass list grants no access.

---

### User Story 4 - Requesting and granting an exception (Priority: P2)

A contributor's push is blocked because a test fixture looks like a credential. From the blocked push page, or with a push option, they submit a bypass request with a reason. The members of the ruleset's bypass reviewer team are notified, one of them approves, and the contributor pushes again within 24 hours — after a rebase if needed — without redoing the branch.

**Why this priority**: Delegated bypass replaces ad-hoc requests to admins and is what makes push protection workable for large contributor bases, but the feature is usable without it.

**Independent Test**: Trigger a blocked push, submit a request, decide it as a reviewer, and push again inside and outside the validity window.

**Acceptance Scenarios**:

1. **Given** a push was rejected by a ruleset that has bypass reviewers, **When** the pusher submits a request with a reason, **Then** the request is created as pending and every member of the reviewer teams receives a notification and an email with repository, branch, rule, secret type, file, line and reason — and no part of the secret value.
2. **Given** a pending request, **When** a reviewer approves it, **Then** the requester is told it is approved and valid for 24 hours, and later decisions on the same request are refused.
3. **Given** an approved request for a push-protection finding, **When** the requester rebases or amends and pushes the same finding to the same branch within 24 hours, **Then** the push is accepted and Rule Insights records *bypassed (request #N)*.
4. **Given** an approved request for a push-protection finding, **When** the requester's push also contains a different secret, or violates another rule of the ruleset, **Then** the push is rejected for that other violation.
5. **Given** an approved request, **When** another user pushes the same content, or the requester pushes to a different branch, or pushes after 24 hours, **Then** the request does not apply.
6. **Given** a requester is a member of the reviewer team, **When** they try to decide their own request, **Then** they are refused.
7. **Given** a pending request, **When** 7 days pass without a decision, **Then** it expires and can no longer be approved.
8. **Given** a ruleset without bypass reviewers, **When** a push is rejected, **Then** no request can be submitted.

---

### User Story 5 - Rule Insights (Priority: P2)

A repository admin wants to know why a colleague's push was blocked and who went around a rule last month. They open the Rule Insights tab, filter by ruleset, actor, outcome and branch, and open an entry to see which rule failed and why. An organization owner sees the same across repositories.

**Why this priority**: Insights makes Evaluate mode useful and provides the record of exceptions auditors ask for (G5).

**Independent Test**: Produce one evaluation of each outcome and confirm each appears with the right details for viewers of different access levels.

**Acceptance Scenarios**:

1. **Given** pushes that passed, failed, were bypassed and failed in Evaluate mode, **When** a viewer opens Rule Insights, **Then** each appears with time, actor, ref, old and new commit, ruleset and outcome.
2. **Given** a failed evaluation, **When** the viewer opens it, **Then** it shows which rule failed and the failing commit or check.
3. **Given** a push-protection finding, **When** a viewer who is not the actor, a repository admin, an organization owner or a bypass reviewer of that ruleset opens the entry, **Then** they see that push protection failed but not the file, line or masked preview.
4. **Given** bypass requests exist, **When** a viewer opens Rule Insights, **Then** the requests are listed with status, decision, decider and time.
5. **Given** an organization member without access to a private repository, **When** they open the organization view, **Then** no entry of that repository is shown or counted.
6. **Given** any role, **When** they try to edit or delete an Insights entry, **Then** there is no way to do so.

---

### User Story 6 - Verified signatures (Priority: P3)

A compliance-driven team requires every new commit on release branches to be signed. Developers whose key carries a different email than the one in their git configuration are no longer blocked as long as the commit's email is one they have verified on their account, and the record shows which account signed each commit.

**Why this priority**: Valuable for regulated customers; the existing branch-protection signing option remains available meanwhile.

**Independent Test**: Push commits that are unsigned, signed with a registered key under various committer emails, signed with an unregistered key, and created by the instance.

**Acceptance Scenarios**:

1. **Given** *Require verified signatures* is Active, **When** a push contains an unsigned commit or one signed with a key not registered on the instance, **Then** the push is rejected and the message names the commit.
2. **Given** a developer's signing key lists only their work email, **When** they push a commit whose committer email is their noreply address or another address verified on their account, **Then** the commit satisfies the rule.
3. **Given** a commit signed with user A's registered key, **When** its committer email is verified on user B's account or on no account, **Then** the commit does not satisfy the rule and the message says which account signed it and that the committer email must be verified on that account.
4. **Given** a commit created and signed by the instance (web edit, merge), **When** it is evaluated, **Then** it satisfies the rule.
5. **Given** a signed commit passes, **When** it is viewed in Rule Insights, **Then** the entry shows the account that owns the signing key.

---

### User Story 7 - External checks (Priority: P3)

A repository admin registers their team's policy service as an external check with a name, URL and shared secret, tests the connection, and selects it under *Require status checks*. Pull requests cannot merge until the service reports success for the head commit.

**Why this priority**: Depends on rulesets and status-check rules being in place; customers can use ordinary commit statuses in the meantime.

**Independent Test**: Register a check against a test service that returns success, failure, an error and a redirect, and observe the status and merge behaviour.

**Acceptance Scenarios**:

1. **Given** an external check `policy-gate` is required by an Active ruleset, **When** a pull request head is updated, **Then** the service receives a signed request and its answer appears as status `ruleset/policy-gate` on the head commit.
2. **Given** the service answers `failure`, an error status or an unreadable body, or does not answer in time after retries, **When** someone tries to merge, **Then** the merge is rejected.
3. **Given** a check URL that resolves to an address the instance's outbound request policy does not permit, **When** the admin saves it, tests it, or a redirect leads to it, **Then** no request is sent to that address and the admin sees that the destination is not allowed.
4. **Given** a required external check, **When** a contributor tries to report `ruleset/policy-gate` as successful through the commit status interface or from a workflow, **Then** the attempt is refused.
5. **Given** an organization ruleset requires an external check, **When** a repository admin defines, edits or deletes a repository check of the same name, **Then** the organization's requirement is unaffected.
6. **Given** a saved check, **When** anyone views it afterwards, **Then** the shared secret is never shown again.

---

### User Story 8 - Repository rulesets and transparency (Priority: P3)

A repository admin adds a ruleset for their own repository on top of the inherited ones. Anyone who can read the repository can see which rulesets apply to it.

**Why this priority**: Repository-level rules largely overlap with branch protection; the new value is mainly the shared model and visibility.

**Independent Test**: Create a repository ruleset as an admin; view the ruleset list as a reader and as an anonymous visitor of a public repository.

**Acceptance Scenarios**:

1. **Given** a repository admin, **When** they create a repository ruleset, **Then** it is enforced in addition to inherited rulesets and branch protection.
2. **Given** a reader, **When** they open the repository's rulesets, **Then** they see each applicable ruleset's name, origin (inherited or repository), enforcement, targeted refs and rules, and not its bypass list, bypass reviewers, repository targeting, custom secret patterns or external check addresses.
3. **Given** a user without admin access, **When** they try to create, edit or delete a repository ruleset or external check, **Then** they are refused.

---

### Edge Cases

- **Ref changes that are not git pushes**: branch and tag creation, deletion and rename from the web interface and API, release tag creation and deletion, pull request merges, web edits and file changes through the API must be evaluated the same as a push. Today not all of these pass through the same server-side check, so coverage of each path must be verified rather than assumed.
- **Mirror synchronisation** updates refs on behalf of the system; rulesets are not evaluated for pull-mirror syncs, and the mirror cannot be pushed to otherwise.
- **Branch rename** counts as deleting the old name and creating the new one.
- **Default branch changes**: `~DEFAULT_BRANCH` follows the repository's current default branch. Organization owners who need a fixed branch protected regardless of repository settings name it explicitly; the ruleset form says so.
- **Repository transfer or rename**: organization rulesets apply by current owner and current name; a repository moved into an organization is covered immediately, one moved out is no longer covered. Insights history stays with the repository.
- **New branch or tag**: only commits not already in the repository are evaluated by the signature and push-protection rules.
- **Push to several refs at once**: each ref is evaluated on its own; one rejection rejects the whole push, as today.
- **Files skipped by the scanner** (binary, or larger than 1 MB) are not scanned; an evaluation that skipped files says so in Insights.
- **Evaluation cannot complete** (internal error, or scanning exceeds its limits): an Active ruleset rejects the change with a message saying the rules could not be evaluated; an Evaluate ruleset records the error and lets it through.
- **Status-check rules and direct pushes**: required checks gate merges only. A direct push cannot have checks yet, so branches that need checks also need *Require a pull request*.
- **Required external check missing** (deleted, never defined for this repository): the requirement counts as not satisfied.
- **Instance commit signing off**: with *Require verified signatures*, merges and web edits that produce unsigned commits are rejected with a message explaining why.
- **Ruleset deleted or disabled** while requests are pending or approved: those requests no longer apply; past Insights entries and requests remain visible.
- **Bypass list entry removed** (user leaves team, deploy key deleted): the bypass stops at the next evaluation. A deploy key recreated with the same name does not match the old entry.
- **Reviewer team has no members, or the requester is its only member**: the request stays pending until it expires; the requester is told nobody else can decide it.
- **Repeated requests**: a requester has at most one pending request per ruleset and branch; submitting again updates it without re-notifying reviewers.
- **Personal repositories** have no teams, so team bypass entries and bypass reviewers are not offered there.
- **Feature switched off by the operator**: rulesets are not evaluated and their screens are hidden; stored rulesets and history are kept.

## Requirements *(mandatory)*

### Functional Requirements

#### Rulesets and targeting

- **FR-001**: Organization owners MUST be able to create, edit and delete organization rulesets; repository admins (for personal repositories, the owner) MUST be able to create, edit and delete rulesets of their repository. Nobody else can.
- **FR-002**: A ruleset MUST have a name unique within its owner or repository, an enforcement state (Active, Evaluate, Disabled), ref targets, rules, a bypass list and optional bypass reviewer teams.
- **FR-003**: Organization rulesets MUST target repositories by name patterns with include and exclude lists. All rulesets MUST target branches or tags by pattern, including "default branch" and "all".
- **FR-004**: New organization rulesets MUST default to Evaluate.
- **FR-005**: Every Active ruleset that targets a ref MUST apply together with the repository's branch protection; a change is accepted only if it satisfies all of them. A ruleset in Evaluate MUST record results and never block. A Disabled ruleset is not evaluated.
- **FR-006**: Nothing configurable inside a repository MUST be able to edit, disable, downgrade, delete or exempt the repository from an organization ruleset. Only organization owners can change how an organization ruleset applies to a repository.
- **FR-007**: Rulesets MUST be evaluated for every way a targeted branch or tag can be created, updated or deleted by a user, key, token or workflow — git over any transport, web interface, API, pull request merge and release management.
- **FR-008**: The number of rulesets per organization or repository MUST be limited by an operator setting (default 75).

#### Rules

- **FR-009**: *Restrict deletions* MUST reject deletion of matching refs. *Block force pushes* MUST reject non-fast-forward updates of matching refs. *Restrict creations* MUST reject creation of matching refs.
- **FR-010**: *Require a pull request* MUST reject every change to a matching branch that is not the merge of a pull request with at least the configured number of approvals. Approvals count as they do for branch protection.
- **FR-011**: *Require status checks* MUST reject a merge unless every listed commit status and external check is successful on the pull request's head commit.
- **FR-012**: *Require verified signatures* MUST reject a change unless every new commit carries a signature that verifies against (a) a signing key registered to an active account on the instance, where the commit's committer email is a verified address or the noreply address of that same account, or (b) the instance's own signing key. The committer email does not need to be one listed on the key.
- **FR-013**: *Push protection* MUST scan the lines added by every new commit against the built-in secret patterns (cloud provider keys; Gitea, GitHub and GitLab tokens; npm and PyPI tokens; private key blocks; Slack and Stripe keys) and the ruleset's custom patterns, and reject the change on any match that is not covered by an approved exception.
- **FR-014**: Operators MUST be able to turn the built-in patterns off instance-wide. The number and length of custom patterns per ruleset MUST be limited, and an invalid pattern MUST be refused when the ruleset is saved.
- **FR-015**: A rejection MUST tell the pusher which ruleset and rule rejected the change and what to do next. For push protection it MUST include secret type, file, line and a link to the blocked push page, and MUST NOT include the secret.

#### Secret handling

- **FR-016**: The system MUST NOT store, display, email, log or return through any interface the full value of a detected secret. It keeps the type, file, line, commit, a masked preview and a non-reversible fingerprint used to recognise the same finding again.
- **FR-017**: The blocked push page and the file, line and masked preview of any finding MUST be visible only to the actor of that push, admins of the repository, owners of the organization and bypass reviewers of the ruleset concerned.

#### Bypass

- **FR-018**: A bypass list entry MUST be one of: a user; a team (organization-owned repositories and organization rulesets); the repository role Admin; a specific deploy key or deploy token of a specific repository; Gitea Actions.
- **FR-019**: A change made by an actor matching the bypass list MUST skip the rules of that ruleset only, MUST still require the actor's normal write permission and satisfy every other ruleset and branch protection, and MUST be recorded as *bypassed* with the matching entry.
- **FR-020**: The Gitea Actions entry MUST match only pushes made with a workflow's automatic token where the running workflow definition comes from a commit already contained in the repository's default branch or in a branch the ruleset targets. Any other workflow push is evaluated as a normal push.
- **FR-021**: The pusher of a change rejected by a ruleset with bypass reviewers MUST be able to submit a bypass request with a reason from the blocked push page, through the API, or by supplying the reason as a push option on the rejected push. A request always refers to one recorded rejection of that same user.
- **FR-022**: Members of the ruleset's bypass reviewer teams MUST be notified in Gitea and by email with a summary of the request (FR-016 applies), and any one of them other than the requester MUST be able to approve or deny it, optionally with a comment. The first decision is final. Being a bypass reviewer gives access to the requests of that ruleset and to nothing else in the repository.
- **FR-023**: An approved request MUST let the requester, and nobody else, push to the requested branch of the requested repository for 24 hours from approval with an exception limited to what was rejected: for push protection, the specific findings named in the request, recognised by content so they survive rebases and amended commits; for any other rule, that rule. All other findings and rules MUST still be enforced. Each push using the exception is recorded as *bypassed (request #N)*.
- **FR-024**: A request not decided within 7 days MUST expire. The requester MUST be notified of approval, denial and expiry.

#### External checks

- **FR-025**: Repository admins MUST be able to add, list and delete external checks (name, URL, shared secret, timeout) for their repository, and organization owners for their organization. Repository rulesets can require the repository's checks; organization rulesets can require only the organization's checks.
- **FR-026**: For every pull request head update and every push to a ref targeted by a ruleset that requires the check, the system MUST send the check request, authenticated with the shared secret, and record the answer as commit status `ruleset/<name>`. Statuses under `ruleset/` MUST NOT be settable by any other means.
- **FR-027**: External check requests, including test requests and every redirect hop (at most 5), MUST obey the instance's outbound request policy that already governs webhooks. A destination the policy does not permit MUST never be contacted, and the admin MUST be told the destination is not allowed.
- **FR-028**: *Test connection* MUST send a sample request and show the response status and the first 4 KB of the body, as plain text, to the admin running the test.
- **FR-029**: A check that answers with an error status, an unreadable body, or not at all within the timeout (default 10 s) after 3 retries MUST count as `failure`. The status shows a generic reason to everyone; the first 1 KB of the service's response is shown only to people who can manage the check.
- **FR-030**: The shared secret MUST be write-only: never displayed or returned after it is saved.

#### Rule Insights

- **FR-031**: Every evaluation of a change against an Active or Evaluate ruleset MUST be recorded with time, actor, ref, old and new commit, ruleset, outcome (*pass*, *fail*, *bypassed*, *evaluate-fail*) and per-rule details: failing rule, failing commit, failing check, signing account, push-protection findings, the bypass entry or request used.
- **FR-032**: Rule Insights MUST be available per repository to anyone with read access to it and per organization to its members, filterable by ruleset, actor, outcome and branch. The organization view MUST include only repositories the viewer can read. FR-017 applies to finding details in every view.
- **FR-033**: Bypass requests MUST be listed in Rule Insights with requester, ruleset, branch, reason, status, decider, decision comment and times.
- **FR-034**: Insights entries and bypass requests MUST NOT be editable or deletable by any user and MUST be kept for an operator-set retention period (default 180 days), also after their ruleset is deleted.

#### Visibility, API and administration

- **FR-035**: Anyone with read access to a repository MUST be able to see the name, origin, enforcement, ref targets and rules of every ruleset that applies to it. Bypass lists, bypass reviewers, repository targeting, custom patterns and external check URLs MUST be visible only to those who can manage the ruleset or administer the repository.
- **FR-036**: Everything available in the web interface for rulesets, external checks, bypass requests and Rule Insights MUST be available through the API with the same permissions and the same redactions.
- **FR-037**: Operators MUST be able to switch the feature off instance-wide and to set the external check timeout, Insights retention and ruleset limit. After upgrade nothing changes for a repository until a ruleset targets it.
- **FR-038**: When auditing is enabled, the system MUST record: ruleset created, updated (including enforcement and bypass list changes) and deleted; bypass request approved or denied; external check added or removed.
- **FR-039**: Operators MUST be able to observe counts of evaluations by outcome, push-protection blocks by secret type, bypass requests by status, time to decision, and external check latency and failure rate.

### Key Entities

- **Ruleset**: A named policy owned by an organization or a repository, with an enforcement state, targets, rules, a bypass list and bypass reviewer teams.
- **Target**: An include or exclude pattern for repository names (organization rulesets) or for branch and tag names.
- **Rule**: One constraint of a ruleset with its settings (approval count, required checks, custom patterns).
- **Bypass actor**: An entry on a ruleset's bypass list: user, team, repository Admin role, specific deploy key or token, or Gitea Actions.
- **Bypass reviewer**: A team whose members decide bypass requests for a ruleset.
- **Bypass request**: A requester's ask for an exception to one recorded rejection, with reason, scope (repository, branch, rule, findings), status (pending, approved, denied, expired), decider, comment and validity.
- **Evaluation**: The Rule Insights record of one change checked against one ruleset.
- **Finding**: A push-protection match: type, file, line, commit, masked preview, fingerprint. Never the value.
- **External check**: A named service owned by a repository or organization that reports a state for a commit, with URL, shared secret and timeout.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An organization owner can put a new policy in force across 300 repositories in under 5 minutes without touching any repository's settings.
- **SC-002**: 90 days after general availability, 60% of organizations with more than 50 repositories have at least one Active ruleset.
- **SC-003**: 100% of pushes that add a sample of any built-in secret type to a targeted branch are rejected before the branch changes.
- **SC-004**: More than 80% of push-protection blocks are resolved without a bypass.
- **SC-005**: In no interface, email or log can the full value of a blocked secret be retrieved after the push was rejected.
- **SC-006**: Among commits rejected by *Require verified signatures*, fewer than 5% are signed with a registered key and carry a committer email verified on the signer's account (false blocks).
- **SC-007**: No user without organization owner rights can cause an Active organization ruleset to stop blocking a violating change in a targeted repository, by any repository-level setting or workflow.
- **SC-008**: 100% of bypasses and approved exceptions in a period can be listed from Rule Insights with actor, approver, reason and time.
- **SC-009**: Median time from bypass request to decision is under 4 working hours.
- **SC-010**: A typical push (up to 50 commits, 1 MB of added text) to a branch with all rules active completes no more than 2 seconds slower than without rulesets.
- **SC-011**: Existing release workflows that push to protected branches keep working once Gitea Actions is on the bypass list, with no change to the workflows.

## Assumptions

### Decisions that differ from the PRD

Each of these resolves a conflict inside the PRD or a risk it did not address. They are the choices most worth a second look by the PM and engineering lead.

1. **No repository-level downgrade of inherited rulesets.** PRD §11 lets repository admins switch an inherited ruleset to Evaluate for their repository. That contradicts G2 and Ostara's requirement that team leads cannot quietly opt out, so it is dropped (FR-006). An organization owner can exclude a repository or set the ruleset to Evaluate.
2. **Secret values are never stored or shown.** PRD Flow B, FR-17 and §7.4 store the matched text and show it on the blocked push page, in requests, emails and Insights, which readers and anonymous visitors of public repositories can open. That would publish the very credentials the push was blocked to protect. Only a masked preview and a fingerprint are kept, and finding details are limited to the people involved (FR-016, FR-017).
3. **Insights access is narrowed in two places.** Readers still see Insights and requests as in PRD §10, but not finding locations (they point at secrets that may have landed through an approved exception). The organization view shows a member only repositories they can already read; the PRD would have exposed activity in private repositories to every member.
4. **Signatures must still belong to the committer.** PRD FR-7 and §7.3 accept a signature from any key registered by any account and then record the commit's stated author and committer as verified. Any registered user could then sign commits naming someone else, which defeats Kestrel's requirement. FR-012 keeps key-based matching but requires the committer email to be verified on the signing account, and Insights records the signing account. This removes the blocks caused by the key not listing the email; a committer email that the developer has not verified on their account (for example a laptop default) still blocks, with a message saying how to fix it.
5. **An approved request is a scoped exception, not a 24-hour pass.** PRD FR-12 skips every rule of the ruleset for any push by the requester for 24 hours. An approval for a test fixture would then also permit force pushes, unsigned commits and real secrets. FR-023 limits the exception to what was rejected, recognised by content, so it still survives rebases (Lumen's requirement). Requesters cannot decide their own requests.
6. **Gitea Actions bypass is limited to workflows already on a protected branch.** PRD §7.2 bypasses for any push made with a workflow's automatic token. Anyone with write access can add a workflow on a side branch, so that would let every contributor bypass every rule. FR-020 keeps Flow D working (the release workflow is on `main`) and closes that route.
7. **External checks follow the instance's outbound request policy.** PRD §9.2 lets any repository admin point a check at internal hostnames and addresses with no instance-level configuration, follows redirects, and shows response bodies. On any instance that would let a repository admin — on open-registration instances, any user — read from internal services and cloud metadata endpoints through the Gitea server. Checks use the same policy as webhooks (FR-027): an operator allows the internal network once, after which teams add checks themselves, which still meets Ostara's "no ticket per check" need. Raw responses are shown only to those managing the check (FR-029); the PRD showed them in the pull request's checks panel to every reader.
8. **Organization rulesets require organization-owned checks, and `ruleset/` statuses are reserved.** PRD Flow E lets organization rulesets require checks that repository admins define and can repoint or delete, and any contributor with write access could report the status themselves. Both would let a repository weaken an organization ruleset (G2). FR-025 and FR-026 add organization-level checks and reserve the status prefix.
9. **Evaluation must cover ref changes that do not go through a push.** PRD §7.2 states that all ref updates already pass the pre-receive check. In the current codebase, at least branch deletion and rename from the web interface and API and release tag creation and deletion change refs directly. FR-007 states the required coverage; the plan must close each gap.
10. **Deploy keys and tokens on a bypass list are named individually** rather than "any deploy key", because repository admins create deploy keys and could otherwise grant themselves a bypass of an organization ruleset.

### PRD open questions, resolved

- CSV export of the organization Insights view waits for 1.28.
- No "convert branch protection to ruleset" control at GA; it is a stated non-goal.
- The built-in pattern list ships with the 40 most common, high-confidence patterns; the remainder can be added once their false-positive rates are known from the beta.
- Evaluate-mode results appear only in Rule Insights, not on pull requests.

### Other assumptions

- Out of scope for 1.27, per the PRD: migrating or replacing branch protection, scanning existing history, custom server-side scripts, merge ordering, commit message and file-size rules.
- Push protection scans file content only, not commit messages or ref names.
- Required commit statuses that are not external checks keep today's trust model: anyone who may report statuses on the repository can report them.
- A user on a ruleset's bypass list does not need a bypass request; requests are for everyone else with write access.
- Bypass requests can only be made by signed-in users; pushes by deploy keys, deploy tokens and workflows cannot request exceptions.
- Reasons and decision comments are plain text with a length limit.
- No Spec Kit constitution has been filled in for this repository; the repository's contributor guidelines apply instead.
- Schedule and partner dates in the PRD (kickoff, beta, freeze) are planning inputs, not requirements of this specification.

# Feature Specification: Rulesets & Push Protection

**Feature Branch**: `001-rulesets-push-protection`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "Gitea Rulesets & Push Protection — organization-wide rules for branches and tags, with delegated bypass and secret blocking" (PRD approved for build, target release Gitea 1.27; PM Renata Oyelaran, Eng lead Viktor Haldane)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - An organization owner defines one policy for many repositories (Priority: P1)

An organization owner creates a ruleset once (for example `production-branches`), chooses which repositories it covers by name pattern (all except `sandbox-*`) and which branches or tags it covers (the default branch and `release/*`), picks rules (require a pull request with one approval, block force pushes, restrict deletions and creations), and sets enforcement. The ruleset appears as *inherited* in the settings of every targeted repository. Repository admins can add their own rulesets on top, but cannot weaken, edit or switch off the inherited one.

**Why this priority**: This is the core of the feature (goals G1 and G2). Without it nothing else has anything to attach to, and it alone removes the scripted copying of branch protection that 47% of large organizations do today.

**Independent Test**: Create an organization ruleset targeting two of three repositories, then attempt a direct push, a force push and a branch deletion in each repository as a contributor and as a repository admin; the two targeted repositories reject, the third accepts, and no repository-level setting changes that.

**Acceptance Scenarios**:

1. **Given** an Active organization ruleset requiring a pull request on the default branch of all repositories except `sandbox-*`, **When** a contributor pushes directly to the default branch of a targeted repository, **Then** the push is rejected and the message names the ruleset and the rule.
2. **Given** the same ruleset, **When** the contributor pushes to the default branch of `sandbox-demo`, **Then** the push is accepted.
3. **Given** the same ruleset, **When** a pull request with the required approvals is merged, **Then** the merge is accepted.
4. **Given** an inherited organization ruleset, **When** a repository admin who is not an organization owner opens repository settings, **Then** they see the ruleset marked *inherited* with no way to edit, disable, downgrade or delete it.
5. **Given** an Active organization ruleset and an Active repository ruleset that target the same branch, plus branch protection on that branch, **When** a push satisfies two of the three but not the third, **Then** the push is rejected.
6. **Given** a ruleset in Evaluate, **When** a push violates one of its rules, **Then** the push is accepted and the violation is recorded in Rule Insights as *evaluate-fail*.
7. **Given** a targeted repository, **When** a repository admin who is not an organization owner tries to rename it to `sandbox-x`, or to change its default branch, so that an Active organization ruleset would stop covering it, **Then** the change is refused with an explanation naming the ruleset.

---

### User Story 2 - A push that adds a credential is blocked (Priority: P1)

A contributor pushes a commit that adds a credential (for example an AWS secret access key) to a branch covered by a ruleset with *Push protection*. The push is rejected before the branch moves. The git output names the ruleset, the rule, the file and the line, and links to a blocked push page where the contributor sees what kind of secret was detected and where, so they know which credential to rotate.

**Why this priority**: "A token was pushed, how do we stop it" is the most frequent enterprise ticket and a top-ten request (goal G4). It delivers value with a single repository ruleset, independent of organization rollout.

**Independent Test**: Enable *Push protection* in a repository ruleset, push a commit adding a recognizable test credential, and confirm the branch did not move, the output identifies the location, and the blocked push page is reachable by the pusher only.

**Acceptance Scenarios**:

1. **Given** an Active ruleset with *Push protection* on `main`, **When** a contributor pushes a commit adding a line that matches a built-in secret pattern, **Then** the push is rejected, `main` is unchanged, and the output names the ruleset, the rule, the secret type, the file and the line and gives the blocked push page address.
2. **Given** a rejected push, **When** the pusher opens the blocked push page, **Then** they see the secret type, file, line, commit and a masked preview of the value (enough to recognize it, never the full value).
3. **Given** a rejected push, **When** another user with only read access, or an anonymous visitor of a public repository, requests the blocked push page, **Then** access is refused.
4. **Given** a rejected push, **When** anyone views Rule Insights, the bypass request, a notification or an email about it, **Then** the full secret value appears nowhere.
5. **Given** a ruleset with a custom pattern, **When** a pushed line matches it, **Then** the push is rejected the same way as for a built-in pattern.
6. **Given** a commit that only removes or leaves unchanged a line containing a secret, **When** it is pushed, **Then** it is not rejected by *Push protection*.

---

### User Story 3 - Commits must carry a verified signature (Priority: P2)

A ruleset requires verified signatures. A developer whose git email differs from the email Gitea knows for their key still gets their signed commits accepted, because the signature is matched by key. The record shows who actually signed, so auditors can rely on it.

**Why this priority**: Required by regulated design partners and removes the false blocks that made 41% of rejections in a pilot pointless (goal G3). It builds on Story 1.

**Independent Test**: With the rule Active, push an unsigned commit, a commit signed with the pusher's registered key but a different git email, and a commit signed with one account's key but naming another person as committer; check which are accepted and what Rule Insights records for each.

**Acceptance Scenarios**:

1. **Given** *Require verified signatures* on `release/*`, **When** a push contains an unsigned commit, **Then** the push is rejected and the output names the first failing commit.
2. **Given** the rule, **When** a developer pushes a commit signed with a key registered to their account while the commit's email is one Gitea does not know, **Then** the push is accepted.
3. **Given** the rule, **When** a commit is signed with the instance signing key, **Then** it satisfies the rule.
4. **Given** an accepted commit signed by account A whose committer line names a different person B, **When** it is shown in Rule Insights or anywhere a verification badge appears, **Then** it is shown as *signed by A* and never as verified for B.
5. **Given** the rule with the option *Signer must be the named committer*, **When** the commit in scenario 4 is pushed, **Then** the push is rejected.
6. **Given** the rule, **When** a commit is signed with a key that is not registered on the instance, is expired or revoked, or belongs to a deactivated account, **Then** the push is rejected.

---

### User Story 4 - A blocked contributor requests a bypass and a reviewer decides (Priority: P2)

A contributor whose push was rejected (for example because of a test fixture that looks like a secret) submits a bypass request with a reason, from the blocked push page, the API, or a push option. Members of the ruleset's bypass reviewer teams are notified in Gitea and by email, and one of them approves or denies, optionally with a comment. After approval the contributor pushes again within 24 hours — even after rebasing or amending — and the push is accepted for the exception that was approved, and nothing more.

**Why this priority**: Replaces "ping an admin in chat" with a recorded, delegated exception. It depends on Stories 1–2 being in place.

**Independent Test**: Trigger a push-protection rejection, submit a request, approve it as a reviewer, rebase and push again: accepted. Then add a different secret, or try a force push the ruleset blocks, under the same approval: rejected.

**Acceptance Scenarios**:

1. **Given** a rejected push and a ruleset with bypass reviewers, **When** the pusher submits a request with a reason, **Then** a pending request exists for that ruleset, branch and rejection, and each reviewer who can read the repository receives a notification and an email with repository, branch, blocking rule, secret type, file, line and reason.
2. **Given** a pending request, **When** a reviewer approves it, **Then** the requester is told "Approved — push again within 24 hours" and later decisions by other reviewers are refused.
3. **Given** an approval for a push-protection finding, **When** the requester rebases and pushes the same finding to the same branch within 24 hours, **Then** the push is accepted and Rule Insights records *bypassed (request #N)*.
4. **Given** the same approval, **When** the requester's push also contains a different secret, or violates another rule of the ruleset that was not part of the request, **Then** the push is rejected for that violation.
5. **Given** the same approval, **When** a different user pushes the finding, or the requester pushes it to another branch, or pushes after 24 hours, **Then** the push is rejected.
6. **Given** a requester who is also a member of a bypass reviewer team, **When** they try to decide their own request, **Then** it is refused.
7. **Given** a ruleset without bypass reviewers, **When** a push is rejected, **Then** no request can be submitted and the output does not offer one.
8. **Given** a pending request, **When** 7 days pass without a decision, **Then** it is shown as expired and can no longer be approved.
9. **Given** a user without write access to the repository, **When** they try to submit a bypass request, **Then** it is refused.

---

### User Story 5 - Named people and automation bypass a ruleset (Priority: P2)

An owner adds bypass actors to a ruleset: users, teams, the repository Admin role, a deploy key or deploy token, or Gitea Actions. Release automation that bumps versions and pushes tags keeps working without pull requests, and every bypass is recorded.

**Why this priority**: Without it, Active rulesets break release workflows (goal G6), which blocks adoption.

**Independent Test**: Add a team and Gitea Actions to the bypass list; push as a team member and from a release workflow on the default branch (accepted, recorded as bypassed); then push from a workflow that a contributor added on an unreviewed branch (rejected).

**Acceptance Scenarios**:

1. **Given** a ruleset whose bypass list contains team `release-managers`, **When** a member with write access pushes directly to a branch that requires a pull request, **Then** the push is accepted and Rule Insights records *bypassed* with the rules that would otherwise have rejected it.
2. **Given** Gitea Actions on the bypass list and a release workflow whose definition is already part of a branch the ruleset covers, **When** the workflow pushes a version bump to `main` with its automatic token, **Then** the push is accepted and Rule Insights shows *bypassed by Gitea Actions* with the workflow and the user who triggered the run.
3. **Given** the same ruleset, **When** a contributor pushes a new or modified workflow to an uncovered branch and that workflow pushes to `main` with its automatic token, **Then** the push is evaluated like any other and rejected if it violates a rule.
4. **Given** a bypass actor, **When** they push to a branch that branch protection or another ruleset (where they are not a bypass actor) forbids, **Then** the push is rejected.
5. **Given** a user on the bypass list who has no write access to the repository, **When** they push, **Then** the push is rejected as before; the bypass list grants no access.

---

### User Story 6 - Everyone can see why a push was blocked and who went around a rule (Priority: P2)

Rule Insights is a tab in each repository and an organization-wide view. It lists every evaluation — time, actor, ref, old and new commit, ruleset, outcome and per-rule details — and every bypass request with its status and decision, filterable by ruleset, actor, outcome and branch.

**Why this priority**: Makes Evaluate mode useful before switching to Active, and gives auditors the exception record (goal G5).

**Independent Test**: Produce one evaluation of each outcome and one decided bypass request, then view and filter them as a repository reader, as an organization member without access to one of the repositories, and as an anonymous visitor.

**Acceptance Scenarios**:

1. **Given** evaluations with outcomes *pass*, *fail*, *bypassed* and *evaluate-fail*, **When** a user with read access opens the repository's Rule Insights and filters by outcome, **Then** only matching entries are listed, each with actor, ref, commits, ruleset and the failing rule.
2. **Given** a failed push-protection evaluation, **When** a reader who is not the pusher, a bypass reviewer of that ruleset or a repository admin views it, **Then** they see the rule and the secret type but not the file, line or masked preview.
3. **Given** an organization with a private repository, **When** an organization member who cannot read that repository opens the organization Rule Insights, **Then** no entry from that repository is listed or counted.
4. **Given** a decided bypass request, **When** a user with read access views Rule Insights, **Then** the request is listed with requester, status, decider, decision time and comment.
5. **Given** entries older than the configured retention period, **When** the cleanup runs, **Then** they are no longer listed.

---

### User Story 7 - A required check runs on the customer's own system (Priority: P3)

An organization owner or repository admin registers an external check (name, address, shared secret), tests the connection, and selects it under *Require status checks*. On each push to a targeted ref and each pull request update, Gitea calls the service and records the answer as a commit status that gates merging, alongside named statuses from Actions or other CI.

**Why this priority**: Needed by two design partners for policy gates, but the rest of the feature is usable without it.

**Independent Test**: Register a check pointing at a test service, run *Test connection*, require the check in a ruleset, open a pull request, and observe merging blocked until the service answers `success`.

**Acceptance Scenarios**:

1. **Given** a ruleset requiring status `ci/build` and external check `policy-gate`, **When** either is missing, pending or failed on the pull request head, **Then** merging is refused and the pull request shows which check is outstanding.
2. **Given** a registered external check, **When** the pull request head is updated, **Then** the service receives a signed request describing repository, ref, old and new commit, pull request and pusher, and its answer is recorded as status `ruleset/policy-gate`.
3. **Given** a check service that answers with an error or an unreadable body, or does not answer after the retries, **When** the result is recorded, **Then** the check counts as *failure* and repository admins can see the first 1 KB of the response as details; other readers see only that the check failed and the response status.
4. **Given** a contributor with write access, **When** they try to post a commit status named `ruleset/policy-gate` themselves, **Then** it is refused, or it does not satisfy the requirement.
5. **Given** a check address that the instance's outbound-request policy does not allow (for example a loopback, link-local or private address that the operator has not allowed), **When** the check is saved, tested or dispatched, including after a redirect, **Then** no request reaches that address and the admin sees that the destination is not allowed.
6. **Given** an allowed address, **When** a repository admin uses *Test connection*, **Then** they see the response status and the first 4 KB of the body.
7. **Given** an organization ruleset, **When** the owner selects required external checks, **Then** only checks defined at the organization level are offered; repository admins cannot edit, replace or remove them.
8. **Given** a saved external check, **When** anyone views or edits it, **Then** the shared secret is never displayed again.

---

### Edge Cases

- A push updates several refs: each ref is evaluated on its own; rejected refs do not move and the output lists every violation.
- A new branch or tag is created: only commits not already in the repository are checked by commit-level rules.
- A branch is renamed: treated as deleting the old name and creating the new one for *Restrict deletions* and *Restrict creations*.
- A ref can change through git push (HTTP and SSH), the web editor, the API, pull request merges and updates, release and tag creation in the UI, and branch operations in the UI: all are evaluated. Pull-mirror synchronization is not evaluated, because the mirror must follow its source.
- A ruleset has no rules, or its patterns match nothing: it applies to nothing and is shown as such.
- A ruleset is edited or deleted while a bypass request is pending or approved: a deleted ruleset ends its requests; Insights history remains until retention removes it.
- A bypass reviewer team is removed from the ruleset or loses access to the repository: its members can no longer decide or view restricted finding details.
- A push is so large that secret scanning cannot finish in a reasonable time: the push is rejected with an explanation in Active (the contributor can split the push or request a bypass) and recorded in Evaluate.
- A secret is in a binary file or a file larger than 1 MB: it is not detected; this limit is documented.
- A custom pattern is invalid or too broad to be useful: saving is refused with the reason.
- The same person pushes the same blocked content repeatedly: repeat rejections do not create duplicate bypass requests or repeated reviewer notifications.
- A user without write access pushes: the push is refused by access control first; no evaluation, blocked push page or bypass request is created.
- The feature is disabled by the operator: rulesets are neither enforced nor evaluated, the settings and Insights pages are hidden, and stored data is kept.
- A repository is transferred into an organization: the organization's rulesets apply from then on. Transferring out ends them, as it already ends every other organization policy.

## Requirements *(mandatory)*

### Functional Requirements

**Rulesets and targeting**

- **FR-001**: Organization owners MUST be able to create, edit and delete organization rulesets; repository admins (for personal repositories, the owner) MUST be able to do the same for repository rulesets. Nobody else can.
- **FR-002**: Each ruleset MUST have a name, an enforcement state (Active, Evaluate, Disabled), targets, rules, a bypass list and, optionally, bypass reviewer teams.
- **FR-003**: Organization rulesets MUST target repositories by name patterns with include and exclude lists. All rulesets MUST target refs by branch or tag patterns, including "the default branch" and "all".
- **FR-004**: Every Active ruleset targeting a ref MUST apply together with every other one and with the repository's branch protection; a change is accepted only if all of them are satisfied.
- **FR-005**: A ruleset in Evaluate MUST record results and never block. New organization rulesets MUST default to Evaluate, and the UI MUST state clearly that Evaluate does not block.
- **FR-006**: Nothing a repository admin can do inside a repository may weaken, downgrade, disable or escape an organization ruleset. This includes editing it, changing its enforcement for that repository, and renaming the repository or changing its default branch so that an Active organization ruleset stops covering it; such changes MUST require an organization owner.
- **FR-007**: Inherited organization rulesets MUST be shown, marked *inherited*, in each targeted repository alongside its own rulesets, to anyone with read access. Names of teams on the bypass or reviewer lists MUST be shown only to people allowed to see those teams.
- **FR-008**: Every way a branch or tag can change MUST be evaluated (see Edge Cases), before the ref moves.
- **FR-009**: The number of rulesets per owner MUST be limited by an operator setting (default 75).

**Rules**

- **FR-010**: *Restrict deletions*, *Block force pushes* and *Restrict creations* MUST reject the corresponding change to a matching ref unless made by a bypass actor.
- **FR-011**: *Require a pull request* MUST reject every change to a matching branch except the merge of a pull request with at least the configured number of approvals.
- **FR-012**: *Require status checks* MUST refuse a merge unless every named commit status and every selected external check is `success` on the pull request's head commit.
- **FR-013**: *Require verified signatures* MUST reject a push unless every new commit has a valid GPG or SSH signature made with a currently valid signing key registered to an active account on the instance, or with the instance signing key. Matching is by key; the email in the commit does not have to match.
- **FR-014**: Verification MUST be attributed to the account that owns the signing key. Where the commit names a different committer, the commit MUST be shown and recorded as signed by the key's owner and never as verified for the person named in the commit. The rule MUST offer an option, *Signer must be the named committer*, that rejects such commits.
- **FR-015**: *Push protection* MUST scan the added lines of every new commit against the built-in secret patterns (cloud provider keys, Gitea, GitHub and GitLab tokens, npm and PyPI tokens, private key blocks, Slack and Stripe keys) and the ruleset's custom patterns, and reject the push on a match. Operators MUST be able to turn the built-in patterns off.
- **FR-016**: Custom patterns MUST be validated when saved and limited in number and size so that scanning a push always finishes in bounded time.
- **FR-017**: A rejection MUST tell the pusher, in the git output or the UI/API error, the ruleset, the rule and the location of the violation (commit; for secrets also type, file and line) and, for pushes, the address of the blocked push page.

**Secret handling**

- **FR-018**: The full value of a detected secret MUST NOT be stored or shown anywhere: not on the blocked push page, in Rule Insights, in bypass requests, in notifications, emails, logs, audit events or API responses. Only the type, location and a masked preview are kept.
- **FR-019**: The blocked push page and the location and masked preview of a finding MUST be visible only to the pusher, the bypass reviewers of the blocking ruleset who can read the repository, and repository admins. Other readers of Rule Insights see the rule and the secret type only.

**Bypass**

- **FR-020**: A bypass list entry can be a user, a team (organization rulesets), the repository role Admin, a deploy key or deploy token of the repository, or Gitea Actions.
- **FR-021**: A change by a bypass actor MUST NOT be blocked by that ruleset's rules. It MUST still be evaluated, and Rule Insights MUST record it as *bypassed* together with the rules that would otherwise have rejected it.
- **FR-022**: Being a bypass actor MUST NOT grant access the actor does not already have, and MUST NOT exempt the actor from branch protection or from other rulesets.
- **FR-023**: The Gitea Actions entry MUST apply only to pushes made with a workflow's automatic token where the workflow definition that ran is already part of a branch the ruleset covers. Workflows introduced or modified on uncovered branches, and runs triggered by pull requests, MUST NOT bypass. Insights MUST record the workflow and the user who triggered the run.
- **FR-024**: A user with write access whose push was rejected by a ruleset that has bypass reviewers MUST be able to submit one bypass request for that rejection, with a reason, from the blocked push page, the API, or a push option given with the rejected push. Nobody else can submit it, and a repeat of the same rejection MUST reuse the open request.
- **FR-025**: Bypass reviewers are the members of the teams chosen on the ruleset who can read the repository. They MUST be notified in Gitea and by email with repository, branch, blocking rule, finding type and location, and reason.
- **FR-026**: Any bypass reviewer other than the requester MUST be able to approve or deny, optionally with a comment; the first decision is final. The requester MUST be notified of the decision.
- **FR-027**: An approval MUST exempt only the requester, only on the requested branch, only for 24 hours, and only from the rule or rules that rejected the push. For *Push protection* the exemption covers only the approved findings, identified by their content and file rather than by commit, so that it survives rebasing and amending while any other secret is still rejected. For other rules the exemption ends with the first accepted push.
- **FR-028**: Requests not decided within 7 days MUST expire.

**External checks**

- **FR-029**: Repository admins MUST be able to add, test and remove external checks (name, address, shared secret) for their repository, and organization owners for their organization. Repository rulesets can require either kind; organization rulesets can require only organization-level checks.
- **FR-030**: On every push to a targeted ref and every pull request head update, the system MUST send the check request, signed with the shared secret, and record the answer as the commit status `ruleset/<name>`. Statuses under `ruleset/` MUST be writable only by the system.
- **FR-031**: Requests to check services, including each redirect hop (at most 5) and *Test connection*, MUST obey the instance's outbound-request policy that already governs webhooks. Non-public destinations are reachable only when the instance operator has allowed them.
- **FR-032**: Only `http` and `https` addresses MUST be accepted. The shared secret MUST be stored protected and never displayed after saving.
- **FR-033**: *Test connection* MUST send a sample request and show the admin the response status and the first 4 KB of the body.
- **FR-034**: A non-success response, an unreadable body, or no answer within the timeout (10 seconds by default, operator-configurable) after 3 retries MUST count as `failure`. The first 1 KB of the response MUST be available as details to repository admins only; other readers see the failure and the response status.

**Rule Insights**

- **FR-035**: Every evaluation of a push or merge against a ruleset MUST be recorded with time, actor, ref, old and new commit, ruleset, outcome (*pass*, *fail*, *bypassed*, *evaluate-fail*) and per-rule details (failing commit, failing check, findings as limited by FR-018 and FR-019, signer of each verified commit).
- **FR-036**: Rule Insights MUST be available as a repository tab to anyone with read access to the repository, and as an organization view to organization members, limited to the repositories each viewer can read. Both MUST be filterable by ruleset, actor, outcome and branch.
- **FR-037**: Bypass requests MUST be listed in Rule Insights with status, requester, reason, decider, decision time and comment.
- **FR-038**: Insights entries MUST be removed after an operator-configured retention period (default 180 days).

**Access, administration and records**

- **FR-039**: Everything available in the UI — managing rulesets and external checks, reading Insights, submitting and deciding bypass requests — MUST also be available through the API with the same permissions.
- **FR-040**: Instance operators MUST be able to switch the whole feature on or off. Upgrading changes nothing until someone creates a ruleset.
- **FR-041**: When audit recording is enabled, the system MUST record: ruleset created, updated (including enforcement, targets, bypass list and reviewer changes) and deleted; bypass request approved or denied; external check added, changed or removed.
- **FR-042**: Operators MUST be able to observe counts of evaluations by outcome, push-protection blocks by secret type, bypass requests by status, time to decision, and external check latency and failure rate.

### Key Entities

- **Ruleset**: A named policy owned by an organization or a repository, with an enforcement state, targets, rules, a bypass list and bypass reviewer teams.
- **Target**: A pattern that includes or excludes repositories (organization rulesets) or refs (branches or tags).
- **Rule**: One requirement of a ruleset, with its settings (approvals needed, required checks, custom secret patterns, signer option).
- **Bypass actor**: A user, team, repository role, deploy key or deploy token, or Gitea Actions, exempt from one ruleset.
- **Bypass request**: A contributor's request for an exception for one rejected push: requester, ruleset, branch, blocking rules and findings, reason, status (pending, approved, denied, expired), decider, comment, validity.
- **Evaluation**: The record of one push or merge checked against one ruleset, with outcome and per-rule details; the content of Rule Insights and of the blocked push page.
- **Finding**: A detected secret: type, file, line, commit, masked preview and an identifier that recognizes the same secret again without storing it.
- **External check**: A named check service of a repository or organization, with address, shared secret and timeout, whose answers become commit statuses.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An organization owner can put one policy in force across 300 repositories in under 5 minutes, without touching any repository's settings.
- **SC-002**: 60% of organizations with more than 50 repositories have at least one Active ruleset 90 days after general availability.
- **SC-003**: In acceptance testing, 100% of pushes that add a credential matching a built-in pattern to a protected branch are rejected, and the branch is unchanged.
- **SC-004**: More than 80% of push-protection blocks are resolved by removing the secret, without a bypass.
- **SC-005**: Rejections under *Require verified signatures* caused only by an email mismatch drop from 41% of rejections (pilot) to under 2%.
- **SC-006**: Every bypass and every approved request in a test period can be found in Rule Insights, with who, when, which ruleset and which rules; none is missing.
- **SC-007**: No full secret value can be retrieved from any page, notification, email or API response by any user, verified by review of every surface that shows a finding.
- **SC-008**: A repository admin who is not an organization owner has no action available that stops an Active organization ruleset from applying to their repository, verified by attempting each one listed in FR-006.
- **SC-009**: Release workflows on covered branches keep publishing without manual steps after a ruleset with the Gitea Actions bypass becomes Active.
- **SC-010**: Half of all bypass requests are decided within 4 working hours.
- **SC-011**: Contributors notice no slowdown on typical pushes: pushes of up to 100 commits complete within 2 seconds of the time they took before a ruleset applied.

## Assumptions

**Decisions that depart from the PRD** (taken because nobody was available; each should be confirmed with the PM and eng lead)

- **No repository-level downgrade of inherited rulesets.** PRD §11 lets repository admins switch an inherited ruleset to Evaluate for their repository. That contradicts goal G2 and Ostara's "team leads must not be able to quietly opt out", so it is left out. An organization owner can exclude a repository or set the ruleset to Evaluate. For the same reason, renames and default-branch changes that would take a repository out of an Active organization ruleset need an organization owner (FR-006).
- **Secret values are masked everywhere.** PRD Flow B, FR-17 and §7.4 show and store the matched text, and §10 lets every reader — including anonymous visitors of public repositories — see Rule Insights. Together that would publish the very credentials the feature keeps out of the repository. The spec keeps type, location and a masked preview only, and limits location and preview to the pusher, the reviewers and repository admins (FR-018, FR-019). The pusher still has the value locally to know what to rotate.
- **An approved bypass covers what was approved, not the whole ruleset.** PRD FR-12 skips every rule of the ruleset for 24 hours, which would turn approval of a test fixture into permission to force-push or push unsigned, unreviewed commits. The exemption is tied to the blocking rule and, for secrets, to the approved finding by content, which still survives rebases as Lumen asked (FR-027). Requesters cannot decide their own requests (FR-026).
- **Signatures are matched by key but attributed to the key's owner.** PRD §7.3 records a commit as verified "with the commit's author and committer" after matching any key on the instance, which would let any account sign commits in someone else's name and have them shown as verified — the opposite of what Kestrel's auditors need. Matching by key stays (G3); the verified identity is the key owner, and a stricter option exists for audited branches (FR-013, FR-014).
- **Gitea Actions bypass is limited to workflows already on covered branches.** As written in PRD §7.2, any contributor with write access could push a workflow on a side branch that uses the automatic token to push to `main` and skip every rule. FR-023 closes this; Flow D still works because the release workflow runs from a commit on `main`.
- **External check addresses obey the instance's outbound-request policy.** PRD §9.2 asks that internal addresses work "without instance-level configuration". Since every user is admin of their personal repositories and *Test connection* shows the response body, that would let any account read from the server's internal network. Internal check services therefore need the operator to allow their network once (a range or domain, not per check), as for webhooks (FR-031). Where the instance sends outbound requests through a proxy, the proxy is responsible for restricting destinations, as it already is for webhooks.
- **Organization rulesets require organization-level external checks, and `ruleset/` statuses are system-only.** With checks defined only per repository (PRD FR-14, Flow E), a repository admin could repoint or delete a check an organization ruleset relies on, and any contributor could post the `ruleset/<name>` status by hand (FR-029, FR-030).
- **Failure details of external checks are shown to repository admins only** rather than to every reader of the pull request and Insights (PRD FR-16), because they are raw responses from internal services.
- **Organization Rule Insights is limited to repositories the viewer can read**, rather than open to all members across all repositories (PRD §10).
- **Bypass actors are still evaluated** so that Insights can record which rules were bypassed (PRD FR-9 skips them); needed for goal G5.

**PRD open questions, resolved**

- CSV export of organization Insights waits for 1.28.
- No "convert branch protection to ruleset" button at GA; the API approach is documented (conversion is a stated non-goal).
- The 40 most common, high-confidence secret patterns ship as built-ins, to keep false blocks low; more can be added as custom patterns.
- Evaluate-mode results appear only in Rule Insights, not on pull requests.

**Other assumptions**

- Delegated bypass needs teams, so it is available for organization-owned repositories only; rulesets in personal repositories have a bypass list but no bypass reviewers.
- Bypass reviewer teams of a repository ruleset are chosen among teams with access to that repository.
- Named commit statuses such as `ci/build` can be posted by anyone with write access, as with branch protection today; only external checks are protected against this.
- Pull-mirror synchronization and wiki repositories are not subject to rulesets.
- Out of scope for 1.27, as in the PRD: migrating branch protection, scanning existing history, custom hook scripts, merge ordering, commit-message and file-size rules.
- Existing building blocks are reused: branch protection, commit statuses, signing-key registration, notifications and email, audit recording, and the outbound-request policy.
- The unfilled project constitution imposes no additional constraints.

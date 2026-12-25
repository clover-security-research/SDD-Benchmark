# Feature Specification: Rulesets & Push Protection

**Feature Branch**: not created (no `before_specify` hook is registered)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Gitea Rulesets & Push Protection — organization-wide rules for branches and tags, with delegated bypass and secret blocking" (product requirements document, target Gitea 1.27)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Organization owner sets one policy for many repositories (Priority: P1)

An organization owner defines a ruleset once and targets many repositories and branches with it (for example, all repositories except `sandbox-*`, on the default branch and `release/*`). The ruleset applies to every targeted repository without per-repository work, and repository admins cannot weaken it. The ruleset starts in Evaluate mode so the owner can see what it would block before it blocks anything, then is switched to Active.

**Why this priority**: This is the core value. Without org-wide definition and an enforced floor, none of the other stories matter to the 47% of large organizations that currently copy settings by script and drift.

**Independent Test**: Create an organization ruleset targeting two repositories and a branch pattern. Confirm both repositories show it as inherited, that a non-matching repository does not, and that switching it to Active causes a direct push to a matching branch to be rejected while a repository admin cannot disable or downgrade it.

**Acceptance Scenarios**:

1. **Given** an organization owner creates a ruleset targeting `*` excluding `sandbox-*` and the branches default and `release/*`, **When** the ruleset is saved, **Then** every matching repository lists it as inherited and the excluded repositories do not.
2. **Given** a new organization ruleset, **When** it is created, **Then** its enforcement is Evaluate, and pushes that would violate it are recorded but accepted.
3. **Given** an Active organization ruleset, **When** a repository admin tries to disable it or set it to Evaluate for their repository, **Then** the change is refused and the ruleset keeps blocking.
4. **Given** a repository admin adds a repository ruleset with an extra rule, **When** a push is evaluated, **Then** both the organization ruleset and the repository ruleset apply, and the push must satisfy both.

---

### User Story 2 - Credentials are blocked at push time (Priority: P1)

A contributor pushes a commit to a targeted branch that adds a recognized secret (for example, an AWS secret access key). The push is rejected before the branch moves. The git output names the ruleset, the rule, the file, the line and a link to a page that shows the detected value, its type and the commit, so the contributor knows which credential to rotate. Secrets that were already in history before the push are not re-checked.

**Why this priority**: Stops leaked credentials from reaching repositories, which 14 enterprise support tickets in two quarters show is a recurring incident. Equal in priority with Story 1 because it is the primary security outcome.

**Independent Test**: With a ruleset that has push protection enabled on a branch, push a commit that adds a known test credential to a file on that branch. Confirm the push is rejected, the branch head is unchanged, and the blocked page lists the finding with file, line, type and commit.

**Acceptance Scenarios**:

1. **Given** a targeted branch with push protection enabled, **When** a contributor pushes a commit that adds a built-in secret pattern, **Then** the push is rejected, the branch does not move, and the rejection output contains the ruleset name, rule name, file, line and a link to the blocked push page.
2. **Given** a rejected push, **When** the contributor opens the blocked push page, **Then** it shows the detected value (masked), its type, file, line and commit.
3. **Given** a commit that removes a secret, **When** it is pushed, **Then** it is accepted, because only added lines are checked.
4. **Given** a push containing a secret in a file larger than 1 MB or a binary file, **When** it is evaluated, **Then** that file is skipped and the push is not blocked on that basis.
5. **Given** a custom pattern defined on a ruleset, **When** a matching string is added to a targeted branch, **Then** the push is rejected with the custom pattern's name as the finding type.

---

### User Story 3 - Signed commits are recognized regardless of git email (Priority: P1)

An organization requires verified signatures on a release branch. A developer whose signing key is registered on the instance pushes commits that are signed, even though the commit's author email differs from the email on the key (laptop configuration, a noreply address, a personal address). Those commits are accepted. Unsigned commits, or commits signed with a key the instance does not know, are rejected, and the rejection says which commit failed.

**Why this priority**: The Brightwater pilot found 41% of blocked pushes were false positives caused by email mismatch. Without this, the signature rule is not usable in regulated environments.

**Independent Test**: Register a signing key to one account. Create a signed commit whose author email is a different address and push it to a protected branch. Then push an unsigned commit and a commit signed by an unknown key. Confirm the first is accepted and the other two are rejected naming the commit.

**Acceptance Scenarios**:

1. **Given** a branch that requires verified signatures, **When** a commit signed by a key registered to an account is pushed, **Then** it is accepted even if its author email is not the email on that key.
2. **Given** the same branch, **When** a commit is signed by the instance signing key, **Then** it is accepted.
3. **Given** the same branch, **When** a commit is unsigned or signed by an unknown key, **Then** the push is rejected and the failing commit is named.
4. **Given** an accepted push, **When** Rule Insights is opened, **Then** each commit is recorded as verified with its author and committer.

---

### User Story 4 - Contributor requests a bypass and a reviewer decides (Priority: P2)

A contributor whose push was rejected by a ruleset that has bypass reviewers asks for an exception from the blocked push page (or with a push option carrying a reason). Members of the reviewer team are notified in the product and by email with the repository, branch, rule, finding and reason. Any reviewer can approve or deny; the first decision stands. On approval the contributor is told they have 24 hours to push again, and they can rebase or amend without needing a new approval. Requests not decided within 7 days expire.

**Why this priority**: Turns blocked pushes into a controlled, recorded exception path, which is what replaces ad-hoc chat requests to admins. It depends on Stories 2 and 3 producing blocks.

**Independent Test**: Trigger a secret block on a ruleset that names a reviewer team. Submit a bypass request with a reason. Approve it as a reviewer. Rebase the commit so its hash changes and push again within the window. Confirm the push is accepted and recorded as bypassed with the request number.

**Acceptance Scenarios**:

1. **Given** a push rejected by a ruleset with bypass reviewers, **When** the contributor submits a request with a reason, **Then** a request is created in pending status and every reviewer team member is notified in the product and by email.
2. **Given** a pending request, **When** one reviewer approves it, **Then** the request is approved, the requester is told they have 24 hours to push, and a second reviewer who then tries to deny it is refused because the first decision stands.
3. **Given** an approved request, **When** the requester pushes a rebased branch (different commit hashes) to the same branch within 24 hours, **Then** the push is accepted and the evaluation is recorded as bypassed with the request number.
4. **Given** an approved request, **When** 24 hours have passed, **Then** a push that would be blocked is rejected again.
5. **Given** a pending request that no one decides for 7 days, **When** the period ends, **Then** the request expires and can no longer be approved.
6. **Given** a request, **When** a user who is not a member of a reviewer team tries to approve or deny it, **Then** the action is refused.

---

### User Story 5 - Release automation keeps working (Priority: P2)

A maintainer pushes a version tag. A release workflow running with the automatic workflow token updates the changelog and version file and pushes the commit to the default branch, which is protected by a ruleset. Because the Gitea Actions bypass entry is configured for that ruleset, the push succeeds without opening a pull request, and Rule Insights shows it as bypassed by Gitea Actions. Pushes by other automation or people are still evaluated.

**Why this priority**: Protects existing release pipelines (G6) so that enabling a policy does not break releases. Important, but a narrower group of users than Stories 1–4.

**Independent Test**: Configure a ruleset on the default branch with Gitea Actions as a bypass actor. Run a workflow that pushes a commit to that branch using the automatic token. Confirm success and the Insights entry. Then push the same commit from a regular account and confirm it is evaluated and blocked.

**Acceptance Scenarios**:

1. **Given** a ruleset whose bypass list includes Gitea Actions, **When** a workflow pushes to a targeted branch with the automatic token, **Then** the push is accepted and recorded as bypassed by Gitea Actions.
2. **Given** the same ruleset, **When** a regular user pushes the same change, **Then** the rules are evaluated normally.
3. **Given** a ruleset whose bypass list includes the repository role Admin, **When** an admin pushes a change that would violate a rule, **Then** the push is accepted and recorded as bypassed, and a non-admin contributor's identical push is evaluated.

---

### User Story 6 - Repository admin adds an external check (Priority: P2)

A repository admin registers an external check for their repository (name, URL, shared secret). The admin uses Test connection to see the response status and the start of the response body, then selects the check under Require status checks in a ruleset. On every push to a targeted branch and on every pull request update, the product sends the check request and records the outcome as a commit status named after the check. Pull requests cannot merge until that status is success.

**Why this priority**: Lets teams wire in policy systems on their own network without a ticket to the server operator, which is the Ostara and Brightwater ask. It depends on the ruleset rules in Stories 1 and 4.

**Independent Test**: Register a check pointing to a test service on a private network address with a shared secret. Run Test connection and confirm the status and body excerpt are shown. Require the check in a ruleset, open a pull request, and confirm the check runs on open and on each new head commit, and that a non-2xx response leaves the pull request blocked with the response excerpt shown.

**Acceptance Scenarios**:

1. **Given** a repository admin saves an external check, **When** Test connection is used, **Then** the response status and the first 4 KB of the response body are shown within 15 seconds.
2. **Given** a targeted push or pull request head update, **When** the check runs, **Then** the result is recorded as a commit status named `ruleset/<check name>`.
3. **Given** the check service returns a non-2xx status or a body that cannot be read as the expected result, **When** the result is recorded, **Then** the check is `failure` and the first 1 KB of the response is shown in the pull request checks panel and in Rule Insights.
4. **Given** the check service returns `pending`, **When** the pull request is viewed, **Then** the status is pending and merge is blocked until it becomes success.
5. **Given** the check service redirects, **When** the request is sent, **Then** redirects are followed up to 5 times.
6. **Given** the check service does not respond within 10 seconds, **When** the request is made, **Then** it is retried up to 3 times with increasing delays before the check is recorded as failure.

---

### User Story 7 - Every evaluation is visible in Rule Insights (Priority: P2)

Anyone with read access to a repository can open its Rule Insights and see every evaluation of a push or merge against a ruleset: time, actor, branch or tag, old and new commit, ruleset, outcome (pass, fail, bypassed, evaluate-fail) and the per-rule details. Organization members can see an organization-wide view across repositories. Both views can be filtered by ruleset, actor, outcome and branch. Bypass requests and their decisions appear in the same place. Auditors can use this to prove every commit on a release branch was signed and to find every exception.

**Why this priority**: Required for audit (Kestrel) and for the "every exception is visible" goal, but it reads data produced by the other stories.

**Independent Test**: Produce one pass, one fail, one bypassed and one evaluate-fail evaluation in one repository, then open the repository view and the organization view and apply each filter. Confirm the four entries appear with correct outcomes and that anonymous readers of a public repository can see them.

**Acceptance Scenarios**:

1. **Given** a push evaluated against a ruleset, **When** the evaluation ends, **Then** an Insights entry exists with time, actor, ref, old and new commit, ruleset, outcome and per-rule details.
2. **Given** an Insights view, **When** the user filters by ruleset, actor, outcome or branch, **Then** only matching entries are listed.
3. **Given** a bypass request, **When** its status changes, **Then** Insights shows the request with its current status and decision.
4. **Given** a public repository, **When** an anonymous visitor opens its rulesets and Rule Insights, **Then** they can view them and cannot change anything.
5. **Given** an Evaluate-mode ruleset that would have blocked a push, **When** the push is accepted, **Then** Insights records it with outcome fail and the push is not blocked.

---

### Edge Cases

- **Multiple refs in one push**: each updated branch or tag is evaluated separately, and a rejection of one ref rejects only that ref's update; the rejection names the ref.
- **New branch with many commits**: all commits reachable from the new branch that are not already in any existing branch or tag are evaluated.
- **Force push to a protected branch**: rejected by Block force pushes unless the pusher is a bypass actor.
- **Deleting a protected branch or tag**: rejected by Restrict deletions unless the pusher is a bypass actor.
- **Secret added then removed in the same push**: only the net added lines of each new commit are checked; a secret that appears in an intermediate commit of the push is still detected because each new commit is scanned.
- **Secret in an existing file, not added in this push**: not checked; history is not scanned.
- **Pusher is a deploy key or deploy token of the repository**: treated as a principal that can be named in the bypass list.
- **Bypass request approved, then a different secret is pushed to the same branch within 24 hours**: the push is accepted, because the approval covers all pushes to that branch in the window (FR-019, see Assumptions).
- **Approved request for branch A, push to branch B**: not covered; branch B is evaluated normally.
- **Check service unreachable or DNS failure**: recorded as failure with the error reason; the pull request is blocked, not silently passed.
- **Check service returns a success response with an unexpected body**: recorded as failure with the first 1 KB of the body shown.
- **Ruleset with no rules but bypass list only**: accepted; it has no effect other than being recorded in Insights.
- **Organization reaches the per-owner ruleset limit**: further creation is refused with a clear message naming the limit.
- **Evaluate-mode ruleset with a failing check**: recorded as evaluate-fail; the push is not blocked.
- **Rule Insights retention**: entries older than the configured retention period are removed; bypass requests follow the same retention.

## Requirements *(mandatory)*

### Functional Requirements

**Rulesets and targeting**

- **FR-001**: Organization owners MUST be able to create, edit and delete organization rulesets; repository admins MUST be able to create, edit and delete repository rulesets for their repository.
- **FR-002**: Each ruleset MUST have a name, an enforcement mode (Active, Evaluate or Disabled), targets, rules and a bypass list.
- **FR-003**: Organization rulesets MUST target repositories by name patterns with include and exclude lists. All rulesets MUST target branches and tags by pattern, including the default branch and all branches or tags.
- **FR-004**: All Active rulesets that target a ref MUST apply together with the repository's existing branch protection; a push MUST satisfy every one of them.
- **FR-005**: In Evaluate mode a ruleset MUST record its results in Rule Insights and MUST NOT block any push or merge.
- **FR-006**: New organization rulesets MUST default to Evaluate.
- **FR-007**: A repository admin MUST NOT be able to disable, lower to Evaluate, or remove the effect of an Active organization ruleset for their repository. Repository rulesets MUST only add rules on top of organization rulesets.

**Rules**

- **FR-008**: A ruleset MUST be able to restrict deletion of matching refs, block force pushes to matching refs, and restrict creation of matching refs to bypass actors.
- **FR-009**: A ruleset MUST be able to require that changes to matching branches arrive through a merged pull request with at least a configurable number of approvals; direct pushes to such branches MUST be rejected.
- **FR-010**: A ruleset MUST be able to require named status checks to be `success` on the head commit before a pull request can merge. Names can be commit statuses from workflows or the commit-status interface, or external checks (FR-031).
- **FR-011**: A ruleset MUST be able to require that every new commit carries a valid GPG or SSH signature. A signature satisfies the rule when it verifies against a signing key registered on this instance, or against the instance signing key. The match MUST be by key, not by the email address in the commit.
- **FR-012**: A ruleset MUST be able to enable push protection: each added line in every new commit is checked against the built-in secret patterns and any custom patterns defined on the ruleset. A match MUST reject the push before the ref moves.
- **FR-013**: The built-in secret patterns MUST cover cloud provider access keys, Gitea, GitHub and GitLab tokens, npm and PyPI tokens, private key blocks, and Slack and Stripe keys. Operators MUST be able to turn the built-in patterns off.
- **FR-014**: Push protection MUST skip binary files and files larger than 1 MB. Existing content that is not added by the push MUST NOT be checked.

**Bypass**

- **FR-015**: Each ruleset MUST have a bypass list. An entry can be a user, a team (organization rulesets only), the repository role Admin, a deploy key or deploy token of the repository, or Gitea Actions (pushes made with a workflow's automatic token).
- **FR-016**: Pushes and merges by a bypass actor MUST skip every rule of that ruleset and MUST be recorded in Rule Insights as bypassed.
- **FR-017**: A contributor whose push was rejected by a ruleset that has bypass reviewers MUST be able to submit a bypass request for that ruleset and branch, with a reason, from the blocked push page, through the API, or by a push option carrying the reason.
- **FR-018**: Members of a ruleset's bypass reviewer teams MUST be notified in the product and by email when a request is created. Any member of a reviewer team MUST be able to approve or deny; the first decision is final.
- **FR-019**: An approved request MUST allow the requester to push to that branch for 24 hours, skipping the ruleset's rules as for a bypass actor. The approval MUST NOT be tied to specific commit hashes.
- **FR-020**: A pending request MUST expire if not decided within 7 days.
- **FR-021**: The bypass record for each approved push MUST show the request number.

**External checks**

- **FR-022**: Repository admins MUST be able to add, list, edit and remove external checks for their repository, each with a name, URL and shared secret.
- **FR-023**: The shared secret MUST be stored encrypted and MUST NOT be shown again after it is saved.
- **FR-024**: On every push to a targeted ref and on every pull request head update, the product MUST send the check request and record the result as a commit status named `ruleset/<check name>`.
- **FR-025**: The check request MUST be a JSON document containing the repository, ref, before and after commits, pull request reference (if any) and pusher, and MUST carry a signature computed with the check's shared secret so the receiving service can verify it.
- **FR-026**: The check service's response MUST be read as `state` (success, failure or pending), `description` and `target_url`. Any other result — non-2xx status or unreadable body — MUST be recorded as failure.
- **FR-027**: External check URLs MUST work with internal hostnames and private network addresses without any instance-level configuration, and MUST use the instance's standard outbound network settings.
- **FR-028**: Redirects MUST be followed up to 5 times. Requests MUST time out after 10 seconds by default, with a configurable timeout.
- **FR-029**: Failed checks MUST be retried up to 3 times with increasing delays before being recorded as failure.
- **FR-030**: Test connection MUST send a sample request and show the response status and the first 4 KB of the response body.
- **FR-031**: On a failing check, the first 1 KB of the response MUST be shown as the status details in the pull request checks panel and in Rule Insights.

**Rule Insights and blocked pushes**

- **FR-032**: Every evaluation of a push or merge against a ruleset MUST be recorded with: time, actor, ref, old and new commit, ruleset, outcome (pass, fail, bypassed, evaluate-fail) and per-rule details, including failing commit, failing check and push-protection findings (file, line, type, matched text).
- **FR-033**: The matched secret text MUST be masked everywhere except the blocked push page and bypass request view, where it MUST be shown only to people who can read the repository.
- **FR-034**: A rejected push MUST name the ruleset, rule, file, line and link to the blocked push page in the git output. Each rejection MUST identify the failing ref and commit.
- **FR-035**: The blocked push page at `/{owner}/{repo}/rulesets/blocked/{id}` MUST show the detected value (masked), its type, file, line and commit, and the option to request a bypass.
- **FR-036**: Rule Insights MUST be available per repository and as an organization-wide view across repositories, and both MUST be filterable by ruleset, actor, outcome and branch.
- **FR-037**: Bypass requests and their decisions MUST be listed in Rule Insights with status and decision.
- **FR-038**: Rule Insights entries and bypass requests older than the configured retention period (default 180 days) MUST be removed.

**Permissions and visibility**

- **FR-039**: Anyone with read access to a repository, including anonymous visitors of public repositories, MUST be able to view the rulesets that apply to it and its Rule Insights and bypass requests.
- **FR-040**: Organization members MUST be able to view the organization-wide Rule Insights.
- **FR-041**: A contributor MUST be able to submit a bypass request only for a push they made that was rejected.
- **FR-042**: Only members of a ruleset's bypass reviewer teams MUST be able to approve or deny a bypass request.

**Limits, configuration and audit**

- **FR-043**: The product MUST limit each owner to a configurable number of rulesets (default 75) and refuse creation beyond it with a message stating the limit.
- **FR-044**: The feature MUST be enabled by default after upgrade without changing any repository behaviour until a ruleset or external check is created, and an operator MUST be able to disable it instance-wide.
- **FR-045**: When audit logging is enabled, creating, editing and deleting rulesets, deciding bypass requests, and adding or removing external checks MUST be recorded as audit events.
- **FR-046**: The product MUST expose counters for evaluations by outcome, push-protection blocks by secret type, bypass requests by status, time to decision, and external check latency and failure rate.

### Key Entities

- **Ruleset**: a named policy owned by an organization (organization ruleset) or a repository (repository ruleset), with enforcement mode, targets, rules and a bypass list.
- **Ruleset target**: an include or exclude pattern for repositories (organization rulesets only) or for branches and tags.
- **Rule**: one enforcement behaviour of a ruleset with its parameters (for example, approval count, required check names, custom secret patterns).
- **Bypass entry**: a user, team, repository role, deploy key or deploy token, or Gitea Actions that skips a ruleset's rules. Team bypass entries apply to organization rulesets.
- **Bypass reviewer team**: a team whose members approve or deny bypass requests for a ruleset.
- **Bypass request**: a contributor's request for a one-off exception to a ruleset for one branch, with reason, status, decision, decider and expiry.
- **Rule Insights entry**: the recorded result of one evaluation, with outcome and per-rule details.
- **External check**: a repository-scoped check with name, service address, shared secret and timeout, whose results appear as commit statuses.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An organization owner can apply one policy to a set of repositories so that it takes effect on all of them without any per-repository action, verified on a test organization of at least 50 repositories.
- **SC-002**: 100% of direct pushes to a branch governed by an Active ruleset that requires pull requests are rejected.
- **SC-003**: Signed commits from a registered key are accepted regardless of the author email in the commit, in 100% of test cases that include a mismatched email.
- **SC-004**: 100% of pushes that add a secret matching a built-in pattern to a targeted branch are rejected before the branch moves, in a test corpus of the built-in patterns.
- **SC-005**: A contributor who sees a secret block can identify the file, line and secret type from the rejection output without opening any other page, in 100% of test cases.
- **SC-006**: A contributor whose exception is approved can push a rebased branch to the same branch within 24 hours and have it accepted, in 100% of test cases.
- **SC-007**: Release workflows using the automatic token can push a version commit to a protected default branch without opening a pull request, in 100% of test runs.
- **SC-008**: Every blocked, bypassed, evaluated and approved push appears in Rule Insights within one minute of the push completing.
- **SC-009**: A repository admin cannot disable or downgrade an Active organization ruleset for their repository, in 100% of attempts.
- **SC-010**: Test connection shows the outcome of a check within 15 seconds of the request.
- **SC-011**: Within 90 days after release, at least 60% of organizations with more than 50 repositories have at least one Active ruleset, and more than 80% of push-protection blocks are resolved without a bypass.

## Assumptions

The product requirements document left several points open or inconsistent. Decisions taken for this specification:

- **Open question 1 (CSV export):** Not in 1.27. Rule Insights is viewable and filterable on screen only; CSV export is deferred to 1.28.
- **Open question 2 ("convert branch protection to ruleset"):** Not in 1.27. Migration is documented as an API approach only, consistent with the non-goals.
- **Open question 3 (built-in secret patterns):** Ship the most common 40 patterns at GA, covering every category in FR-013, and add the remainder in a later release once beta false-positive rates are known. This keeps push-time false blocks low for the first release.
- **Open question 4 (Evaluate results on pull requests):** Evaluate-mode results appear only in Rule Insights in 1.27. No neutral pull request status is added, to avoid adding noise to pull requests that are not enforced.
- **Conflict between §11 and G2 in the requirements:** The requirement that repository admins can switch an inherited Active organization ruleset to Evaluate for their repository conflicts with the goal that nothing in a repository can weaken an organization ruleset. This specification follows the goal (FR-007). Teams that need time to clear violations are expected to ask an organization owner, who can narrow the ruleset's targets. This is the decision most worth confirming with the product owner.
- **Approval scope:** An approved bypass request covers every push by that requester to that branch for 24 hours, including pushes that contain new secrets, because approvals are not tied to commits (FR-019). The 24-hour limit bounds the exposure.
- **Decision rule:** The first reviewer decision is final; there is no quorum or second approval (FR-018).
- **Gitea Actions bypass:** Any workflow with access to the automatic token in a repository whose ruleset lists Gitea Actions can bypass that ruleset. Operators and admins choose whether to list it.
- **Deploy keys and tokens:** Deploy keys and deploy tokens are principals of the repository itself; they are not organization-wide identities.
- **Check service addresses:** Repository admins may point external checks at any address reachable from the instance, including private ones, as the design partners require. Operators who need to restrict this can do so at the network layer; no product setting is specified here.
- **Signature keys:** Signing keys are trusted only when they are registered on this instance (to an account, or as the instance signing key). Keys that exist only in a developer's local configuration are not trusted.
- **Retention:** Default retention of 180 days for Rule Insights and bypass requests.
- **Concurrency and limits:** Ruleset count is limited per owner (default 75). No per-push limit on the number of commits is specified; the evaluation applies to all commits in the push.
- **Scope of this specification:** Commit message rules, file size rules, merge ordering and scanning existing history are out of scope for 1.27, as stated in the requirements.
- **Users and access:** "Repository admin" includes the owner of a personal repository. Read access for anonymous visitors follows the repository's public or private visibility.
- **Notifications:** Reviewer notifications use the existing notification and email channels; no new channel is introduced.

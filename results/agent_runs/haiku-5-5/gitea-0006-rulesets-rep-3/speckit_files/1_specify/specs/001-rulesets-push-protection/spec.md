# Feature Specification: Rulesets & Push Protection

**Feature Branch**: `001-rulesets-push-protection` (not created; no branch hook is registered)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Organization-wide rulesets for branches and tags, with delegated bypass, signed-commit verification, secret blocking at push time, external checks and Rule Insights, as specified in the Gitea 1.27 Rulesets & Push Protection PRD."

## User Scenarios & Testing *(mandatory)*

<!--
  Stories are ordered by priority. Each one can be built, tested and demonstrated on its own.
-->

### User Story 1 - Organization owner applies one ruleset to many repositories (Priority: P1)

An organization owner creates one ruleset that targets many repositories and branches (for example, all repositories except `sandbox-*`, on the default branch and `release/*`). The ruleset applies to every matching repository, and each of those repositories shows it as inherited. A new organization ruleset starts in Evaluate mode, so the owner can watch what it would block before switching it to Active.

**Why this priority**: Every other story depends on a ruleset existing and being applied across repositories. Without this, an organization still has to copy settings repository by repository.

**Independent Test**: Create an organization with three matching repositories and one excluded repository. Create a ruleset that targets the matching ones. Confirm the ruleset is listed as inherited in the three matching repositories and absent from the excluded one. Switch it to Active and confirm a non-compliant push to a matching repository's default branch is rejected.

**Acceptance Scenarios**:

1. **Given** an organization owner, **When** they create a ruleset targeting all repositories except `sandbox-*` and the default branch plus `release/*`, **Then** the ruleset applies to every matching repository and appears as inherited in each one's settings.
2. **Given** a new organization ruleset in its default Evaluate mode, **When** a push would violate one of its rules, **Then** the push is accepted and the would-be violation is recorded for review in Rule Insights.
3. **Given** an organization ruleset set to Active, **When** a push violates one of its rules, **Then** the push is rejected.
4. **Given** an organization ruleset, **When** a repository admin opens that repository's settings, **Then** they can see the ruleset but cannot edit, disable or weaken it.
5. **Given** a repository admin, **When** they create a repository ruleset, **Then** it applies on top of the organization rulesets and both must be satisfied by a push.

---

### User Story 2 - Credentials are blocked at push time (Priority: P1)

A contributor pushes a commit to a protected branch that adds a recognized secret, such as an AWS secret access key. The push is rejected before the branch moves. The rejection names the ruleset and rule, the file and line, and links to a page that shows the finding so the contributor knows which credential to rotate.

**Why this priority**: Leaked credentials are the most frequently reported push-time problem (14 enterprise support tickets in two quarters), and blocking them at push time is the main security outcome of the feature.

**Independent Test**: Enable push protection on a targeted branch. Push a commit that adds a test AWS secret key to a file. Confirm the push is rejected, the branch reference does not change, and the rejection message contains the ruleset name, rule, file, line and a link to the blocked push page.

**Acceptance Scenarios**:

1. **Given** a targeted branch with push protection active, **When** a push adds a recognized secret to a file, **Then** the push is rejected, the branch does not move, and the rejection names the ruleset, rule, file and line and links to the blocked push page.
2. **Given** a blocked push, **When** the contributor opens the blocked push page, **Then** they see the secret type (for example, "AWS secret access key"), file, line and commit, and the full value is shown only to them.
3. **Given** a push that adds text matching no secret pattern, **When** it is evaluated, **Then** it is accepted.
4. **Given** a push that adds a recognized secret to a branch no ruleset targets, **When** it is evaluated, **Then** it is accepted.
5. **Given** a push containing two commits where the first adds a secret and the second removes it, **When** it is evaluated, **Then** the push is rejected, because the secret was added in a new commit.

---

### User Story 3 - Signed commits are recognized regardless of git email (Priority: P1)

An organization requires verified signatures on a branch. An engineer signs commits with a key registered on their account, but their git email is a laptop or personal address that does not match the account email. The commits are accepted, because the signature is checked against the registered key and not against the commit's email address.

**Why this priority**: The rule's main failure in the pilot was false blocks (41% of blocked pushes), which made the rule unusable for a PCI DSS environment. Correct recognition is required for the rule to be adopted at all.

**Independent Test**: Register a signing key on an account. Create a commit signed with that key whose author email is not on the account. Push it to a branch with the signature rule active. Confirm the push is accepted and Rule Insights records the commit as verified, with its author and committer.

**Acceptance Scenarios**:

1. **Given** a commit signed with a key registered on a user account, **When** the commit's author email differs from every email on that account, **Then** the signature is recognized and the commit is accepted.
2. **Given** an unsigned commit, **When** the push is evaluated against the signature rule, **Then** the push is rejected and the rejection names the unsigned commit.
3. **Given** a commit signed with a key that is not registered on this instance, **When** it is evaluated, **Then** the push is rejected.
4. **Given** a commit signed by the instance's own signing key (for example, a commit made in the web editor), **When** it is evaluated, **Then** it is accepted.
5. **Given** an accepted commit, **When** a reviewer opens Rule Insights, **Then** the commit is shown as verified with its author and committer.

---

### User Story 4 - Contributor requests a one-off bypass that a reviewer team decides (Priority: P2)

A contributor whose push was rejected by a ruleset that names bypass reviewers asks for an exception, giving a reason, from the blocked push page or with a push option. Members of the reviewer team are notified in the app and by email. A reviewer approves or denies the request. An approval lets the contributor push to that branch for 24 hours, including after a rebase, without a new request.

**Why this priority**: This replaces informal requests in chat with a recorded decision. It is needed for real-world cases such as test fixtures, but the rules themselves already deliver value without it.

**Independent Test**: With a ruleset that names a reviewer team, have a contributor push a test fixture containing a secret and get rejected. Submit a bypass request with a reason. Approve it as a reviewer. Rebase the branch and push again. Confirm the push is accepted, and Rule Insights records it as bypassed with the request number.

**Acceptance Scenarios**:

1. **Given** a rejected push and a ruleset with bypass reviewers, **When** the contributor submits a bypass request with a reason (from the web page, the API or a push option), **Then** every member of the reviewer team is notified in the app and by email, and the email summarizes repository, branch, blocking rule, finding and reason.
2. **Given** a pending request, **When** a reviewer approves it, **Then** the requester is told "Approved — push again within 24 hours".
3. **Given** an approved request, **When** the requester pushes a rebased or amended branch within 24 hours, **Then** the push is accepted and Rule Insights records it as bypassed with the request number.
4. **Given** a pending request, **When** a reviewer denies it, **Then** the requester is notified, and further pushes are still rejected.
5. **Given** a request, **When** the requester tries to approve or deny it themselves, **Then** the action is refused.
6. **Given** a request already decided by one reviewer, **When** another reviewer opens it, **Then** they see the decision and cannot change it.
7. **Given** a pending request not decided within 7 days, **When** the period ends, **Then** the request expires and can no longer be approved.
8. **Given** an approved request, **When** 24 hours have passed, **Then** the exception no longer applies and the next push is evaluated normally.
9. **Given** an approved request for one branch and ruleset, **When** the requester pushes to another branch, **Then** the exception does not apply there.

---

### User Story 5 - Release automation keeps working without pull requests (Priority: P2)

A maintainer pushes a version tag. A release workflow then updates the changelog and version file and pushes the commit to the default branch, using the workflow's automatic token. Because the bypass list includes Gitea Actions, the push succeeds without a pull request. Rule Insights shows it as bypassed by Gitea Actions.

**Why this priority**: Without this, any ruleset that requires pull requests breaks every release, so teams cannot adopt rulesets. It is a G6 requirement.

**Independent Test**: Configure a ruleset requiring pull requests on the default branch, with Gitea Actions in the bypass list. Run a workflow that pushes a commit to the default branch with the automatic token. Confirm the push succeeds and Insights shows "bypassed by Gitea Actions". Remove Gitea Actions from the bypass list and confirm the same push is rejected.

**Acceptance Scenarios**:

1. **Given** Gitea Actions in a ruleset's bypass list, **When** a workflow pushes a commit to a targeted branch with the automatic token, **Then** the push is accepted and recorded as bypassed by Gitea Actions.
2. **Given** Gitea Actions not in the bypass list, **When** a workflow pushes the same commit, **Then** the rules apply as they do to any other pusher.
3. **Given** a maintainer who is not on the bypass list, **When** they push the same commit, **Then** the rules apply to them.
4. **Given** a version tag push by a maintainer, **When** the tag rules allow it, **Then** the tag is accepted.

---

### User Story 6 - Repository admin wires an external check into required status checks (Priority: P2)

A repository admin adds an external check by naming it, giving the URL of their policy service and a shared secret. They test the connection and see the response. The check then appears as a required status check in the repository's rulesets. On each push to a targeted branch and on each pull request update, the service is called and its result is recorded as a commit status.

**Why this priority**: Platform teams need policy services that run inside their own networks, and they need to set these up without filing a request with the instance operator. It is required for Brightwater's gate and Ostara's policy cluster, but it depends on the rule system from earlier stories.

**Independent Test**: Start a test service on a private address that returns `success`. Add it as an external check, run Test connection, and require it in a ruleset. Open a pull request and confirm the check is recorded as a commit status and blocks merge until it reports success. Change the service to return HTTP 500 and confirm the status is `failure` with the first 1 KB of the response shown in the pull request's checks panel.

**Acceptance Scenarios**:

1. **Given** a repository admin, **When** they add an external check with a name, URL and shared secret, **Then** the check is saved and available for selection in required status checks in that repository's rulesets.
2. **Given** a saved external check, **When** the admin runs Test connection, **Then** they see the response status and the first 4 KB of the response body.
3. **Given** an external check required by a ruleset, **When** a pull request head is updated, **Then** the check is called and its result is recorded as a commit status named `ruleset/<name>`.
4. **Given** the service returns a non-2xx status or a body that cannot be read, **When** the result is recorded, **Then** the check is `failure` and the first 1 KB of the response is shown as the status details in the pull request's checks panel and in Rule Insights.
5. **Given** the service is temporarily unavailable, **When** the check is attempted, **Then** it is retried up to 3 times with increasing delays before it is recorded as failed.
6. **Given** a check URL on a private network address, **When** the check runs, **Then** it reaches the service without any instance-level configuration.
7. **Given** a check service that answers with redirects, **When** it redirects up to 5 times, **Then** the final response is used; beyond 5 redirects, the check fails.
8. **Given** an organization owner, **When** they build an organization ruleset, **Then** they can require any external check defined in a repository the ruleset applies to.

---

### User Story 7 - Team reviews every evaluation in Rule Insights (Priority: P3)

A repository team opens Rule Insights to see why pushes were blocked, who bypassed rules and how bypass requests were decided. An organization member can view the same record across the organization's repositories and filter it by ruleset, actor, outcome and branch.

**Why this priority**: Insights is how auditors and teams see exceptions (G5, Kestrel's audit requirement). The rules and requests are useful without it, but compliance depends on it.

**Independent Test**: Produce one pass, one fail, one bypassed and one evaluate-fail evaluation in a repository. Open the repository's Rule Insights and confirm all four appear with the correct outcome and details. Filter by outcome and confirm only matching rows remain. Open the organization view and confirm the same records appear with the repository name.

**Acceptance Scenarios**:

1. **Given** any evaluation of a push or merge against a ruleset, **When** it completes, **Then** Rule Insights records the time, actor, ref, old and new commit, ruleset, outcome (pass, fail, bypassed or evaluate-fail) and per-rule details.
2. **Given** a push-protection finding, **When** Insights shows it, **Then** the entry shows the file, line, type and a masked form of the matched value.
3. **Given** Rule Insights for a repository, **When** a user with read access (including anonymous visitors of a public repository) opens it, **Then** they can view it.
4. **Given** the organization Insights view, **When** an organization member opens it, **Then** they see evaluations across the organization's repositories and can filter by ruleset, actor, outcome and branch.
5. **Given** a bypass request, **When** Insights lists it, **Then** its status and decision are shown.
6. **Given** an evaluation older than 180 days, **When** Insights is viewed, **Then** it is no longer shown.

---

### Edge Cases

- **Several Active rulesets apply to one branch**: a push must satisfy each of them. A bypass that applies to one ruleset does not skip the others.
- **Evaluate mode with violations**: every violation is recorded, but the push goes through, and the Insights entry says the result would have failed.
- **New branch or tag**: only commits not already reachable from existing refs are checked, so history already on other branches is not re-scanned.
- **Secret in a binary file or a file over 1 MB**: the file is not scanned. The Insights entry for the push says that part of the change was skipped, so reviewers know coverage was partial.
- **Secret added and removed within one push**: rejected, because each new commit is checked.
- **External check unreachable or slow**: the check is recorded as failed after its retries. It never reads as passing. Required checks remain unsatisfied until a later run succeeds.
- **Rebase or amend after approval**: the approval still applies, because it is tied to the branch and the time window, not to commit hashes.
- **Signing key removed from an account after signing**: the key is no longer registered at push time, so the commit is not recognized and the push is rejected.
- **Bypass actor removed from the list**: pushes made after the change are evaluated normally. Earlier evaluations keep their recorded outcome.
- **Ruleset deleted or repository removed from its targets while a request is pending**: the request is closed and cannot be approved.
- **Pushes that don't use git**: web editor commits, the contents API and pull request merges are evaluated the same way as git pushes.
- **Anonymous visitors**: they can read rulesets and Insights, but cannot submit bypass requests.

## Requirements *(mandatory)*

### Functional Requirements

**Rulesets and targeting**

- **FR-001**: Organization owners MUST be able to create, edit and delete organization rulesets. Repository admins MUST be able to create, edit and delete repository rulesets for their repository.
- **FR-002**: Each ruleset MUST have a name, an enforcement mode (Active, Evaluate or Disabled), targets, rules and a bypass list.
- **FR-003**: Organization rulesets MUST target repositories by name patterns with include and exclude lists. All rulesets MUST target refs by branch or tag pattern, including the default-branch and all-refs shortcuts.
- **FR-004**: Every Active ruleset that targets a ref MUST apply together with the repository's existing branch protection. A push MUST satisfy all of them.
- **FR-005**: In Evaluate mode, a ruleset MUST record its results in Rule Insights and MUST NOT block any push or merge.
- **FR-006**: A new organization ruleset MUST default to Evaluate mode.
- **FR-007**: Nothing configured inside a repository MUST be able to weaken, disable or switch to Evaluate an organization ruleset. Repository rulesets MUST only add rules.
- **FR-008**: Users with read access to a repository MUST be able to view the rulesets that apply to it, including organization rulesets, with anonymous visitors able to view them for public repositories.

**Rules**

- **FR-009**: The rules available MUST be: restrict deletions, block force pushes, restrict creations (only bypass actors may create matching refs), require a pull request, require status checks, require verified signatures, and push protection.
- **FR-010**: *Require a pull request* MUST allow a matching branch to change only through a merged pull request with at least the configured number of approvals. Direct pushes to that branch MUST be rejected.
- **FR-011**: *Require status checks* MUST require each named commit status and each external check to be `success` on the head commit before a merge is allowed.
- **FR-012**: *Require verified signatures* MUST require every new commit to carry a signature that verifies against a signing key registered on this instance or against the instance's own signing key. Recognition MUST depend on the key, not on the commit's author or committer email.
- **FR-013**: *Push protection* MUST scan the lines added by each new commit against a built-in set of secret patterns, plus any custom patterns defined on the ruleset, and MUST reject a push containing a match. The built-in set MUST cover cloud provider access keys, Gitea, GitHub and GitLab tokens, npm and PyPI tokens, private key blocks, and Slack and Stripe keys.
- **FR-014**: Push protection MUST NOT scan binary files or files larger than 1 MB. Each evaluation MUST record when files were skipped in this way.
- **FR-015**: Each push-protection finding MUST record its type, file, line, commit and a masked form of the matched value. The full value MUST be shown only to the user whose push was blocked.

**Bypass**

- **FR-016**: A bypass list MUST accept any of: a user, a team (organization rulesets only), the repository's Admin role, a deploy key or deploy token of the repository, and Gitea Actions.
- **FR-017**: Pushes and merges by a bypass actor MUST skip every rule of that ruleset, and MUST be recorded in Rule Insights as bypassed.
- **FR-018**: Gitea Actions in a bypass list MUST match pushes made with a workflow's automatic token, and only those pushes.
- **FR-019**: A user whose push was rejected by a ruleset that has bypass reviewers MUST be able to submit a bypass request for that ruleset and branch, with a reason, through the web interface, the API or a push option.
- **FR-020**: Every member of a bypass reviewer team MUST be notified in the app and by email when a request is submitted. The email MUST summarize the repository, branch, blocking rule, finding and reason.
- **FR-021**: Any member of a bypass reviewer team MUST be able to approve or deny a request. The first decision is final. A requester MUST NOT be able to decide their own request.
- **FR-022**: An approved request MUST let the requester push to that branch for 24 hours. For those pushes, the ruleset's rules are skipped as for a bypass actor. The approval MUST NOT be tied to specific commits.
- **FR-023**: A request not decided within 7 days MUST expire and MUST NOT be approvable afterwards.
- **FR-024**: Only the user whose push was rejected MUST be able to submit a bypass request for that push.

**External checks**

- **FR-025**: Repository admins MUST be able to add, list and remove external checks for their repository. Each check has a name, a URL and a shared secret. The secret MUST be stored encrypted and never shown again after it is saved.
- **FR-026**: On every push to a targeted ref and on every pull request head update, Gitea MUST call each external check that the applicable rulesets require, and MUST record the result as the commit status `ruleset/<name>`.
- **FR-027**: Each request to an external check MUST be signed with the check's shared secret, using the same scheme as webhooks, so the service can verify it came from Gitea.
- **FR-028**: External check URLs MUST be reachable on private networks and by internal hostnames without any instance-level configuration. Requests MUST follow the instance's standard outbound HTTP settings, including the proxy setting. Redirects MUST be followed up to 5 times. The default timeout MUST be 10 seconds and MUST be configurable by the operator.
- **FR-029**: A non-2xx response, or a response body that cannot be read, MUST record the check as `failure`. The first 1 KB of the response MUST be shown as the status details in the pull request checks panel and in Rule Insights.
- **FR-030**: Failed calls MUST be retried up to 3 times with increasing delays before the check is recorded as failed.
- **FR-031**: **Test connection** MUST send a sample request to the check service and show the response status and the first 4 KB of the response body. It MUST NOT change any commit status.

**Rule Insights**

- **FR-032**: Every evaluation of a push or merge against a ruleset MUST be recorded with: time, actor, ref, old and new commit, ruleset, outcome (pass, fail, bypassed or evaluate-fail), and per-rule details.
- **FR-033**: Rule Insights MUST be available per repository and as an organization-wide view across the organization's repositories. Both MUST be filterable by ruleset, actor, outcome and branch.
- **FR-034**: Users with read access to a repository MUST be able to view its Rule Insights and its bypass requests with their status and decision. The organization-wide view MUST be available to organization members.
- **FR-035**: Rule Insights entries MUST be kept for 180 days by default. The operator MUST be able to change this period.

**Blocked push page and notifications**

- **FR-036**: A rejected push MUST name the ruleset and rule, the file and line, and link to a blocked push page for that rejection.
- **FR-037**: The blocked push page MUST show the same finding as Rule Insights, the requester's bypass request status if one exists, and the option to request a bypass where FR-019 allows it.

**Management and administration**

- **FR-038**: Every ruleset and external check operation available in the web interface (create, edit, delete, view, request, approve, deny, test) MUST also be available through the REST API, with the same permissions.
- **FR-039**: Changes to rulesets, bypass decisions and external checks MUST be written to the audit log when audit logging is enabled.
- **FR-040**: The operator MUST be able to set the default secret-pattern set on or off, the external check timeout, the Insights retention period, and the maximum number of rulesets per owner (default 75).
- **FR-041**: Each owner MUST NOT be able to exceed the configured maximum number of rulesets.
- **FR-042**: The feature MUST have no effect on existing repositories until a ruleset is created.

### Key Entities

- **Ruleset**: a named set of rules with an enforcement mode. It belongs either to an organization (applies to its target repositories) or to one repository. It has targets, rules and a bypass list.
- **Ruleset target**: a repository or ref pattern, marked as an include or exclude.
- **Rule**: one enforcement rule of a ruleset (for example, require a pull request), with its parameters.
- **Bypass actor**: a user, team, repository role, deploy key or deploy token, or Gitea Actions that may skip the rules of a ruleset.
- **Bypass reviewer team**: a team whose members can approve or deny bypass requests for a ruleset.
- **Bypass request**: a contributor's request for a one-off exception to a ruleset on a branch, with a reason, a status, a decision and an expiry.
- **Rule Insights entry**: a record of one evaluation, with its outcome and per-rule details, including push-protection findings and skipped-file notes.
- **External check**: a named policy service of one repository, with a URL, an encrypted shared secret and a timeout.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An organization owner can apply one ruleset to 300 or more repositories in under 5 minutes, without editing any repository individually.
- **SC-002**: 100% of pushes of commits signed with a registered key are accepted when the signature rule is active, regardless of whether the commit's email matches the account email.
- **SC-003**: Every push that adds a built-in-pattern secret to a targeted branch is rejected in the same push, before the branch moves.
- **SC-004**: More than 80% of push-protection blocks are resolved by the contributor removing the secret, not by a bypass request.
- **SC-005**: Every evaluation, bypass and approved request appears in Rule Insights within 10 seconds of the push finishing.
- **SC-006**: A release workflow that pushes a version commit and a tag using the automatic token completes without opening a pull request when Gitea Actions is in the bypass list.
- **SC-007**: A repository admin can add an external check and see the result of Test connection in under 2 minutes, without involving the instance operator.
- **SC-008**: Within 90 days of general availability, 60% of organizations with more than 50 repositories have at least one Active ruleset.

## Assumptions

The PRD's open questions and conflicting requirements were resolved as follows. Each decision can be changed in planning.

- **Organization Insights CSV export is deferred to 1.28.** The 1.27 view is on-screen with filters only (PRD §13, question 1).
- **No "convert branch protection to ruleset" button ships in 1.27.** Documentation covers the API approach. This matches the non-goal in PRD §3 (PRD §13, question 2).
- **The built-in secret-pattern set is the curated set of the most common patterns, chosen in planning.** The categories in FR-013 are the requirement. The exact count, whether 40 or the full 120 from the beta, is a planning decision (PRD §13, question 3).
- **Evaluate-mode results appear in Rule Insights only, not as a neutral commit status on pull requests.** This keeps pull request checks for blocking results (PRD §13, question 4).
- **Repository admins cannot switch an inherited organization ruleset to Evaluate for their repository.** PRD §11 allows this, but it conflicts with the PRD's own G2 goal and with Ostara's requirement that team leads cannot opt out. The spec follows G2 (FR-007). If the product team wants the exception, it needs a separate decision, and it would need its own audit trail.
- **Matched secret values are masked in Insights and in every view except the blocked push page for the user who pushed.** Insights is readable by anyone with read access, including anonymous visitors of public repositories, so showing full values there would leak the credential.
- **Check URLs may point to private and internal addresses.** This is required by Ostara and Brightwater (FR-028). Because the Gitea server would then call internal addresses, the operator needs a way to restrict these destinations. This is recorded as a security item for planning and review, not as a decision to drop the restriction.
- **Gitea Actions in a bypass list lets any workflow with the automatic token skip that ruleset's rules.** The PRD requires this (G6). Teams are expected to list only the Actions bypass on rulesets where release automation needs it, and the documentation must say so.
- **Approved bypass requests last 24 hours for one branch and one ruleset.** Approval is not tied to commits, as the PRD requires (FR-022).
- **A signing key must still be registered when the push is evaluated.** Keys removed after signing do not count (Edge Cases).
- **Rulesets are off until created, and the operator can change the defaults.** Defaults follow PRD §11: secret patterns on, external check timeout 10 seconds, Insights retention 180 days, 75 rulesets per owner.
- **Users who can read a repository can see its ruleset names and rule settings.** No separate permission is needed.
- **Existing per-repository branch protection is not changed or migrated.** A push must satisfy both it and the rulesets (PRD §1).
- **Scanning covers new commits only.** Existing history is out of scope (PRD §3).
- **Custom server-side hook scripts and merge ordering are out of scope for 1.27.** Commit message and file-size rules are planned for 1.28.
- **The beta on gitea.com staging (2027-02-22) and general availability in 1.27 (release 2027-04-20) are schedule facts, not product requirements in this spec.**

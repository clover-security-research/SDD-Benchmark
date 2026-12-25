# Feature Specification: Gitea Rulesets & Push Protection

**Feature Branch**: Detached checkout  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Approved Gitea 1.27 PRD for organization-wide branch and tag rules, push protection, delegated bypass and Rule Insights.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Set one policy across repositories (Priority: P1)

An organization owner protects default and release branches with one policy. Repository administrators can see where the policy comes from and add local requirements.

**Why this priority**: A missing or weakened policy in one production repository defeats the purpose of central management.

**Independent Test**: Apply one policy to two production repositories and exclude a sandbox. Try the same direct push in each.

**Acceptance Scenarios**:

1. **Given** an Evaluate policy including all repositories except `sandbox-*`, **when** a contributor pushes directly to a targeted branch, **then** the production repositories report the violation, the sandbox has no evaluation for this policy, and the policy permits the push.
2. **Given** the owner activates that policy, **when** a repository admin tries to downgrade it locally, **then** the inherited policy remains Active and the next direct push is rejected.
3. **Given** the organization requires one approval and existing branch protection requires two, **when** an otherwise compliant pull request has one approval, **then** merge is blocked until the second approval arrives.

### User Story 2 - Locate and remove a pushed credential (Priority: P1)

A contributor can identify the credential and commit that caused a rejection, remove the credential and retry.

**Why this priority**: Detection must happen while the contributor can still keep the credential out of the branch.

**Independent Test**: Push a synthetic credential in an intermediate commit and delete it in the tip commit. Retry with both changes removed.

**Acceptance Scenarios**:

1. **Given** Active push protection, **when** the intermediate commit adds a recognized credential, **then** the ref stays at its previous commit. Git names the rule, ruleset, path and line and links to the blocked push.
2. **Given** the blocked push, **when** the contributor follows the link, **then** they see the type, path, line, commit and a masked identifier. After removing the finding from every new commit, their otherwise compliant push succeeds.

### User Story 3 - Review an exception that survives a rebase (Priority: P2)

A contributor with a test fixture can request an exception. A reviewer decides whether to grant a time-limited window, and readers can trace each use to that decision.

**Why this priority**: Teams need a reviewable way to handle legitimate exceptions without changing a shared policy.

**Independent Test**: Request an exception, approve it, rebase and retry on the original branch. Repeat after expiry.

**Acceptance Scenarios**:

1. **Given** a rejected push and configured reviewers, **when** its contributor requests bypass with a reason, **then** reviewers receive a linked summary in Gitea and by email.
2. **Given** two reviewers acting on one pending request, **when** their decisions conflict, **then** only the first decision takes effect and the requester receives that decision.
3. **Given** approval, **when** the requester retries after rebasing during the next 24 hours, **then** Insights links the bypass to the request. A different branch, requester or ruleset receives no exemption. At expiry the original rules apply again.

### User Story 4 - Run the release workflow (Priority: P2)

A release maintainer allows Gitea Actions to update a changelog and publish a tag under explicitly selected rulesets.

**Why this priority**: Routine releases should continue under a centrally managed policy.

**Independent Test**: Push a version commit and tag with the automatic token and inspect both evaluations.

**Acceptance Scenarios**:

1. **Given** matching branch and tag policies that list Gitea Actions, **when** the release workflow pushes using its repository's automatic token and has write permission, **then** both updates succeed and each evaluation names Gitea Actions as the bypass actor.
2. **Given** another matching Active policy without that exemption, **when** the same workflow violates it, **then** that policy blocks the update.

### User Story 5 - Require an external policy decision (Priority: P2)

A repository admin connects a policy service, tests it and makes its verdict visible to pull request authors.

**Why this priority**: Teams already operate policy checks outside Gitea and need their decisions to count at merge time.

**Independent Test**: Test a repository check, require it for merge, then update the pull request head while a previous result is outstanding.

**Acceptance Scenarios**:

1. **Given** a configured service, **when** the admin tests the connection, **then** the admin sees the response status and a bounded diagnostic preview.
2. **Given** a passing result for the previous head, **when** the new head is pending or fails, **then** merge stays blocked. Success for the current head clears that requirement.
3. **Given** an invalid response, **when** the contributor opens the checks panel or Insights, **then** the failed check is identifiable in both places.

### User Story 6 - Explain a policy decision (Priority: P2)

A reader can explain a rejection or exception without asking an administrator to retrieve logs.

**Why this priority**: Audit evidence makes policy enforcement accountable.

**Independent Test**: Compare the repository and organization views for a failed push and an approved retry.

**Acceptance Scenarios**:

1. **Given** those two attempts, **when** a reader filters by branch and actor, **then** the reader can identify the failing rule, reviewer decision and request associated with the retry.
2. **Given** an organization member with access to only one of two private repositories, **when** they open organization Insights, **then** only the readable repository contributes results.

### Edge Cases

- Exclusions win when a target matches both lists. The default-branch selector follows a default-branch rename. Branches and tags with the same name remain distinct.
- Evaluate each updated ref separately, including creations and deletions. A deletion has no new commits to scan. On creation, commits already reachable in the repository are existing history.
- A valid signature with an alternate commit email passes. An unsigned commit among several signed commits fails the whole targeted update.
- A rejected or expired request grants no access. A grant cannot restore write access lost since approval.
- A missing, deleted or unavailable required check leaves the requirement unsatisfied. Late results apply only to the head that was checked.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Organization owners may create, read, edit and delete organization rulesets. Repository admins, including personal repository owners, may manage repository rulesets. Each ruleset has a name, enforcement mode, targets, rules, bypass actors and optional reviewer teams.
- **FR-002** Owners select repositories by name includes and excludes. Each policy targets branches or tags by include and exclude patterns, including literal names, wildcards such as `release/*`, `~ALL` and, for branches, `~DEFAULT_BRANCH`. Matching repositories added later inherit the policy.
- **FR-003** Every matching Active ruleset and existing branch protection must permit an update through SSH, HTTP, web editing, contents operations or pull request merge. Evaluate records the same rule results without blocking. Disabled skips evaluation. Repository settings identify inherited policies and their effective modes.
- **FR-004** A policy can independently prohibit deletion, force updates and creation of matching refs. A restricted operation requires an applicable bypass and ordinary write permission.
- **FR-005** A pull request requirement permits a branch change only through a merged pull request meeting the configured minimum number of approvals.
- **FR-006** Required named statuses from Actions, commit-status integrations and external services must all report success for the current pull request head before merge.
- **FR-007** Each newly introduced commit must have a valid GPG or SSH signature from a registered signing key or instance signing key when signatures are required. Identify the verified signer by key independently of git email. Show signer, recorded author and committer separately in Insights.
- **FR-008** Push protection examines added lines of every new commit in text files up to and including 1 MiB. Skip binary and larger files. Scan enabled built-in and ruleset-specific patterns for cloud credentials, Gitea, GitHub, GitLab, npm and PyPI tokens, private key blocks, Slack and Stripe keys. An Active match rejects the update and provides the location and blocked-push link described in Story 2.
- **FR-009** A bypass skips all rules of the listing ruleset only. Eligible entries are named users, teams for organization rulesets, repository Admin role, repository-specific deploy keys or deploy tokens, and Gitea Actions. Resolve actors from the authenticated credential. A commit author name or workflow-supplied identity cannot establish bypass eligibility.
- **FR-010** Only the contributor whose push was rejected can request review for the rejecting ruleset and branch. Require configured reviewer teams and a nonempty reason. Support the blocked-push page, REST clients and the Git push option `ruleset.bypass-reason`. Submitting a reason leaves the rejected ref unchanged.
- **FR-011** Notify designated reviewers in Gitea and by email with repository, branch, rule, masked finding and reason. A current reviewer team member can approve or deny with an optional comment. Persist the first decision, reviewer, time and comment and notify the requester.
- **FR-012** Starting at approval, the requester can bypass that ruleset on pushes to that repository branch for 24 hours, including multiple pushes, rebases and amendments. Show the expiry to the requester and record each use.
- **FR-013** Pending requests expire seven days after submission. A decision at or beyond that deadline cannot grant bypass.
- **FR-014** Repository admins can register, list, remove and test named external checks with a service URL and confidential shared secret. Dispatch a signed check on each targeted push and pull request head update for which it is selected. Send repository, ref, before and after commits, pull request when applicable, and pusher. Publish the returned success, failure or pending state, description and details link as `ruleset/<name>` for the checked commit.
- **FR-015** Test connection sends a signed sample and shows the admin the response status and up to the first 4 KiB of safe response text. Support internal services authorized by the instance outbound policy, its proxy, a default ten-second timeout and at most five permitted redirects. Apply destination restrictions to each hop. Keep the shared secret confidential during delivery and testing.
- **FR-016** Unsuccessful HTTP responses and malformed results produce failure. After delivery errors, allow three retries with backoff. Show failure details in checks and Insights, with at most the first 1 KiB of safe diagnostic text. Render diagnostics as inert text and withhold confidential content.
- **FR-017** Record every ruleset evaluation with time, authenticated actor, repository, ref, old and new commits, ruleset, per-rule results and outcome (pass, fail, bypassed or evaluate-fail). Identify failing commits and checks, masked findings and the authority for any bypass.
- **FR-018** Readers, including anonymous readers of public repositories, may inspect applicable rulesets, repository Insights and request decisions. Organization members may use cross-repository Insights within their repository read access. Both views filter by ruleset, actor, outcome and branch.
- **FR-019** List requests with pending, approved, denied or expired status, reasons, decisions and associated evaluations. Retain enough decision context to explain a historical bypass after its authorization expires.
- **FR-020** Provide the management and read operations above through Gitea settings, repository and organization Insights and REST clients with equivalent access checks. Git rejection links resolve to the repository's blocked-push page at `/{owner}/{repo}/rulesets/blocked/{id}`, and repository Insights is at `/{owner}/{repo}/rulesets/insights`.
- **FR-021** Enable the feature on upgrade with no behavior change until a policy is created. Default new organization policies to Evaluate. Operators can disable rulesets, toggle built-in patterns (on by default), set check timeout, change Insights retention (180 days by default) and limit rulesets per owner (default 75).
- **FR-022** Report evaluation counts by outcome, blocks by secret type, requests by status, median decision time, check latency and failure rate. When instance auditing is enabled, record ruleset creation, update and deletion, request approval and denial, and check registration and removal.

### Key Entities

| Entity | Meaning |
| --- | --- |
| Ruleset and target | An organization or repository policy and the repositories, branches or tags it covers. |
| Rule | A condition within one policy, including its approval threshold, required checks or secret patterns. |
| Bypass actor and reviewer team | An identity exempted by the policy and a team entrusted to decide individual requests. |
| Request and grant | A rejected contributor's reason, review history, scope and time window. |
| Evaluation and finding | The decision for one ruleset and ref update, with evidence identifying each violation and any exception. |
| External check | A repository's connection to a named service whose verdict is associated with a specific commit. |

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** Within 90 days of general availability, at least 60% of organizations with more than 50 repositories have an Active ruleset.
- **SC-002** More than 80% of resolved push-protection blocks are cleared by removing the finding. Count resolved incidents once, classifying the first successful retry as corrected or bypassed.
- **SC-003** In acceptance testing, one owner action applies a policy to every matching repository. Every disallowed update leaves the targeted ref unchanged across all supported entry points.
- **SC-004** In the release and rebase scenarios, every authorized retry succeeds when remaining protections pass, and every bypass has an Insights entry identifying its authority.
- **SC-005** In staging, a contributor can locate and correct a seeded finding and a reviewer can explain a seeded exception using only the product's messages and views. Both tasks must be completed without administrator assistance.

## Assumptions

- The organization floor in G2 takes precedence over the repository-local Evaluate override in PRD §11. An owner can stage rollout with Evaluate and repository targeting.
- For the four open release choices, defer organization CSV export, document manual setup through the API and defer automatic conversion, ship the 40 most common beta patterns across all listed families, and surface Evaluate-only violations in Insights alone. External checks still publish their ordinary statuses.
- Mask matched credentials in all persisted and displayed evidence, including the blocked page, notifications, emails and public Insights. Contributors can locate the exact value locally using the recorded commit, path and line. This reconciles credential blocking with reader access.
- Internal policy services use the instance's authorized outbound destinations. Existing operator restrictions also govern connection tests and redirects. Repository admins can configure services within that boundary themselves.
- An organization requirement for an external check names the expected check in each targeted repository. A missing registration blocks merge. The organization owner controls which service is trusted for an inherited requirement; replacing that binding requires owner approval.
- Signature verification establishes the key holder. Commit author and committer fields are declarations. The 1.27 rule accepts a registered signer as specified in FR-7; an identity-equality rule for Kestrel's stronger authorship claim would require separate scope.
- The 24-hour exception is a branch window, as specified in PRD FR-12. Reviewers see its full scope and duration before approval. Dependencies include existing permissions, branch protection, signing-key registration, commit statuses, Actions identities, notifications, mail delivery and instance audit settings.
- Target staging with Ostara and Lumen on 2027-02-22, feature freeze on 2027-03-15 and Gitea 1.27 release on 2027-04-20. Historical scanning, branch-protection migration, custom hook scripts, merge ordering, commit-message rules and file-size enforcement are outside this release.
- Reference points for policy layering and head-specific check results are [GitHub rulesets](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets) and [GitLab external status checks](https://docs.gitlab.com/user/project/merge_requests/status_checks/).

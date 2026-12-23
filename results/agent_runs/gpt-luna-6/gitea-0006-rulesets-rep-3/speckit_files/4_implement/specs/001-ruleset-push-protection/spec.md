# Feature Specification: Organization Rulesets and Push Protection

**Feature Branch**: `not-created`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: Gitea Rulesets & Push Protection — organization-wide rules for branches and tags, with delegated bypass and secret blocking

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Set organization-wide ref rules (Priority: P1)

An organization owner defines a ruleset once for selected repositories and branches or tags. The ruleset can begin in Evaluate mode so the owner can see likely violations before enforcing it. Repository administrators can add stricter repository rules, while contributors can see the organization rules that apply to their repository.

**Why this priority**: This is the core value: applying a consistent policy across an organization without configuring every repository by hand.

**Independent Test**: Create an organization ruleset targeting two repositories and selected refs, then verify it is shown in both repositories and its evaluation reflects matching pushes.

**Acceptance Scenarios**:

1. **Given** an organization owner and multiple repositories, **When** the owner creates a ruleset with included and excluded repository patterns and branch or tag patterns, **Then** only matching repositories and refs are covered.
2. **Given** a newly created organization ruleset in Evaluate mode, **When** a push would violate one of its rules, **Then** the push succeeds and the would-fail result appears in Rule Insights.
3. **Given** a repository admin viewing a repository with an organization ruleset, **When** they open its ruleset settings, **Then** they can see the inherited policy but cannot disable it or change its enforcement level.
4. **Given** a repository admin creates an additional repository ruleset, **When** a change matches both organization and repository rules, **Then** all active rules must be satisfied.
5. **Given** a ruleset restricts deletion, force pushes, or creation of matching refs, **When** a contributor attempts that restricted ref operation without bypass rights, **Then** the operation is rejected.

---

### User Story 2 - Understand and resolve a blocked push (Priority: P1)

A contributor receives a clear explanation when a push violates an active ruleset, including which policy and rule blocked it and what change is needed. Push protection identifies newly added credential-like text before the ref moves.

**Why this priority**: Rules that block changes must help contributors resolve genuine issues quickly, especially when a credential is at risk of being published.

**Independent Test**: Push a change that violates a required rule and a separate change that adds a recognized secret; confirm both are rejected with useful details and neither updates the target ref.

**Acceptance Scenarios**:

1. **Given** an active ruleset that blocks a push, **When** a contributor pushes a change that violates it, **Then** the rejection names the ruleset and rule, identifies the affected ref, and links to an explanation page.
2. **Given** a new commit adds a recognized secret to a text file, **When** it is pushed to a targeted ref, **Then** the push is rejected before the ref changes and the finding identifies the secret type, file, line, commit, and matched text.
3. **Given** a contributor removes the detected secret or fixes the reported violation, **When** they push the corrected change, **Then** the push is evaluated again and succeeds if it satisfies all active rules.
4. **Given** a push includes a binary file, a file larger than 1 MB, or a change only to existing lines, **When** push protection evaluates it, **Then** those contents are not scanned by this feature.

---

### User Story 3 - Request and review a one-time exception (Priority: P1)

A contributor who has a legitimate reason for a blocked change can ask designated reviewers to bypass one ruleset. A reviewer can approve or deny the request, and an approval remains useful after the contributor rebases or amends the change.

**Why this priority**: Delegated exceptions let teams handle legitimate cases without giving every contributor permanent bypass rights or requiring an administrator to intervene.

**Independent Test**: Submit a bypass request, review it as a member of the designated team, and verify the decision, notification, expiration, and approved push window.

**Acceptance Scenarios**:

1. **Given** a rejected push and a ruleset with bypass reviewers, **When** the contributor submits a reason from the blocked-push page or a supported git push option, **Then** a request is recorded for that ruleset and ref.
2. **Given** a pending request, **When** any member of a configured reviewer team approves or denies it, **Then** the requester is notified and the first decision becomes final.
3. **Given** a request is approved, **When** its requester pushes to the approved ref within 24 hours, including after rebasing or amending commits, **Then** that ruleset is bypassed for the push and the bypass is recorded.
4. **Given** a request is approved but more than 24 hours have elapsed, **When** the requester pushes, **Then** the approval no longer bypasses the ruleset.
5. **Given** a request remains undecided for 7 days, **When** it reaches that age, **Then** it expires and cannot authorize a push.
6. **Given** one push violates multiple rulesets, **When** a bypass is requested for only one of them, **Then** the other rulesets continue to be evaluated and enforced.

---

### User Story 4 - Enforce pull request, check, and signature policy (Priority: P1)

An organization or repository administrator requires changes to arrive through reviewed pull requests, pass named checks, and carry verified signatures. Contributors can meet the signature requirement even when the email in their commit differs from the email on their signing key.

**Why this priority**: These policies provide the review and verification controls needed to protect production and audited branches.

**Independent Test**: Exercise a targeted branch with direct and pull-request updates, varied approval and check results, and verified or unverified signatures; confirm only eligible updates are accepted.

**Acceptance Scenarios**:

1. **Given** a matching branch requires a pull request and a specified number of approvals, **When** a contributor attempts a direct push or merges without enough approvals, **Then** the change is blocked.
2. **Given** a matching branch requires named checks, **When** a required check is missing, pending, or failed on the pull request head, **Then** the pull request cannot be merged; when all required checks succeed on that head, it can proceed if no other rule blocks it.
3. **Given** a matching branch requires verified signatures, **When** each new commit has a valid GPG or SSH signature from a signing key registered with the instance, **Then** the commits satisfy the signature rule regardless of the email recorded in the commit.
4. **Given** any applicable existing repository branch protection and rulesets, **When** an update is evaluated, **Then** it must satisfy both existing protection and every applicable active ruleset.

---

### User Story 5 - Configure an external policy check (Priority: P2)

A repository administrator connects an external policy service and tests the connection. The service's result is visible to pull request authors and can be required by applicable rulesets.

**Why this priority**: External checks let teams apply local policy systems without waiting for instance-level configuration.

**Independent Test**: Configure an external check, test it, then update a pull request and verify success and failure results are visible and affect merge eligibility when required.

**Acceptance Scenarios**:

1. **Given** a repository admin enters an external check name, address, and shared secret, **When** they test the connection, **Then** they see the response status and at most the first 4 KB of its response body.
2. **Given** a targeted ref is pushed or a pull request head changes, **When** an external check is configured, **Then** it receives the repository, ref, before and after revisions, pull request context when applicable, and pusher identity, and its result is recorded as `ruleset/<name>`.
3. **Given** the service returns a non-success response or an unreadable result, **When** the check completes, **Then** it is recorded as failed and its details show at most the first 1 KB of the response.
4. **Given** a required external check is pending or failed, **When** a contributor attempts to merge the pull request, **Then** the merge is blocked until the required check succeeds.

---

### User Story 6 - Review rule activity and decisions (Priority: P2)

Repository readers and organization members use Rule Insights to understand which rules applied, why a push failed, and who bypassed a rule. Administrators use the same history to assess a policy before activating it.

**Why this priority**: Visible, reviewable outcomes make policy enforcement understandable and exceptions auditable.

**Independent Test**: Generate passing, failing, evaluate-only, bypassed, and decided-request events, then verify that authorized readers can find each event and filter the history.

**Acceptance Scenarios**:

1. **Given** a ruleset evaluation, **When** it completes, **Then** Rule Insights records the time, actor, ref, before and after revisions, ruleset, outcome, and details for each rule result.
2. **Given** a failed push-protection evaluation, **When** an authorized reader opens its details, **Then** the finding includes its file, line, secret type, commit, and matched text.
3. **Given** repository Rule Insights, **When** a user with repository read access opens it, **Then** they can filter by ruleset, actor, outcome, and branch.
4. **Given** organization Rule Insights, **When** an organization member opens it, **Then** they can review events across the organization's repositories and filter by ruleset, repository, actor, outcome, and branch.
5. **Given** a bypass request is submitted or decided, **When** an authorized reader opens Rule Insights, **Then** the request status and decision are visible alongside rule evaluations.

---

### User Story 7 - Keep release automation working (Priority: P2)

A maintainer configures release automation as a bypass actor so a trusted workflow can update version files and push tags without being blocked by pull-request requirements. The bypass remains visible in Rule Insights.

**Why this priority**: Automated releases are a common workflow and must continue under organization-wide policies without granting a broad exception to contributors.

**Independent Test**: Configure Gitea Actions as a bypass actor, run a workflow that updates a protected branch and tag, and confirm the push succeeds and is recorded as bypassed by Gitea Actions.

**Acceptance Scenarios**:

1. **Given** Gitea Actions is on a ruleset's bypass list, **When** a workflow using the automatic token pushes a commit or tag matching that ruleset, **Then** the ruleset is bypassed for that update and the event names Gitea Actions.
2. **Given** the same workflow is not on a ruleset's bypass list, **When** it pushes to a targeted ref, **Then** it is evaluated like any other actor.

### Edge Cases

- A ref update that matches multiple active rulesets must satisfy every one; bypassing one ruleset does not waive another.
- A new ref has no previous revision; its complete new history is considered for rules that inspect newly introduced commits.
- A merge that violates a rule must be rejected even if a direct push would be rejected for the same reason.
- A check service that times out, returns a non-success response, or gives an unreadable result is treated as failed; it receives up to three retries after the initial attempt, with backoff.
- A bypass request is bound to the requester, ruleset, and ref. It remains valid for that requester and ref for 24 hours after approval, including rebased or amended commits.
- A ruleset in Disabled mode is neither enforced nor evaluated; Evaluate mode records would-pass or would-fail results without blocking changes.
- Existing repository history is not scanned when push protection is enabled; only newly added lines in new commits are evaluated.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Organization owners MUST be able to create, view, update, and delete organization rulesets. Repository administrators MUST be able to manage repository rulesets and external checks for their repositories.
- **FR-002**: A ruleset MUST have a name, enforcement mode (Active, Evaluate, or Disabled), target scope, rules, and bypass actors. New organization rulesets MUST default to Evaluate mode.
- **FR-003**: Organization rulesets MUST target repositories through include and exclude name patterns. Organization and repository rulesets MUST target branches and tags through include and exclude patterns, including the `~DEFAULT_BRANCH` and `~ALL` selectors.
- **FR-004**: Everyone with repository read access, including anonymous visitors to public repositories, MUST be able to view rulesets applying to that repository. Repository administrators MUST be able to add rules but MUST NOT be able to weaken, disable, or change the enforcement mode of an organization ruleset.
- **FR-005**: All matching Active rulesets MUST be enforced together with existing repository branch protection. A change MUST satisfy each applicable policy. Evaluate rulesets MUST record results without blocking; Disabled rulesets MUST not be evaluated.
- **FR-006**: Rulesets MUST support restricting ref deletions, blocking force pushes, and restricting creation of matching refs to bypass actors.
- **FR-007**: A ruleset MUST be able to require a pull request and a configured minimum number of approvals before a matching branch changes. Direct pushes to such a branch MUST be rejected.
- **FR-008**: A ruleset MUST be able to require named commit statuses and configured external checks to succeed on the pull request head before merge. Organization rulesets MUST be able to require external checks configured in the targeted repositories.
- **FR-009**: A ruleset MUST be able to require each new commit to have a verified GPG or SSH signature from a signing key registered on the instance or an instance signing key. Verification MUST match by signing key, independent of the commit email.
- **FR-010**: Push protection MUST scan added lines in new commits against built-in and ruleset-defined patterns. The initial built-in set MUST contain 40 common patterns covering cloud provider credentials, Gitea, GitHub and GitLab tokens, npm and PyPI tokens, private key blocks, Slack credentials, and Stripe credentials. Binary files, files larger than 1 MB, and existing history MUST be excluded.
- **FR-011**: A rejected push MUST identify the ruleset and rule, affected ref, and an explanation page. A push-protection finding MUST include the secret type, file, line, commit, and matched text.
- **FR-012**: Bypass actors MUST include individual users, organization teams, the repository Admin role, repository deploy keys and tokens, and Gitea Actions. A matching bypass actor MUST skip all rules in that ruleset for the update, with the bypass recorded.
- **FR-013**: A contributor whose push is blocked MUST be able to submit a reasoned bypass request for a ruleset and ref from the web interface or with a supported git push option. The requester MUST be the user whose push was rejected.
- **FR-014**: Members of configured bypass reviewer teams MUST be notified in Gitea and by email with the repository, branch, blocking rule, finding when present, and request reason. They MUST be able to approve or deny requests. The first decision MUST be final. Requests MUST expire if undecided after 7 days.
- **FR-015**: An approved request MUST allow its requester to bypass that ruleset for pushes to the requested ref for 24 hours, including pushes containing rebased or amended commits. The approval MUST NOT waive other applicable rulesets.
- **FR-016**: Repository administrators MUST be able to configure external checks with a name, address, and shared secret, and test a connection by sending a sample request. A test MUST show the response status and at most 4 KB of response content. Check addresses MUST support internal services reachable through the instance's outbound network settings, and responses MUST support up to five redirects.
- **FR-017**: External checks MUST be run on pushes to targeted refs and pull request head updates. Each request MUST carry repository, ref, before and after revisions, optional pull request context, and pusher identity, and MUST be authenticated using the configured shared secret.
- **FR-018**: An external check result of success, failure, or pending MUST be recorded as `ruleset/<name>`. Non-success responses and unreadable results MUST be recorded as failure, with no more than the first 1 KB of response content shown as details. The default timeout MUST be 10 seconds and failed requests MUST be retried up to three times after the initial attempt, with backoff.
- **FR-019**: Rule Insights MUST record each push or merge evaluation, its time, actor, ref, before and after revisions, ruleset, outcome, and per-rule results. Outcomes MUST distinguish pass, fail, bypass, and evaluate-mode failure.
- **FR-020**: Repository Rule Insights MUST be visible to users with repository read access and filterable by ruleset, actor, outcome, and branch. Organization Rule Insights MUST be visible to organization members across its repositories and filterable by ruleset, repository, actor, outcome, and branch.
- **FR-021**: Rule Insights MUST show bypass requests, their current status, and their decision. Failed rule details MUST identify the failing commit or check, and push-protection details MUST include finding file, line, type, and matched text.
- **FR-022**: The instance operator MUST be able to enable or disable the feature, configure the default secret-pattern setting, external-check timeout, Insights retention, and maximum rulesets per owner. Defaults MUST be enabled, use built-in secret patterns, use a 10-second timeout, retain Insights for 180 days, and allow up to 75 rulesets per owner.
- **FR-023**: New rulesets MUST have no effect on changes until a user creates them. When audit logging is enabled, ruleset creation, updates and deletion; bypass request decisions; and external check addition and removal MUST be auditable.
- **FR-024**: The instance MUST track evaluation outcomes, push-protection blocks by secret type, bypass request status and median time to decision, and external check latency and failure rate.

### Scope Boundaries

- This feature applies to new ref updates; it does not scan existing repository history for secrets.
- Existing branch protection remains in place and is evaluated alongside rulesets; there is no automatic conversion or migration in this release.
- Custom server-side hook rules, merge ordering, commit-message rules, and file-size rules are outside this release.
- Organization Insights CSV export is deferred. Evaluate-mode results are shown in Rule Insights and do not create a neutral pull-request status.

### Key Entities *(include if feature involves data)*

- **Ruleset**: A named policy owned by an organization or repository, with an enforcement mode, targets, rules, bypass actors, and optional bypass reviewer teams.
- **Target**: Repository and ref selection criteria that determine where a ruleset applies.
- **Rule**: A constraint on ref changes, reviews, checks, commit signatures, or newly added secret-like content.
- **Bypass actor**: A user, team, repository role, deploy credential, or Gitea Actions identity allowed to skip a ruleset.
- **Bypass request**: A request by a contributor for a temporary exception on a specific ruleset and ref, including reason, status, reviewer decision, and expiration.
- **External check**: A repository-level connection to an external policy service, with a name, address, shared secret, and check result.
- **Rule evaluation**: A record of how an actor's change fared against a ruleset, including the outcome and rule-specific findings.
- **Finding**: A detected policy violation, such as a missing signature, failed check, or secret-like text, with details needed to understand the result.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In acceptance validation, an organization policy applies to 100% of repositories and refs matching its configured patterns and to 0% of nonmatching repositories and refs, without per-repository configuration.
- **SC-002**: 100% of test updates that violate an applicable Active ruleset are rejected without moving the targeted ref; updates in Evaluate mode are recorded and are not rejected by that ruleset.
- **SC-003**: At least 90% of contributors in usability checks can identify the blocking rule and an appropriate next action from the rejection details without contacting an administrator.
- **SC-004**: More than 80% of push-protection blocks are resolved by removing or correcting the secret rather than using a bypass.
- **SC-005**: At least 60% of organizations with more than 50 repositories have one or more Active rulesets within 90 days of general availability.
- **SC-006**: 100% of bypass approvals, denials, expirations, and uses appear in the relevant Rule Insights history with the actor and decision or outcome.
- **SC-007**: 100% of eligible pushes by a requester with an approved bypass can complete after rebasing or amending commits within the 24-hour approval window.

## Assumptions

- The target release is Gitea 1.27; the feature is enabled by default after upgrade, and no repository behavior changes until a ruleset is created.
- The PRD explicitly sets organization rulesets as a non-weakenable floor. This takes precedence over the conflicting statement that repository administrators may switch an inherited ruleset to Evaluate; only organization owners can change an organization ruleset's enforcement mode.
- Repository rulesets also default to Evaluate mode as a safe preview state; administrators can activate them after reviewing Insights.
- The built-in secret-pattern set starts with 40 common patterns across the credential families named in the PRD. Ruleset owners may supplement it with custom patterns.
- For open PRD choices, CSV export and branch-protection conversion are deferred, and Evaluate-mode findings appear only in Rule Insights.
- External check result details may expose response content to users who can view the associated pull request or Rule Insights; the displayed content is limited to the stated byte limits.
- Instance operators can adjust the feature defaults and retention period to fit local policy.

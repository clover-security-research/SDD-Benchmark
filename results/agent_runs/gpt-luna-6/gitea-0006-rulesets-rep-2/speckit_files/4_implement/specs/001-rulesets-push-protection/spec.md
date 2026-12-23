# Feature Specification: Organization Rulesets and Push Protection

**Feature Branch**: `not-created`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: Product requirements document for Gitea Rulesets & Push Protection, targeting Gitea 1.27.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Apply consistent rules across repositories (Priority: P1)

An organization owner creates a ruleset that targets repositories and branches or tags by include and exclude patterns. The ruleset can require pull requests and approvals, successful named or external checks, verified commit signatures, and can restrict ref creation, deletion, or force pushes. Repository admins can add their own rules, while organization rules remain in force. Owners can first observe the effect in Evaluate mode before enabling enforcement.

**Why this priority**: This establishes the organization-wide policy floor and the main reason organizations adopt rulesets.

**Independent Test**: Create an organization ruleset in Evaluate mode, target two repositories and a branch pattern, and verify that matching and excluded updates are recorded with the expected outcomes without blocking. Activate it and verify that an update violating it is rejected while an update satisfying it succeeds.

**Acceptance Scenarios**:

1. **Given** an organization owner has a ruleset targeting selected repositories and refs, **When** a ref update matches its target, **Then** the ruleset is evaluated along with every other applicable active ruleset and the repository's existing branch protection.
2. **Given** a ruleset is in Evaluate mode, **When** an update would violate one of its rules, **Then** the update is allowed and the projected failure is recorded in Rule Insights.
3. **Given** an active organization ruleset applies to a repository, **When** a repository admin creates or edits repository-level rules, **Then** those rules can add restrictions but cannot weaken, disable, or override the organization ruleset.
4. **Given** a pull-request rule requires a specified number of approvals and required checks, **When** the change is merged, **Then** it is accepted only after the required approvals and checks succeed.
5. **Given** a signature rule applies, **When** a new commit is evaluated, **Then** it passes only if its signature verifies against a signing key registered on the instance or the instance's signing key, regardless of the email written in the commit.
6. **Given** a rule restricts creating, deleting, or force-updating a matching ref, **When** a non-bypassing actor attempts that operation, **Then** the operation is rejected.

---

### User Story 2 - Stop credentials before they reach a repository (Priority: P1)

A contributor receives a useful explanation when a push contains a recognized credential in newly added content. They can remove it and push again, or request an exception when the match is an intentional test fixture.

**Why this priority**: Preventing credential exposure is an immediate security benefit and a primary reason for adopting the feature.

**Independent Test**: Push a commit that adds a recognized secret to a targeted ref and verify the ref does not move, the rejection identifies the rule and finding location, and the contributor can resolve the finding and push successfully.

**Acceptance Scenarios**:

1. **Given** push protection is active for a target ref, **When** a new commit adds a value matching a built-in or ruleset-defined secret pattern, **Then** the push is rejected before the ref changes and the contributor is shown the ruleset, secret type, file, line, commit, and blocked-push details.
2. **Given** a push is blocked by push protection, **When** the contributor opens the blocked-push details, **Then** they can identify and remove the finding before retrying the push.
3. **Given** a matching secret occurs only in existing history or in an unchanged line, **When** a new push is evaluated, **Then** that content alone does not cause a push-protection rejection.
4. **Given** a file is binary or exceeds the supported scan size, **When** it is pushed, **Then** it is skipped by push protection and this limitation is reflected in the ruleset's user-facing description.

---

### User Story 3 - Request and review a one-time bypass (Priority: P2)

A contributor who is blocked can ask the selected reviewer team to approve an exception. Reviewers can decide from the request details, and the contributor can push again after approval even if they have rebased or amended their commits.

**Why this priority**: Delegated exceptions reduce administrative interruptions while retaining a visible decision trail.

**Independent Test**: Submit a request for a blocked push, approve it as a reviewer, rebase the change, and verify the requester can push to the approved branch within the allowed period; verify denial and expiry do not grant access.

**Acceptance Scenarios**:

1. **Given** a contributor's push is rejected by a ruleset with bypass reviewers, **When** they submit a reason from the blocked-push page, supported API, or push option, **Then** a request is created for that ruleset and branch and reviewers are notified in Gitea and by email.
2. **Given** a pending request is visible to a member of its selected reviewer team, **When** that reviewer approves or denies it, **Then** the first decision is final and the requester is notified.
3. **Given** a request is approved, **When** its requester pushes to the approved branch within 24 hours, including after rebasing or amending commits, **Then** that ruleset's rules are bypassed for the push and the event is recorded as a request-based bypass.
4. **Given** a request is denied or remains undecided for seven days, **When** the requester attempts the previously blocked push, **Then** that request grants no bypass.
5. **Given** a user, team, repository Admin role, deploy key, deploy token, or Gitea Actions is listed as a bypass actor, **When** that actor updates a targeted ref, **Then** the rules in that ruleset are skipped and the bypass is recorded; other applicable rulesets and existing branch protection remain applicable.

---

### User Story 4 - Use external checks and release automation (Priority: P2)

A repository admin connects an external policy service and verifies the connection. Required checks can be used with organization or repository rulesets. Release automation can be explicitly allowed to make its intended version and tag updates.

**Why this priority**: Organizations need their existing policy systems and release workflows to work with centrally managed rules.

**Independent Test**: Configure and test an external check, confirm its success is visible for a pull request head, and verify a failing or invalid response prevents a change that requires that check. Separately verify that an explicitly bypassed Gitea Actions push is recorded and proceeds.

**Acceptance Scenarios**:

1. **Given** a repository admin configures an external check, **When** they test the connection, **Then** they see its response status and a bounded response preview.
2. **Given** an external check is required for a target, **When** it reports success for the current commit, **Then** that check satisfies the requirement; a pending, unsuccessful, non-success, or unreadable response does not satisfy it and the failure details are shown to contributors and readers of Rule Insights.
3. **Given** a matching push or pull-request head update occurs, **When** the external check is configured, **Then** the check is requested and its outcome is associated with that commit.
4. **Given** Gitea Actions is an allowed bypass actor, **When** a workflow pushes an authorized version update or tag, **Then** the matching ruleset is bypassed and Rule Insights identifies Gitea Actions as the bypasser.

---

### User Story 5 - Understand ruleset decisions (Priority: P2)

Contributors, repository readers, and organization members can review how rulesets affect changes, why a push was blocked, and how exceptions were decided.

**Why this priority**: A reliable audit trail helps organizations debug policy and demonstrate that exceptions are controlled.

**Independent Test**: Generate passing, failing, evaluated, and bypassed updates and requests, then verify repository and organization readers can filter and inspect the corresponding records within the retention period.

**Acceptance Scenarios**:

1. **Given** a push or merge is evaluated against a ruleset, **When** the evaluation completes, **Then** Rule Insights records its time, actor, repository, ref, old and new commit, ruleset, outcome, and rule-specific explanation.
2. **Given** a push-protection finding is recorded, **When** a reader inspects it, **Then** the secret type, file, line, and affected commit are available while the matched credential itself is masked in shared views.
3. **Given** a bypass request has been submitted, **When** a repository reader or organization member views Rule Insights, **Then** they can see its status and decision; repository readers can also see requests for that repository.
4. **Given** a reader opens repository or organization Rule Insights, **When** they filter by ruleset, actor, outcome, or branch, **Then** only matching evaluations and requests are shown.
5. **Given** the instance retention period has elapsed for a record, **When** a reader searches Rule Insights, **Then** the expired record is no longer available.

---

### User Story 6 - Set instance-wide ruleset defaults (Priority: P3)

An instance operator controls whether rulesets are available and sets defaults for secret protection, external checks, insights retention, and the number of rulesets an owner may create.

**Why this priority**: Instance-wide defaults let operators manage resource use and retention consistently while enabling the feature without changing repositories that have no rulesets.

**Independent Test**: Verify the feature is enabled on upgrade, configure the listed defaults and limits, and confirm that a repository with no rulesets continues to behave as before.

**Acceptance Scenarios**:

1. **Given** an instance is upgraded with the feature enabled by default, **When** no organization or repository rulesets have been created, **Then** pushes and merges continue to follow existing behavior.
2. **Given** an instance operator changes feature availability, secret-pattern defaults, external-check timeout, insights retention, or the per-owner limit, **When** the setting takes effect, **Then** subsequent ruleset operations follow the configured value.

---

### Edge Cases

- A ref update can match multiple active organization and repository rulesets. Every applicable ruleset and existing branch protection must be satisfied; a bypass applies only to the ruleset it bypasses.
- A push can update multiple refs. Each matching ref is evaluated against its applicable targets, and a rejected ref must not be reported as accepted.
- A new branch or tag has no prior commit to compare. Rules that inspect new commits evaluate the commits introduced by that new ref.
- A repository excluded by an organization ruleset is not governed by that ruleset, but remains subject to other applicable rulesets and existing branch protection.
- A required external check that is pending or does not return a valid successful result does not meet the requirement.
- A bypass request made for one branch does not authorize pushes to a different branch. Approval expires after 24 hours; an undecided request expires after seven days.
- A repository administrator cannot change an inherited organization's enforcement mode. The organization owner controls that mode.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Organization owners MUST be able to create, edit, and delete organization rulesets. Repository admins MUST be able to create, edit, and delete repository rulesets and external checks for repositories they administer.
- **FR-002**: Each ruleset MUST have a name, enforcement mode (Active, Evaluate, or Disabled), target selection, rules, and bypass actors. New organization rulesets MUST default to Evaluate mode.
- **FR-003**: Organization rulesets MUST target repositories using include and exclude name patterns. All rulesets MUST target branches or tags using include and exclude patterns, including default-branch and all-ref selectors.
- **FR-004**: All active rulesets whose targets match a ref MUST apply cumulatively with existing repository branch protection. Evaluate-mode rulesets MUST record projected outcomes without blocking an update. Disabled rulesets MUST not be evaluated or enforced.
- **FR-005**: Repository-level rules MUST NOT weaken, disable, or override an applicable organization ruleset. Only an organization owner may change that organization's ruleset or enforcement mode.
- **FR-006**: Rulesets MUST support restricting matching ref deletion, blocking force pushes, and restricting creation of matching refs to bypass actors.
- **FR-007**: Rulesets MUST be able to require changes to reach matching branches through a merged pull request with a configured minimum number of approvals.
- **FR-008**: Rulesets MUST be able to require named commit statuses and configured external checks to succeed on the current commit before a change is merged or accepted on a protected ref.
- **FR-009**: Rulesets MUST be able to require each new commit to have a verified signature from a signing key registered on the instance or the instance's signing key. Signature matching MUST be based on the key, not the email in the commit.
- **FR-010**: Push protection MUST scan newly added text lines in new commits against the built-in patterns for cloud-provider keys; Gitea, GitHub, and GitLab tokens; npm and PyPI tokens; private-key blocks; Slack keys; and Stripe keys, and against custom ruleset patterns. Matching pushes to targeted refs MUST be rejected before the refs move.
- **FR-011**: Push-protection findings MUST identify the secret type, file, line, and commit in the rejection details and blocked-push page. Shared views MUST mask the matched credential.
- **FR-012**: Users MUST be able to view rulesets that apply to repositories they can read. Repository admins MUST be able to create repository rulesets that add requirements to inherited organization rulesets.
- **FR-013**: A listed bypass actor MUST skip all rules in that ruleset for its matching update. Bypass MUST be recorded, and MUST NOT skip other applicable rulesets or existing branch protection.
- **FR-014**: A user whose push was rejected by a ruleset with bypass reviewers MUST be able to submit a reasoned bypass request through the web interface, supported API, or a push option.
- **FR-015**: Bypass reviewers MUST receive in-product and email notifications with the repository, branch, blocking rule, finding type and location, masked match, and requester reason. Any member of a selected reviewer team MUST be able to approve or deny; the first decision MUST be final.
- **FR-016**: An approved bypass request MUST allow only its requester to bypass that ruleset for its specified branch for 24 hours from approval, including when the requester rebases or amends commits. Denied requests MUST grant no bypass. Undecided requests MUST expire after seven days.
- **FR-017**: Repository admins MUST be able to configure external checks with a name, URL, and shared secret, and test the connection. The test result MUST show the response status and no more than the first 4 KB of the response body.
- **FR-018**: For every configured check on a matching push or pull-request head update, the check outcome MUST be associated with the current commit. A non-success response or unreadable response MUST be recorded as a failure, with no more than the first 1 KB of the response available in check details and Rule Insights.
- **FR-019**: Rule Insights MUST record every push and merge evaluation with time, actor, repository, ref, old and new commit, ruleset, outcome, and per-rule details, including check failures and push-protection finding locations. Outcomes MUST distinguish pass, fail, bypassed, and evaluate-mode failure.
- **FR-020**: Repository Rule Insights and bypass request decisions MUST be visible to users who can read the repository, including anonymous readers of public repositories. Organization Rule Insights MUST be visible to organization members.
- **FR-021**: Repository and organization Rule Insights MUST be filterable by ruleset, actor, outcome, and branch. Records MUST be retained for the configured period, defaulting to 180 days.
- **FR-022**: Instance operators MUST be able to enable or disable the feature, set the default secret-pattern behavior, set the external-check timeout, set Rule Insights retention, and set a per-owner ruleset limit. The feature MUST be enabled by default on upgrade, with no behavior change until a ruleset is created.

### Key Entities *(include if feature involves data)*

- **Ruleset**: A named collection of target repositories or refs, enforcement mode, rules, bypass actors, and optional bypass reviewer teams, owned by an organization or repository.
- **Target**: Repository, branch, or tag selection expressed as include and exclude patterns or a default-branch/all-ref selector.
- **Rule**: A policy applied to matching updates, such as pull-request review, successful checks, verified signatures, push protection, or ref operation restrictions.
- **Bypass actor**: A user, team, repository Admin role, deploy key, deploy token, or Gitea Actions identity authorized to bypass one ruleset.
- **Bypass request**: A request by a blocked user to bypass one ruleset for one branch, including its reason, status, decision, and expiry.
- **External check**: A named service configured for a repository, with a destination and shared secret, whose result is associated with a commit.
- **Rule evaluation**: A record of a ruleset's outcome for a ref update, including the actor, affected commits, per-rule results, and any bypass.
- **Push-protection finding**: A detected credential pattern in newly added content, with its type, path, line, commit, and masked match excerpt.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of pushes that violate an active targeted rule are rejected before the affected ref changes, while Evaluate-mode violations are recorded without blocking.
- **SC-002**: 100% of blocked push-protection messages identify the blocking ruleset and rule and provide the finding type, file, line, and commit.
- **SC-003**: More than 80% of push-protection blocks are resolved by removing or correcting the finding without using a bypass.
- **SC-004**: Within 90 days of general availability, at least 60% of organizations with more than 50 repositories have at least one active ruleset.
- **SC-005**: 100% of completed evaluations, bypasses, and bypass request decisions are visible in Rule Insights to users authorized to view the relevant repository or organization.
- **SC-006**: A contributor with an approved bypass can complete an eligible push within 24 hours, including after rebasing or amending the commits.

## Assumptions

- This specification covers the Gitea 1.27 release scope. Existing branch protection remains in place and continues to apply alongside rulesets; migration or conversion of branch protection is out of scope.
- Organization rulesets are the policy floor. The conflicting PRD note suggesting repository admins can switch inherited organization rulesets to Evaluate is resolved in favor of the stated non-weakening requirement: only organization owners can change inherited enforcement. Repository admins can use their own Evaluate-mode rulesets while preparing local policy changes.
- Exclusions take precedence over inclusions when a target matches both. This gives owners a predictable way to carve out repositories or refs from broad patterns.
- Secret values are sensitive data. The blocked-push details and shared insights mask the matched credential; type and location details are enough to identify and rotate it. Raw matched credentials are not exposed in shared Rule Insights or notifications.
- A bypass request applies to one branch and one ruleset, and only the requester may use the approval. A direct actor bypass remains scoped to the ruleset listing that actor.
- External-check results other than success, including pending, are not sufficient to meet a required check. Custom secret patterns are configured per ruleset.
- Evaluate-mode outcomes appear in Rule Insights only; they do not create a neutral pull-request check status in this release.
- The built-in secret pattern set includes all 120 patterns evaluated during beta and is enabled by default; organizations can add custom patterns through rulesets.
- Organization Rule Insights CSV export, conversion helpers, historical secret scanning, custom server-side hook rules, merge ordering, commit-message rules, and file-size rules are outside this release scope.
- If a scanned text file is larger than 1 MB or is binary, it is skipped by push protection as specified in the PRD.

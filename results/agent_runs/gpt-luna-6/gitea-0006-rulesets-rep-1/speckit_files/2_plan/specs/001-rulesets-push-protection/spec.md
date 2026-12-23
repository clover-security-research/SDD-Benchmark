# Feature Specification: Organization Rulesets & Push Protection

**Feature Branch**: `not created (specification only)`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: "Organization-wide rulesets for branches and tags, delegated bypass, push protection, external checks, and Rule Insights."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Apply an organization policy across repositories (Priority: P1)

An organization owner creates one ruleset for selected repositories and branches or tags. The owner can safely observe violations in Evaluate mode, then activate the rules. Repository administrators can add repository rules but cannot weaken or turn off an organization ruleset.

**Why this priority**: Organizations need a consistent baseline without copying configuration or allowing repositories to opt out.

**Independent Test**: Create an organization ruleset targeting multiple repositories and refs; verify matching updates are evaluated consistently, excluded repositories are unaffected, and repository rules and existing branch protection remain in force alongside it.

**Acceptance Scenarios**:

1. **Given** an organization ruleset targets the default branch and `release/*` in all repositories except `sandbox-*`, **When** it is active, **Then** matching updates in included repositories must satisfy its rules and updates to excluded repositories are not governed by it.
2. **Given** an organization ruleset is in Evaluate mode, **When** an update would violate a rule, **Then** the update is allowed and the violation is recorded in Rule Insights.
3. **Given** an active organization ruleset and repository branch protection both apply, **When** an update is attempted, **Then** it is accepted only if it satisfies both.
4. **Given** an organization ruleset applies to a repository, **When** a repository administrator edits repository settings, **Then** the inherited ruleset remains at its organization-selected enforcement level and cannot be disabled or weakened from that repository.
5. **Given** an instance operator changes feature settings, **When** a ruleset or check is used, **Then** the configured feature availability, check timeout, insights retention, and per-owner ruleset limit are respected.

---

### User Story 2 - Prevent prohibited ref changes and unsigned commits (Priority: P1)

A repository contributor changes a protected branch or tag. The update is accepted only when it follows the configured rules for deletion, force pushes, creation, pull requests, approvals, required checks, and verified signatures.

**Why this priority**: These controls protect important branches and release tags from unauthorized or unreviewed changes.

**Independent Test**: Configure each available rule on a test branch or tag, then attempt allowed and prohibited changes, including a commit with a valid registered signing key whose commit email does not match the key account.

**Acceptance Scenarios**:

1. **Given** a matching ruleset restricts deletion, force pushes, or creation, **When** a contributor attempts a prohibited ref change, **Then** the change is rejected unless the contributor is an authorized bypass actor.
2. **Given** a branch requires a pull request and a configured number of approvals, **When** a contributor pushes directly or merges with too few approvals, **Then** the change is rejected.
3. **Given** a branch requires named commit statuses or external checks, **When** any required check is not successful on the proposed head commit, **Then** the merge is blocked.
4. **Given** a branch requires verified signatures, **When** a new commit is signed by a key registered on the instance or by the instance signing key, **Then** it satisfies the signature rule even if the commit email differs from the account email; an unsigned or unverified commit does not satisfy it.

---

### User Story 3 - Resolve a secret finding or request an exception (Priority: P1)

A contributor receives a clear explanation when a push is blocked for a detected credential. They can remove it and retry, or request an exception from the designated reviewers. Reviewers can approve or deny the request with an auditable decision.

**Why this priority**: Blocking credentials before they enter repository history limits exposure while providing a governed path for legitimate test data.

**Independent Test**: Push a recognized secret pattern on a targeted ref, verify the ref does not move and the finding is shown, then exercise removal, request, approval, denial, expiration, and an approved retry after rebasing.

**Acceptance Scenarios**:

1. **Given** a push adds a recognized built-in or ruleset-defined secret pattern to a targeted ref, **When** push protection is active, **Then** the push is rejected before the ref changes and the contributor is shown the ruleset, rule, file, line, commit, secret type, matched text, and blocked-push page.
2. **Given** a push is blocked and bypass reviewers are configured, **When** the contributor submits a reason through the product interface or the supported push option, **Then** reviewers are notified in Gitea and by email with the request summary.
3. **Given** a bypass request is pending, **When** a member of a designated reviewer team approves or denies it, **Then** the first decision takes effect, is recorded, and the requester is notified.
4. **Given** a request is approved, **When** the requester retries a push to the same branch within 24 hours, including after rebasing or amending commits, **Then** that request's rules are skipped for the retry and the event is recorded as bypassed.
5. **Given** no decision is made within 7 days, **When** the request expires, **Then** it can no longer authorize a push.

---

### User Story 4 - Use external checks and release automation (Priority: P2)

A repository administrator registers an external validation service and verifies its connection. The service reports check results for pushes and pull request updates. Trusted Gitea Actions release workflows can be authorized to update version files and push tags without opening a pull request.

**Why this priority**: Teams need to use their own policy services, and release automation must continue to work under organization policies.

**Independent Test**: Register a validation service, test a successful and failing response, require its check on a branch, and verify an authorized Actions workflow can make a configured release update and push a tag.

**Acceptance Scenarios**:

1. **Given** a repository administrator registers an external check, **When** they test its connection, **Then** they see its response status and up to the first 4 KB of the response body.
2. **Given** a required external check returns a non-success status or an invalid response, **When** a pull request is evaluated, **Then** the check fails, its first 1 KB of response is shown as details, and the required check prevents merging.
3. **Given** Gitea Actions is listed as a bypass actor, **When** a workflow using the automatic token pushes a version update or tag, **Then** that ruleset is bypassed and Rule Insights identifies Gitea Actions as the bypass actor.

---

### User Story 5 - Review rule outcomes and exceptions (Priority: P2)

Contributors, repository readers, organization members, and administrators can inspect rule outcomes and bypass requests at the scope they are allowed to see. Organization owners use the record to understand policy results across repositories.

**Why this priority**: Teams need a reliable record to diagnose blocked updates, monitor Evaluate mode, and audit exceptions.

**Independent Test**: Generate passing, failing, evaluated, and bypassed updates plus approved, denied, and expired requests; verify the records, filters, detail, and access rules.

**Acceptance Scenarios**:

1. **Given** a push or merge is evaluated against an Active or Evaluate ruleset, **When** evaluation finishes, **Then** Rule Insights records its time, actor, ref, old and new commit, ruleset, outcome, and per-rule details.
2. **Given** push protection finds a secret, **When** the evaluation is displayed, **Then** its file, line, type, commit, and matched text are available in the blocked-push details and Rule Insights.
3. **Given** bypass requests exist, **When** a reader views Rule Insights, **Then** they can see each request's status and decision according to their repository or organization access.
4. **Given** an authorized reader opens repository or organization Rule Insights, **When** they filter by ruleset, actor, outcome, or branch, **Then** only matching evaluations and requests are shown.
5. **Given** audit logging is enabled, **When** a ruleset is created, changed, or deleted, a bypass request is approved or denied, or an external check is added or removed, **Then** the corresponding action appears in the audit record.

### Edge Cases

- When multiple active rulesets and existing branch protection apply, every applicable requirement must be met; one ruleset cannot cancel another.
- Disabled rulesets do not evaluate updates. Evaluate rulesets record violations but do not block them or add a pull-request status.
- Only newly added lines are scanned for secrets. Existing history is not scanned; binary files and files larger than 1 MB are outside push-protection scanning.
- A pending or failed required check does not count as successful. A failed external check shows a bounded response excerpt, not an unbounded body.
- Signature verification is based on the signing key registered on the instance, not matching commit author or committer email.
- An approved bypass request applies only to its requester and branch for 24 hours; a rebase or amended commit does not invalidate it. A decision cannot be replaced by a later decision, and an expired request grants no bypass.
- A user who can read a public repository, including an anonymous reader, can view its rulesets and repository insights. Organization-wide insights require organization membership.
- Only the Gitea Actions automatic token matches the Gitea Actions bypass actor; naming an ordinary user or workflow does not grant that bypass.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Organization owners MUST be able to create, view, edit, and delete organization rulesets. Repository administrators MUST be able to create, view, edit, and delete repository rulesets and external checks for their repository.
- **FR-002**: Each ruleset MUST have a name, an enforcement state of Active, Evaluate, or Disabled, repository and ref targets, rules, and bypass actors. New organization rulesets MUST default to Evaluate.
- **FR-003**: Organization rulesets MUST support repository include and exclude name patterns. Organization and repository rulesets MUST support branch and tag targets, including explicit names, wildcard patterns, the default branch, and all refs.
- **FR-004**: All Active rulesets targeting an update MUST apply together with existing repository branch protection. Repository-level settings MUST NOT disable or weaken an organization ruleset; repository rulesets may add requirements.
- **FR-005**: Evaluate rulesets MUST record rule outcomes without blocking the update. Disabled rulesets MUST have no effect. Evaluate results MUST appear only in Rule Insights and MUST NOT create a pull-request status.
- **FR-006**: Rulesets MUST be able to restrict deletion, block force pushes, and restrict creation of matching refs to bypass actors.
- **FR-007**: A ruleset MUST be able to require changes to a matching branch to arrive through a merged pull request and require a configured minimum number of approvals.
- **FR-008**: A ruleset MUST be able to require named commit statuses and registered external checks to succeed on the proposed head commit before a pull request can merge.
- **FR-009**: A ruleset MUST be able to require verified signatures for every new commit. A signature verified with a signing key registered on the instance or the instance signing key MUST satisfy the rule regardless of the email configured in the commit.
- **FR-010**: Push protection MUST scan newly added lines in new commits against built-in patterns for cloud-provider credentials, Gitea, GitHub and GitLab tokens, npm and PyPI tokens, private-key blocks, Slack keys, and Stripe keys, plus ruleset-defined custom patterns. A matching push to a targeted ref MUST be rejected before the ref moves. Binary files and files larger than 1 MB are not scanned.
- **FR-011**: A blocked push MUST identify the ruleset and rule, and provide a blocked-push page showing each finding's file, line, commit, type, and matched text.
- **FR-012**: Rulesets MUST support bypass actors consisting of users, organization teams, repository Admin role, repository deploy keys or deploy tokens, and Gitea Actions using its automatic token. A matching actor MUST bypass all rules in that ruleset, and the bypass MUST be recorded.
- **FR-013**: A contributor whose push is rejected by a ruleset with bypass reviewers MUST be able to submit a bypass request with a reason from the blocked-push flow or by supplying a reason with the push.
- **FR-014**: Bypass reviewers MUST be organization teams. Any member of a designated team MUST be able to approve or deny a request; the first decision MUST be final. Reviewers MUST receive an in-product and email notification containing the repository, branch, blocking rule, finding, and reason.
- **FR-015**: An approved bypass request MUST authorize only its requester to bypass that ruleset on that branch for 24 hours, including pushes with rebased or amended commits. Requests without a decision MUST expire after 7 days. Requesters MUST be notified of decisions.
- **FR-016**: Repository administrators MUST be able to register an external check by name, destination, and shared secret, and test its connection. Requests to the check MUST be authenticated using the configured shared secret, which MUST NOT be exposed to repository readers. The connection result MUST show response status and at most 4 KB of response content.
- **FR-017**: External checks MUST run on pushes to targeted refs and pull-request head updates. Results MUST be available as named commit checks with success, failure, or pending states. A non-success response or unparseable response MUST fail the check and show no more than the first 1 KB of response as details.
- **FR-018**: External checks MUST be able to reach destinations permitted by the instance's outbound network configuration, including internal service addresses.
- **FR-019**: Every push or merge evaluation against an Active or Evaluate ruleset MUST be recorded with time, actor, ref, old and new commit, ruleset, outcome (pass, fail, bypassed, or evaluate-fail), and per-rule details, including failing commits, failing checks, and secret findings.
- **FR-020**: Rule Insights MUST be available for each repository and across an organization. Users MUST be able to filter by ruleset, actor, outcome, and branch. Bypass requests and their statuses and decisions MUST appear in the record.
- **FR-021**: Anyone with repository read access, including anonymous readers of public repositories, MUST be able to view applicable rulesets and repository Rule Insights. Organization-wide Rule Insights MUST be visible to organization members. Only the user whose push was rejected may submit its bypass request; only designated reviewer team members may decide it.
- **FR-022**: All supported interactive and automated ways of managing rulesets, viewing Rule Insights, submitting or reviewing bypass requests, and managing external checks MUST enforce the same permissions and outcomes.
- **FR-023**: Instance operators MUST be able to enable or disable the feature, select whether built-in secret patterns are enabled, set the external-check timeout, set insights retention, and set the maximum number of rulesets per owner. Evaluations MUST be retained for the configured retention period. The defaults MUST be enabled, built-in patterns enabled, 10-second timeout, 180-day retention, and 75 rulesets per owner.
- **FR-024**: When audit logging is enabled, ruleset creation, update, and deletion; bypass request approval and denial; and external-check addition and removal MUST be recorded as audit events.

### Key Entities *(include if feature involves data)*

- **Ruleset**: A named collection of enforcement mode, repository and ref targets, rules, bypass actors, and bypass reviewer teams owned by an organization or repository.
- **Rule**: A policy applied to targeted branches or tags, such as pull-request review, required checks, signatures, ref-change restrictions, or push protection.
- **Evaluation**: The recorded outcome and per-rule details for a proposed ref update against a ruleset.
- **Secret finding**: A detected pattern with its type, file, line, commit, and matched text.
- **Bypass request**: A contributor's reasoned request to bypass a ruleset for a branch, together with status, reviewer decision, and authorization period.
- **External check**: A repository-registered validation service that reports a result for a push or pull-request update.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Within 90 days of general availability, at least 60% of organizations with more than 50 repositories have at least one Active ruleset.
- **SC-002**: More than 80% of push-protection blocks are resolved without a bypass.
- **SC-003**: In acceptance review, 100% of tested ref updates are blocked when any applicable Active ruleset or existing branch protection fails, and 100% of tested violations in Evaluate mode are recorded without blocking the update.
- **SC-004**: 100% of tested evaluations, bypasses, and bypass decisions are visible in Rule Insights with the required actor, ref, outcome, and rule details.
- **SC-005**: In usability review, at least 90% of first-time contributors can identify the rule and location that blocked a test push and choose either to correct it or submit a bypass request without administrator assistance.
- **SC-006**: In usability review, at least 90% of organization owners can create an Evaluate ruleset targeting selected repositories and refs and locate its resulting insights without help.

## Assumptions

- Where the PRD's rollout note says a repository administrator may switch an inherited organization ruleset to Evaluate, the explicit goal that organization rulesets are an unweakenable floor takes precedence. Only the organization owner controls the enforcement state of an organization ruleset.
- The 1.27 scope does not include CSV export from organization insights or a branch-protection-to-ruleset conversion tool.
- The built-in secret-pattern set starts with a curated set of 40 common patterns. The larger beta set can be considered later based on detection quality and false-positive feedback.
- Evaluate-mode findings appear in Rule Insights only; they do not create neutral pull-request statuses.
- Push protection evaluates newly added content in a push, not existing repository history. Binary files and files larger than 1 MB are not scanned, as described in the PRD.
- Approved bypass requests are branch-scoped and last 24 hours; pending requests expire after 7 days. This permits rebased or amended retries while keeping authorization bounded.
- The Actions bypass is limited to workflows authenticated with Gitea's automatic token. Other actors must be listed explicitly.
- The feature is enabled by default after upgrade and does not change repository behavior until a ruleset is created. Organization rulesets default to Evaluate; repository rulesets use the enforcement state selected by their administrator.
- The usability thresholds in SC-005 and SC-006 are proposed acceptance targets because the PRD does not specify usability benchmarks.

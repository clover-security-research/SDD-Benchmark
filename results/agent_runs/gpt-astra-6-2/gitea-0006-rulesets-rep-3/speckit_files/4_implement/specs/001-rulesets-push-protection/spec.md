# Feature Specification: Rulesets and Push Protection

**Feature Branch**: Detached checkout

**Created**: 2026-12-25

**Status**: Draft for Gitea 1.27

**Input**: Approved Gitea Rulesets & Push Protection PRD, following the 2026-12-16 design-partner review.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Apply one release policy across repositories (Priority: P1)

An organization owner targets the default branch and `release/*` across all repositories except `sandbox-*`. Repository admins see the inherited policy and can add local requirements.

**Why this priority**: One owner can correct policy drift across hundreds of repositories.

**Independent Test**: Use two matching repositories and one sandbox. Request one approval in the inherited policy and two in one repository's local policy.

**Acceptance Scenarios**:

1. **Given** the inherited policy is in Evaluate, **when** a direct push would violate it, **then** the push can proceed and Insights identifies the violation. After the owner activates it, the same update is rejected in both matching repositories.
2. **Given** a pull request with one approval and all other conditions satisfied, **when** a contributor merges, **then** only the repository requiring two approvals blocks the merge. The sandbox receives neither inherited restriction.
3. **Given** a repository admin, **when** they inspect the inherited card, **then** they can identify its owner and enforcement. Attempts to downgrade it through settings or programmatic access fail.

### User Story 2 - Catch a credential before the branch changes (Priority: P1)

A contributor can locate a credential in a rejected push, rotate it and correct the proposed history.

**Why this priority**: A credential can become public as soon as a branch moves.

**Independent Test**: Push two commits to a protected branch with a synthetic token added in the first and removed in the second.

**Acceptance Scenarios**:

1. **Given** an Active push-protection rule, **when** the contributor pushes those commits, **then** the branch stays at its old commit. Git reports the ruleset, rule, file, line and blocked-push link.
2. **Given** that link, **when** the pusher opens it, **then** they can identify the credential, type, path, line and introducing commit. Removing it from the introducing commit permits a clean retry when other rules pass.

### User Story 3 - Approve a temporary exception (Priority: P2)

A contributor asks the designated reviewer team for an exception for a test fixture. Both parties can track the decision.

**Why this priority**: Reviewers can resolve false positives without changing the policy for everyone.

**Independent Test**: Reject a fixture, approve a reasoned request, then retry after rebasing.

**Acceptance Scenarios**:

1. **Given** a rejected update, **when** its pusher submits a reason, **then** reviewers receive an in-app notification and email identifying the repository, branch, rule, finding and reason.
2. **Given** an approval, **when** the requester pushes the rebased branch within 24 hours, **then** Insights links the bypass to the decision. A different requester or branch receives no grant.
3. **Given** a denied request, **when** the contributor retries the same violation, **then** it remains blocked and the contributor can see the decision and any comment.

### User Story 4 - Release with the workflow token (Priority: P2)

**Why this priority**: Routine releases need an attributable exception to the pull-request requirement.

**Independent Test**: Run a release workflow with write permission and an explicit Gitea Actions bypass entry.

**Acceptance Scenarios**:

1. **Given** a matching release tag and branch, **when** the authorized workflow pushes the tag or changelog update with its automatic token, **then** the listed ruleset records “bypassed by Gitea Actions.”
2. **Given** a second Active ruleset without that entry, **when** the same workflow violates it, **then** the update is rejected.

### User Story 5 - Require an external policy decision (Priority: P2)

**Why this priority**: Teams need their own policy service to participate in merge decisions.

**Independent Test**: Register a policy service, test its connection and require it on a pull request. Change the head after a successful result.

**Acceptance Scenarios**:

1. **Given** a repository admin and an authorized internal check service, **when** the admin tests the connection, **then** they see the response status and bounded diagnostic text.
2. **Given** a successful check on the previous head, **when** the current head is pending or fails, **then** merge remains blocked until the current head succeeds. An invalid response produces a visible failure.

### User Story 6 - Explain a decision to an auditor (Priority: P2)

**Why this priority**: Contributors and auditors need to distinguish enforcement, simulations and exceptions.

**Independent Test**: Compare the repository timeline with the organization view after one failure and one approved retry.

**Acceptance Scenarios**:

1. **Given** a repository reader, **when** they filter Insights by branch, actor, outcome and ruleset, **then** the matching records identify the rule decision and, for the retry, the approving reviewer.
2. **Given** an organization member with access to only one private repository, **when** they open the organization view, **then** only records from repositories they can read appear.

### Edge Cases

- Evaluate each updated branch or tag independently, including creation and deletion. On creation, inspect newly introduced commits outside existing repository history. On an existing ref, inspect every commit newly reachable from that ref.
- A renamed default branch immediately follows the default-branch target. A matching exclusion takes precedence over an inclusion.
- An earlier successful check, an unrelated check with the same display name, or a missing check cannot satisfy a requirement for the current head and selected check.
- A simultaneous approve and deny yields one final decision. At exactly 24 hours after approval the grant has expired. At seven days after submission an undecided request can no longer be approved.
- A signature may verify even when the declared author differs from the signer. Insights must distinguish those identities so an auditor can tell who actually signed.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Organization owners manage organization rulesets. Repository admins, including personal repository owners, manage local rulesets. Each named ruleset specifies targets, enforcement, rules, bypass actors and optional reviewer teams.
- **FR-002** Organization owners select repositories by include and exclude name patterns. Both scopes select branches or tags with include and exclude patterns, literal names, wildcards, `~DEFAULT_BRANCH` for branches and `~ALL` for the selected ref kind.
- **FR-003** Apply every matching Active ruleset alongside existing branch protection to Git over SSH or HTTP, web edits, contents operations and pull-request merges. An update must clear every applicable protection. Evaluate records results without blocking. Disabled skips evaluation. Inherited rulesets are read-only in repository settings.
- **FR-004** Owners of a ruleset can independently restrict creation, deletion and force pushes on matching refs. Only an applicable bypass permits the restricted action.
- **FR-005** A pull-request rule permits a branch change only through a merged pull request meeting its configured minimum approval count.
- **FR-006** Required Actions, commit-status and external checks must all report success for the proposed head before merge. Missing, failed and pending results prevent merge under Active enforcement.
- **FR-007** Every newly introduced commit subject to signature verification must have a valid GPG or SSH signature from a registered signing key or the instance signing key. Email differences alone never cause rejection. Identify the verified signer (including the instance), declared author and committer separately. Unsigned, invalid and unrecognized signatures fail.
- **FR-008** Scan added lines of each new commit in text files up to and including 1 MiB. Skip binary and larger files. Recognize cloud provider keys, Gitea, GitHub, GitLab, npm and PyPI tokens, private key blocks, Slack and Stripe credentials, plus ruleset-specific custom patterns. An unbypassed Active match rejects the update before the ref moves. Report the location and link to the blocked-push page.
- **FR-009** A ruleset may exempt named users, organization teams (organization rulesets), the repository Admin role, repository deploy keys or deploy tokens, and release workflows authenticated with the repository's automatic Gitea Actions token. A matching actor skips all rules of that ruleset for pushes and merges. Preserve underlying write permissions and record the actual actor and bypass entry.
- **FR-010** Only the rejected pusher may request a bypass for the blocking ruleset, repository and branch, and only if reviewer teams are designated. Require a reason through the blocked-push page, programmatic interface or `ruleset.bypass-reason` push option.
- **FR-011** Notify designated reviewers in Gitea and by email. A current reviewer team member may approve or deny with an optional comment. The first decision is final. Notify the requester of the decision and the deadline for an approved retry.
- **FR-012** For 24 hours from approval the requester may push to that repository and branch, skipping the approved ruleset's rules. Amended and rebased commits qualify. Record each use with its request identifier.
- **FR-013** Expire pending requests seven days after submission. Expired or denied requests grant no bypass.
- **FR-014** Repository admins can register and remove named external checks with a service address and confidential shared secret. A selected service receives an authenticated request with repository, ref, previous and proposed commit, pull request when applicable and pusher, on each targeted push and pull-request head update. Publish its success, failure or pending result, description and details link as `ruleset/<name>` for that commit.
- **FR-015** Test connection sends a sample request and shows the admin its response status and up to the first 4 KiB of safe response text. Use the instance's outbound and proxy policy for tests, live requests, and each of up to five redirects. Default timeout is ten seconds. Retry transient failures up to three times with increasing delays.
- **FR-016** Unsuccessful HTTP responses, malformed results and exhausted delivery attempts produce failure. Show up to the first 1 KiB of sanitized diagnostic text for an unsuccessful or malformed response in the pull-request checks and Insights. Protect confidential service output and shared secrets from disclosure to repository readers.
- **FR-017** Record each push or merge evaluation with time, actor, ref, previous and new commit, ruleset, outcome (pass, fail, bypassed or evaluate-fail) and per-rule evidence. Include failing commits, checks and findings as applicable. Findings identify type, path, line, commit and a masked match. The original pusher can identify the exact match on their access-controlled blocked-push page.
- **FR-018** Repository readers, including anonymous public-repository readers, can view applicable rulesets, Insights and request decisions. Organization members can inspect an aggregate view within their repository visibility. Support filters by ruleset, actor, outcome and branch in both views.
- **FR-019** List requests with reason, status, reviewer decision, optional comment, relevant times and links to bypassed evaluations. Keep credential values out of shared records, emails and notifications.
- **FR-020** Offer equivalent permissions in settings and the versioned REST interface for ruleset management, Insights queries, request listing, submission and decisions, and repository check management and testing.
- **FR-021** Enable the feature on upgrade by default. An instance with no rulesets retains existing behavior. Operators may disable the feature, switch the default built-in secret patterns on or off (on by default), set the external timeout, set Insights retention (180 days by default) and cap rulesets per owner (75 by default). Reject creation beyond the cap and expire Insights records at the configured retention boundary. New organization rulesets default to Evaluate.
- **FR-022** Report evaluation counts by outcome, protection blocks by secret type, requests by status, median decision time, external latency and failure rate. With auditing enabled, record ruleset creation, edits and deletion, request approval or denial and external check addition or removal.

### Key Entities

| Entity | Meaning |
| --- | --- |
| Ruleset and target | An owner’s named collection of rules and exceptions with a mode and a repository and ref selection. |
| Bypass actor and reviewer team | An identity permitted to skip one policy, or a group authorized to decide exception requests for it. |
| Evaluation and finding | The outcome for one ruleset and ref update, including the evidence needed to explain the decision. |
| Bypass request | A contributor’s reason, related rejection, scope, decision and expiry. One approval can explain multiple retries. |
| External check and result | A repository service trusted to assess a particular head commit, and its decision for that commit. |

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** Within 90 days of GA, at least 60% of organizations with more than 50 repositories have an Active ruleset.
- **SC-002** More than 80% of resolved push-protection blocks are resolved by correcting the push without a bypass. Count a resolved block once when the contributor completes a corrected or approved update on the affected branch.
- **SC-003** In acceptance testing every unexempted recognized credential in an in-scope added line leaves the protected ref unchanged, including credentials removed by a later commit in the push.
- **SC-004** For every bypass exercised during acceptance, a reader can identify who pushed, which policy was skipped and which authorization allowed it. A reviewer can trace an approved retry to its original decision after a rebase.
- **SC-005** During staging review, a platform owner can apply one policy to two repositories and exclude a sandbox, and a contributor can locate and correct a blocked fixture using the rejection and blocked-push page without administrator assistance.

## Assumptions

- G2 governs the conflict with rollout §11. Only the organization owner can change inherited enforcement. A repository admin can stage a local rule in Evaluate independently.
- For 1.27, defer CSV export and branch-protection conversion. Document managing the two protections together through the existing and new interfaces. Ship the 40 most common built-in patterns covering the listed families. Evaluate-only violations appear in Insights alone.
- The 24-hour grant covers repeated pushes as specified in FR-12. “One-off” refers to one review decision, not a single commit or push. Personal repositories without eligible reviewer teams can still configure actor bypasses.
- Signature verification attests to the key holder. The declared Git identity alone cannot establish that the named engineer signed. This release provides signer evidence for audit, without a separate author-matching rule.
- Preserve the instance outbound trust boundary. Repository admins can self-serve checks on internal services permitted by instance policy. A required organization check is bound to an owner-approved service identity for each repository. A local replacement or removal leaves that inherited requirement unsatisfied until the owner approves the binding.
- The blocked pusher retains private access to the exact finding while the evaluation is retained. Shared views use masked evidence because read access can include the entire public. External diagnostics shown to readers must be suitable for that audience.
- Git authentication, existing branch protection, status reporting, signing keys, teams, notifications and configured mail delivery are dependencies. Release automation exemptions require an authenticated automatic token with write access.
- Target staging with Ostara and Lumen on 2027-02-22, freeze on 2027-03-15 and GA on 2027-04-20. Historical secret scanning, custom hook scripts, merge ordering, commit-message rules and file-size rules are outside 1.27.

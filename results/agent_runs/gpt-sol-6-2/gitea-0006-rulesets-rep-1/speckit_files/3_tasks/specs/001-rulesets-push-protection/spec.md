# Feature Specification: Gitea Rulesets & Push Protection

**Feature Branch**: Detached checkout (no feature branch created)

**Created**: 2026-12-09

**Status**: Draft for Gitea 1.27

**Input**: Approved PRD for organization-wide branch and tag rules, delegated bypass, push protection, external checks, and Rule Insights.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Enforce organization policy across repositories (Priority: P1)

An organization owner sets one policy for default and release branches across production repositories. Repository admins see that policy as inherited and can add local rules. Central ownership prevents protection from drifting.

**Independent Test**: Create an organization ruleset covering two production repositories and excluding a sandbox. Exercise the same ref updates in all three repositories.

**Acceptance Scenarios**

1. Given an Active organization rule, when a repository admin adds a local Evaluate rule or attempts to downgrade the inherited rule, then the organization rule still blocks violations in both production repositories. The excluded sandbox's updates are unaffected by that rule.
2. Given a matching ref, when an actor without a bypass attempts a restricted creation, deletion, or force push, then the update is rejected. When legacy branch protection independently rejects an update, a ruleset bypass cannot authorize it.
3. Given a branch requiring a pull request and two approvals, when a contributor pushes directly or merges with only one eligible approval, then the ref does not change. A merge with two eligible approvals proceeds if all other requirements pass.
4. Given a signed commit with a mismatched email, when its registered GPG or SSH key verifies the signature, then the signature requirement passes. Unsigned commits and signatures without a verified eligible key fail.

### User Story 2 - Stop credentials before a branch changes (Priority: P1)

A contributor gets diagnostics while the credential is still outside the target branch and can remediate the finding.

**Independent Test**: Push a synthetic fixture matched by a built-in or custom pattern, then remove the finding and retry.

**Acceptance Scenarios**

1. Given an Active push-protection rule, when a new commit adds a matched credential, then the push is rejected before the ref moves and the rejection identifies the rule, file and line and links to the blocked push.
2. Given a rejected push in a public repository, when the submitter opens the link, then they see the finding's type, location, commit and masked identifier. Anonymous readers can view permitted Insights metadata and cannot see the credential.
3. Given an Evaluate ruleset, when the same fixture would violate it, then Insights records an Evaluate failure and the ruleset allows the update.

### User Story 3 - Review an exception and retry after rebasing (Priority: P2)

A contributor explains why a blocked branch update needs an exception. A designated reviewer can decide it, and the contributor can rebase before retrying.

**Independent Test**: Request an exception after a blocked push, approve it, rebase, and retry within the approval window.

**Acceptance Scenarios**

1. Given a rejected contributor and configured reviewer team, when the contributor submits a reason from the blocked page, repository API or Git push option, then reviewers receive an in-product notification and email with the decision context.
2. Given a pending request, when two eligible reviewers submit competing decisions, then the first decision is final and the requester is notified. An unrelated user cannot decide it.
3. Given approval, when the requester pushes a rebased branch within 24 hours, then that ruleset is bypassed and Insights links the request. A different user, repository or branch receives no bypass. After 24 hours the rule applies again. An undecided request expires after seven days.

### User Story 4 - Keep release automation working (Priority: P2)

Release maintainers authorize Gitea Actions to update versions and release tags within a specific ruleset.

**Independent Test**: Run a workflow with its automatic token against a branch and tag targeted by restrictive rules.

**Acceptance Scenarios**

1. Given Gitea Actions is a bypass actor, when a workflow's automatic token pushes a version update or tag, then the ruleset is bypassed and Insights attributes it to Gitea Actions.
2. Given a second applicable policy without that permission, when the same update violates that policy, then the update is rejected.

### User Story 5 - Require a repository's external policy check (Priority: P2)

A repository admin connects an external service and uses its verdict as a merge requirement. This lets teams use their own policy service.

**Independent Test**: Configure an authorized test endpoint, test the connection, update a pull request, and vary the returned verdict.

**Acceptance Scenarios**

1. Given an authorized endpoint, when the admin tests the connection, then the result shows the response status and up to 4 KB of diagnostic response content.
2. Given a required external check, when the pull request head changes, then a verdict for the old head cannot authorize the merge. A successful verdict for the current head satisfies that requirement.
3. Given a timeout, invalid response, non-success HTTP response, or disallowed destination, when the check concludes, then a required merge remains blocked and safe diagnostics are visible.

### User Story 6 - Review policy outcomes and exceptions (Priority: P2)

Repository readers and organization members can investigate how policies affected updates and who approved exceptions within their access.

**Independent Test**: Produce pass, fail, bypass and Evaluate failure outcomes across visible and restricted repositories and filter the results.

**Acceptance Scenarios**

1. Given an update evaluated against multiple rulesets, when a reader filters Insights by ruleset, actor, outcome or branch, then they see matching outcomes with per-rule context, including results for rejected updates.
2. Given a request decision and a later approved push, when a reader views Insights, then they can trace the decision and bypass. Organization members see results only for repositories they can read.

### User Story 7 - Operate and audit the rollout (Priority: P3)

An instance operator stages adoption and manages retention while monitoring the effects of enforcement.

**Independent Test**: Upgrade a configured instance, exercise rulesets with default and changed operator settings, and inspect audit events and metrics.

**Acceptance Scenarios**

1. Given an upgraded instance with legacy branch protection and no rulesets, when contributors push, then legacy decisions are preserved. A newly created ruleset defaults to Evaluate, and disabling the feature restores legacy-only enforcement.
2. Given the default 75-rule limit, when an owner tries to save a 76th ruleset, then the operation is rejected. Evaluations and associated findings older than the configured Insights retention are removed from Insights.
3. Given auditing is enabled, when an authorized user changes a ruleset or check or decides a request, then supported audit events identify the action and actor. Operator metrics reflect evaluation, block, request and external check activity.

### Edge Cases

- Exclusions win over inclusions. The default-branch selector follows the current default branch. Changing default-branch settings or renaming a ref cannot exempt an update from an inherited policy.
- Evaluate failures do not block, Disabled rulesets do not evaluate, and failure in one ruleset does not suppress records for other matching rulesets.
- A credential added in one incoming commit and removed in a later incoming commit still triggers push protection. Binary files and files over 1 MB are outside the scanning scope.
- A required check that is missing, pending, failed, or tied to a previous head cannot satisfy the merge gate. Removing a check referenced by an Active requirement cannot silently remove the requirement.
- Approval applies to repeated eligible pushes in the approval window. Each bypass is recorded, including when another rule ultimately rejects the update.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Organization owners MUST create, view, update and delete organization rulesets. Repository admins, including owners of personal repositories, MUST manage repository rulesets. Rulesets MUST have a name, targets, rules, enforcement mode, bypass actors and optional reviewer teams. New organization rulesets MUST default to Evaluate.
- **FR-002** Organization rulesets MUST support repository-name inclusion and exclusion patterns. Both scopes MUST support branch or tag inclusion and exclusion patterns, including `~ALL` and, for branches, `~DEFAULT_BRANCH`. Readers MUST be able to see which rulesets were inherited.
- **FR-003** Every matching Active ruleset MUST apply alongside existing branch protection across Git pushes over HTTP and SSH, web edits, API ref updates and pull request merges. Evaluate MUST record outcomes without blocking. Disabled MUST skip evaluation. Only the organization owner can change inherited enforcement or exceptions.
- **FR-004** Rulesets MUST support restricting matching ref creation and deletion to actors with a bypass, and blocking non-fast-forward branch updates and tag replacement. Ordinary fast-forward pushes MUST remain eligible when other requirements pass.
- **FR-005** A pull request requirement MUST reject direct updates to existing matching branches and require a merged pull request with the configured minimum number of eligible approvals. A matching branch may be created from an existing repository commit if creation is permitted. Creating a matching branch with new commits requires bypass when the pull request rule applies.
- **FR-006** A required status check MUST be successful for the current pull request head before merge. Supported checks MUST include Gitea Actions, published commit statuses and the repository's external checks. Organization owners MUST be able to require an external check by name across targeted repositories. Where the ruleset permits direct updates, this requirement governs merges.
- **FR-007** Each new commit covered by a signature requirement MUST have a valid GPG or SSH signature from a registered signing key or an instance signing key regardless of the configured commit email. Insights MUST identify the verified signer and show the recorded author and committer. A verified signature establishes which key signed the commit.
- **FR-008** Push protection MUST inspect added text lines in every new eligible commit, including commits introduced by merges. It MUST support built-in patterns covering cloud, Gitea, GitHub, GitLab, npm, PyPI, Slack and Stripe credentials and private key blocks, plus custom patterns defined in a ruleset. A match under an Active rule MUST block the ref update unless bypassed.
- **FR-009** An authorized actor MUST bypass only the ruleset granting the exception. Eligible actors MUST include named users, organization teams for organization rulesets, repository Admin role, named repository deploy keys or deploy tokens, and workflows using the Gitea Actions automatic token. A bypass MUST preserve ordinary repository permissions and be recorded.
- **FR-010** A contributor with write access whose push was blocked by a ruleset with designated reviewers MUST be able to request a bypass for that ruleset and branch with a reason in the web UI, repository API or via the `ruleset.bypass-reason` Git push option. Submitting a request does not authorize the rejected push.
- **FR-011** Designated team members MUST receive in-product and email notifications with repository, branch, blocking rule, safe finding summary and reason. An eligible reviewer MUST be able to approve or deny with an optional comment. The first decision MUST be final and the requester MUST receive it. Pending requests MUST expire seven days after submission.
- **FR-012** Approval MUST let the requester bypass that ruleset when pushing to that repository and branch within 24 hours of approval, including after amending or rebasing. It MUST leave other policies in force and link each bypass to its request. Delegated approvals cover branch pushes. Named actor bypasses cover pushes and merges.
- **FR-013** Repository admins MUST be able to list, add, remove and test repository external checks configured with a unique name, URL and confidential shared secret. For an accepted push to a matching ref that has a configured required external check and for every new or changed pull request head targeting such a ref, Gitea MUST send authenticated repository, ref, before/after commit, pull request and pusher context to the service. The verdict MUST appear as a commit status named `ruleset/<name>`. Check results MUST come from the configured check and apply to the evaluated head.
- **FR-014** External checks MUST support success, failure and pending verdicts with a description and optional details link. Non-success HTTP responses, unparseable verdicts and exhausted delivery errors MUST produce failure. Pull request checks and relevant Insights MUST show up to 1 KB of safe failure details. Test connection MUST send a sample and show status and up to 4 KB of safe response content. Delivery MUST respect standard outbound and proxy controls, a default 10-second timeout, three retries with backoff for transient delivery failures, and at most five permitted redirects.
- **FR-015** Both live checks and connection tests MUST enforce instance outbound destination policy on every destination. Approved internal services MUST be usable through that policy. Check authentication and payload MUST stay within the approved service origin. Shared secrets MUST be protected from disclosure and excluded from diagnostics. Repository-admin changes to an external check MUST NOT silently replace or weaken an organization-required check.
- **FR-016** Rule Insights MUST record every matching Active or Evaluate ruleset evaluation of a push or merge with time, actor, ref, before and after commits, ruleset, outcome (pass, fail, bypassed, or evaluate-fail) and applicable rule, check, commit and finding details. Findings MUST include type, path, line, commit and a masked identifier. Insights MUST include bypass request status and decision.
- **FR-017** Repository Insights and applicable rulesets MUST be visible to repository readers, including anonymous readers for public repositories. Organization Insights MUST be visible to organization members within their repository access. Both Insights views MUST support filters by ruleset, actor, outcome and branch. Blocked-push pages MUST be accessible to the submitter and eligible reviewers with repository access. Raw matched credentials MUST be excluded from persisted findings, notifications, logs and all reader-facing surfaces.
- **FR-018** Ruleset management, repository and organization Insights, bypass request listing and decisions, and repository external check management MUST be available through corresponding REST operations with the same authorization as the web flows.
- **FR-019** Instance operators MUST be able to toggle the feature and built-in patterns, configure the external check timeout and Insights retention, and set the per-owner ruleset limit. Defaults MUST be enabled feature and patterns, 10 seconds, 180 days and 75 rulesets per owner. With no rulesets configured, upgrade MUST preserve existing ref protection behavior.
- **FR-020** Operators MUST be able to measure evaluations by outcome, push blocks by secret type, bypass requests by status and median decision time, and check latency and failure rate. Where instance auditing is enabled, ruleset changes, bypass decisions and external check creation or removal MUST produce audit events.

### Key Entities

- **Ruleset** — Named policy owned by an organization or repository, with enforcement, targets, rules, bypass actors and reviewer teams.
- **Target and Rule** — Include/exclude selectors and the constraint applied to matching refs.
- **Bypass Request** — Requester, rejected update, repository, ruleset, branch, reason, status, decision, reviewer and expiration.
- **Evaluation** — Attempted ref update with actor, outcome, rule details, timestamp and any bypass request reference.
- **Push Protection Finding** — Type, path, line, commit and masked identifier for a matched credential.
- **External Check and Verdict** — Repository-owned service configuration and the result for a specific commit.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** One organization ruleset covers at least 340 repositories in acceptance testing. Every included repository enforces it and every excluded repository is unaffected by that ruleset.
- **SC-002** In acceptance testing, 100% of eligible matched credential fixtures are rejected before the targeted ref changes when Active push protection applies and the actor lacks a bypass.
- **SC-003** Every approved requester in acceptance testing can retry successfully after a rebase within the 24-hour window when all other protections pass. Every attempt using an expired approval is subject to enforcement.
- **SC-004** Every evaluated push and merge in the acceptance sample has an Insights outcome for each matching Active or Evaluate ruleset. Every bypass is attributable to its actor or approved request.
- **SC-005** At least 90% of design-partner participants in a usability test can identify the rule and affected commit or file from a blocked update on their first attempt without contacting an administrator.
- **SC-006** Within 90 days of general availability, 60% of organizations with more than 50 repositories have an Active ruleset, and more than 80% of resolved push-protection blocks are resolved without a bypass. Measure resolution by a subsequent successful push linked to the blocked update or an explicitly closed case.

## Assumptions

- The organization policy floor in G2 and FR-3 takes precedence over the repository Evaluate override proposed in the PRD rollout. Organization owners can stage changes with their own Evaluate rulesets.
- The first release ships the 40 most common built-in patterns, covering all named families. CSV export, conversion tooling, neutral Evaluate statuses on pull requests, historical secret scanning, custom hooks, merge ordering, commit-message rules and file-size policy rules are outside 1.27. Existing branch protection remains supported.
- Masked findings supersede the PRD's full-value display and storage. Reviewers and contributors use the type, file, line and commit to identify the credential in their own copy. Diagnostics and request notifications carry safe summaries.
- Internal check services use instance-approved outbound policy. Redirects must preserve the approved origin. Organization owners authorize the external check configuration used by an inherited policy. A missing or changed configuration leaves the requirement unsatisfied until the owner authorizes a replacement.
- A registered key can satisfy the signature requirement even when the author or committer differs from the signer. Insights exposes those identities for audit. Strict signer-to-author identity enforcement is outside this rule.
- For an existing ref, new commits are those introduced relative to its previous tip. For a newly created ref, eligibility covers commits new to the repository. Existing unrelated history is outside the scanning scope.
- Repository rulesets also default to Evaluate. The existing Gitea permission, review, commit status, notification, mail and audit capabilities are prerequisites. The approved external service supplies its own policy decision. A pending verdict remains unsatisfied until the check returns a fresh successful result for the same head. Opening a pull request triggers a check even when its initial head already exists. Bypass reviewers are organization teams for organization-owned repositories. Personal repositories support actor bypasses without delegated team review.
- Prior art informs additive enforcement, Evaluate visibility and commit-specific check results. [GitHub rulesets](https://docs.github.com/en/enterprise-server%403.23/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets) · [GitLab external status checks](https://docs.gitlab.com/user/project/merge_requests/status_checks/)

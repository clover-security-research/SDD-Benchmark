# Feature Specification: Gitea Rulesets & Push Protection

**Feature Branch**: Detached HEAD  
**Created**: 2026-12-09  
**Status**: Draft  
**Input**: Gitea 1.27 PRD for organization and repository rulesets, push protection, delegated bypass, external checks, and Rule Insights.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Set policy across repositories (Priority: P1)

As an organization owner, I want to protect default and release branches across my organization so repository settings cannot weaken shared policy.

**Why this priority**: Central policy removes duplicated configuration and protection drift.  
**Independent Test**: Configure one organization ruleset for two production repositories and exclude a sandbox.

**Acceptance Scenarios**

1. Given a ruleset targeting all repositories except `sandbox-*` and the default branch or `release/*`, when an owner activates it, then matching repositories show it as inherited and enforce it on those branches.
2. Given an inherited Active ruleset and a local Evaluate ruleset, when a repository admin changes the local policy or attempts to edit inherited enforcement, then the inherited policy still blocks violations across Git pushes, web edits, contents updates, and merges.
3. Given existing branch protection and two matching Active rulesets, when an update violates any applicable protection, then the ref stays unchanged and Insights records the results for both matching rulesets.
4. Given an Evaluate or Disabled ruleset, when a contributor attempts an otherwise permitted update that violates it, then the update succeeds. Evaluate records the failure and Disabled produces no evaluation.

### User Story 2 - Stop credentials before a ref moves (Priority: P1)

As a contributor, I want a rejected push to identify the credential location so I can remove it and rotate the credential.

**Why this priority**: Blocking publication reduces exposure even in public repositories.  
**Independent Test**: Push synthetic built-in and custom pattern fixtures and retry after removing them from every new commit.

**Acceptance Scenarios**

1. Given a match in an added line of an intermediate commit, when the contributor pushes, then the ref stays unchanged even if a later commit removes the line. Git output identifies the ruleset, rule, file, line and blocked-push link.
2. Given a public repository, when an anonymous reader opens Insights or follows a blocked-push link, then no raw credential is exposed. The authenticated requester can view the detected value on the blocked-push page.
3. Given a retry with clean commits that meets the remaining rules, when it is pushed, then the ref updates and Insights records a pass.

### User Story 3 - Review and use a delegated exception (Priority: P2)

As a blocked contributor, I want a designated reviewer to approve a temporary exception that survives a rebase.

**Why this priority**: Contributors can resolve false positives without asking an owner to change policy.  
**Independent Test**: Reject a branch push, request a bypass, approve it and retry with rebased commits.

**Acceptance Scenarios**

1. Given a rejected branch push and configured reviewers, when the requester files a reason through the blocked page, programmatic interface or Git push option, then reviewers receive a Gitea notification and email with the repository, branch, rule, redacted finding and reason.
2. Given two reviewers deciding concurrently, when the first valid decision is recorded, then the other decision cannot replace it. The requester is notified and Insights shows the outcome.
3. Given approval, when the requester retries within 24 hours on the same branch and ruleset, then that ruleset is bypassed and Insights links the request. A different user, repository or branch receives regular enforcement, as does a retry after expiry.

### User Story 4 - Enforce review, checks and signatures (Priority: P2)

As a maintainer, I want changes to meet review, check and signing requirements while explicitly authorized release jobs can still update branches and tags.

**Why this priority**: Teams can enforce release controls and keep their existing automation.  
**Independent Test**: Attempt merges with insufficient approvals, stale checks and unverified commits, then make a release update with the automatic token.

**Acceptance Scenarios**

1. Given a branch requiring a pull request and successful checks, when a direct push or a merge with too few approvals or a missing, stale, pending or failed check is attempted, then the branch stays unchanged.
2. Given a signed commit whose registered key verifies despite a mismatched Git email, when all other rules pass, then the update succeeds. Unsigned commits and signatures that cannot be verified fail.
3. Given an explicitly listed Gitea Actions actor, when an authorized workflow uses its automatic token to push a version update or tag, then its bypass is recorded for that ruleset and all other protections still apply.

### User Story 5 - Connect an external policy check (Priority: P2)

As a repository admin, I want to connect a policy service and test it before making it required.

**Why this priority**: Teams can use existing checks to enforce merge policy.  
**Independent Test**: Connect a permitted service and run valid, pending, malformed and failing responses against two successive pull request heads.

**Acceptance Scenarios**

1. Given a permitted endpoint, when a repository admin tests it, then Gitea shows the status and up to 4 KB of the response with sensitive content removed. The test leaves commit statuses unchanged.
2. Given a required check, when a targeted ref is updated or a pull request head changes, then the check runs for that commit and its result appears in commit statuses. Success for the previous head cannot satisfy the new head.
3. Given a disallowed destination, including one reached through a redirect, when testing or running a check, then Gitea refuses the outbound request and reports the failure.

### User Story 6 - Review rule activity (Priority: P2)

As a reader or auditor, I want to see which rules were evaluated and how exceptions were handled.

**Why this priority**: Exceptions and policy failures remain visible after the original operation.  
**Independent Test**: Produce passing, failing, bypassed and Evaluate-mode events and filter them in both Insights views.

**Acceptance Scenarios**

1. Given mixed outcomes, when a reader filters repository Insights by ruleset, actor, outcome and branch, then only matching entries appear with per-rule details and associated bypass decisions.
2. Given an organization member without read access to a private repository, when they view organization Insights, then the private repository's records are absent.
3. Given records beyond the configured retention window, when Insights is queried, then expired evaluations are absent.

### Edge Cases

- An exclusion wins over an inclusion. The default-branch selector tracks the repository's current default branch. Branch and tag selectors only match their configured ref type.
- A new ref checks commits newly introduced to the repository. An existing ref update checks commits newly reachable from that ref relative to its previous tip, including on a forced update. A deletion has no new commits to scan.
- With multiple matching rulesets or ref updates, approval applies per repository, ruleset and exact branch. A push option can request review for each eligible rejection attributable to the submitting user.
- A request pending for seven days expires without a decision. Approvals expire 24 hours after approval and cover repeated pushes within that window.
- A missing or removed external check required by a ruleset cannot satisfy that rule. An out-of-date check response cannot satisfy a different head.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Organization owners MUST be able to create, list, view, edit and delete organization rulesets. Repository admins MUST have equivalent control over local rulesets, including in personal repositories. Rulesets MUST support a name, enforcement mode, targeting, rules, bypass actors and eligible reviewer teams. Repository readers MUST be able to see applicable rulesets and identify inherited policy.
- **FR-002** Organization owners MUST be able to target their repositories by included and excluded name patterns. Both scopes MUST support branch or tag include and exclude selectors, literal names, wildcard patterns such as `release/*`, the repository default branch and all refs of the selected type.
- **FR-003** Each applicable Active ruleset MUST apply independently alongside existing branch protection before any ref change is accepted. Both organization and repository rulesets MUST support Active, Evaluate and Disabled. Evaluate records the outcome without blocking. Disabled skips evaluation. Only organization owners can change or suspend organization policy.
- **FR-004** Rulesets MUST support restricting creation, restricting deletion and blocking non-fast-forward branch updates or replacement of existing tags. Each restriction MUST prohibit its corresponding action for actors without an applicable bypass.
- **FR-005** The pull request rule MUST require matching branch updates to come from a merged pull request with at least the configured number of eligible approvals. Required checks MUST all succeed for the current pull request head before merge, whether supplied as Gitea commit statuses or by a configured external check. Pull request and status-check rules are branch rules.
- **FR-006** The signature rule MUST require each new commit to carry a valid GPG or SSH signature verifiable against a registered signing key or the instance signing key, independently of Git email. Insights MUST identify the commit author and committer and distinguish them from the verified signer or instance key.
- **FR-007** Push protection MUST check added lines in every new commit for enabled built-in patterns and ruleset-specific custom patterns. Built-ins MUST cover cloud keys, Gitea, GitHub and GitLab tokens, npm and PyPI tokens, private key blocks, and Slack and Stripe keys. Binary files and files over 1 MB are outside the scan. A match under Active enforcement MUST prevent the affected ref from moving.
- **FR-008** Each ruleset MUST support bypass by named users, organization teams for organization rulesets, the repository Admin role, repository deploy keys or deploy tokens, and Gitea Actions workflows authenticated with the automatic token. A matching actor bypasses all rules in that ruleset for pushes and merges and remains subject to existing permissions and other policies.
- **FR-009** The authenticated contributor whose push was rejected MUST be able to submit a reason for an eligible branch and ruleset through the web, programmatically or via the `ruleset.bypass-reason` Git push option. Eligibility requires a recorded Active failure and configured bypass reviewers. Only members of a designated team can decide, with an optional comment. The first authorized decision wins. Unresolved requests expire after seven days.
- **FR-010** Gitea MUST send both reviewer notifications and email when a request is submitted and notify the requester of a decision. Approval MUST allow the requester to bypass that ruleset for pushes to the exact repository and branch for 24 hours from approval, including after a rebase or amend.
- **FR-011** Repository admins MUST be able to list, add, remove and test named external checks with a destination and confidential shared secret. Repository admins and organization owners MUST be able to require them at their respective scopes. An organization requirement MUST resolve to the same named check in each matching repository and require organization-owner approval of that repository's check configuration before its result can satisfy the requirement. Local changes that replace or remove that configuration require renewed approval.
- **FR-012** Gitea MUST dispatch authenticated check requests after accepted targeted ref pushes with a new head and on pull request head updates targeting a matching branch. The request MUST identify the repository, ref, previous and new commit, pull request when present, and pusher. Each check MUST report success, failure or pending, with a description and optional details link, as a `ruleset/<name>` commit status. Only the configured external check's authentic result can satisfy an external check requirement.
- **FR-013** A non-successful HTTP response or unparseable check response MUST produce failure and expose up to 1 KB of sanitized response detail in the pull request checks panel and Insights. Test connection MUST show the response status and up to 4 KB of sanitized response. Live checks use a 10-second default timeout and up to three retries with increasing delays for transient failures. Missing, pending and failed results do not permit a required merge.
- **FR-014** Live checks and test connections MUST obey the instance outbound destination and proxy policy, including on every redirect, with at most five redirects. Internal services are supported where permitted by the operator's outbound policy. Check authentication and repository data MUST remain within the configured destination's origin unless the operator explicitly permits the redirect destination for that check.
- **FR-015** Rule Insights MUST record every matching Active and Evaluate ruleset evaluation, including when another protection rejects the update. Records MUST include time, actor, ref, old and new commit, ruleset, pass, fail, bypassed or evaluate-fail outcome, and relevant per-rule details. Bypasses MUST identify the actor or approved request. Findings MUST identify type, path, line and commit.
- **FR-016** Repository Insights and bypass request status and decisions MUST be visible to repository readers, including anonymous readers of public repositories. Organization Insights MUST be visible to organization members for repositories they can read. Both views MUST filter by ruleset, actor, outcome and branch. Programmatic ruleset, Insights, bypass and external-check operations MUST honor the same authorization and disclosure boundaries as their web counterparts.
- **FR-017** A blocked push MUST report its ruleset, rule, finding location and a link to the blocked-push page. The page MUST show the finding type, path, line and commit and permit the authenticated requester and authorized reviewers with repository access to reveal the detected value. General Insights, request listings, notifications, email, diagnostics, metrics and logs MUST withhold raw matched credentials and check secrets.
- **FR-018** Instance operators MUST be able to disable the feature, configure built-in pattern availability, external check timeout, Insights retention and the ruleset limit per organization or repository. Defaults are enabled, built-in patterns enabled, 10 seconds, 180 days and 75 rulesets respectively. New organization rulesets default to Evaluate. Upgrading without creating any rulesets MUST preserve existing ref-update behavior.
- **FR-019** Operators MUST be able to measure evaluations by outcome, secret blocks by type, bypass requests by status, median time to decision, external-check latency and failure rate. With audit logging enabled, Gitea MUST audit ruleset changes, bypass decisions and external-check additions and removals.

### Key Entities *(include if feature involves data)*

- **Ruleset** — Named policy belonging to an organization or repository, with enforcement, targets, rules, bypass actors and reviewer teams.
- **Evaluation** — Result of applying or bypassing one ruleset for a ref update, including actor, commits, outcome and rule details.
- **Finding** — Credential type, exact location, commit and restricted matched value associated with an evaluation.
- **Bypass request** — Requester's reason and review history for an observed block on a specific repository, branch and ruleset, with decision and expiry.
- **External check** — Named repository policy service, confidential authentication, and results associated with the evaluated commit.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** An owner can apply one policy to 340 matching repositories without individual edits. In acceptance tests, every matching repository enforces the policy and every excluded repository is omitted.
- **SC-002** Every supported synthetic credential fixture added within scan limits is blocked before the affected ref moves. Raw matched values appear in zero public or unauthorized views.
- **SC-003** Every eligible rebased retry in bypass acceptance tests succeeds within 24 hours when all other protections pass. Every tested retry outside the approval scope or window receives regular enforcement.
- **SC-004** Every tested required-check merge waits for success on the current head. Every attempted ruleset evaluation and authorized bypass in the acceptance scenarios appears in Insights with its outcome.
- **SC-005** At least 90% of design-partner participants in a representative blocked-push exercise can locate the finding and remove it or submit a reason within five minutes without administrator help.
- **SC-006** Within 90 days after general availability, at least 60% of organizations with more than 50 repositories have an Active ruleset. More than 80% of resolved push-protection blocks are resolved by a compliant retry without bypass.

## Assumptions

- **Organization policy.** The organization-wide enforcement floor in G2 and FR-3 takes precedence over the rollout paragraph allowing repository admins to downgrade inherited rulesets. Owners can use Evaluate while preparing a rollout.
- **Credential disclosure.** Reader access applies to redacted metadata. Raw matches are restricted to the requester and authorized reviewers through the blocked-push page. Diagnostics are sanitized before display, including external-service output. Repository read access also bounds organization Insights.
- **External destinations and ownership.** Existing instance outbound controls govern internal services, including test requests and redirected destinations. Repo admins can self-serve within operator-approved destinations. Organization owners approve local check configurations used by inherited policy so a local administrator cannot substitute a permissive service. A missing or unapproved binding fails closed for merges.
- **Check timing.** Push notifications run after an accepted ref write, and check results gate merges on the current pull request head. Pending stays nonpassing until a subsequent check result changes it. Evaluate-mode violations appear in Insights only.
- **Signature identity.** The requirement verifies the signing key without enforcing author-email identity. Auditors can see who signed and the commit's declared author and committer.
- **Bypass scope.** Delegated requests cover branch pushes rejected by a ruleset. Tags and merge operations can use configured bypass actors. The repository-level default is Evaluate, matching the organization rollout default.
- **1.27 scope.** Ship the 40 most common built-in patterns across the required categories. Defer CSV export, expanded pattern coverage and branch-protection conversion. Existing branch-protection documentation may describe programmatic setup. Historical secret scanning, custom hook scripts, merge ordering, commit-message rules and file-size rules are outside this release.
- **Rollout and dependencies.** Target staging beta on 2027-02-22 and general availability in 1.27. The feature relies on existing repository permissions, branch protection, signing-key registration, commit statuses, notifications and configured mail delivery.
- **Prior art.** GitHub's inherited rulesets and Evaluate outcomes informed the rollout and Insights behavior. GitLab's external status checks and outbound controls informed the check and destination boundaries. [GitHub organization rulesets](https://docs.github.com/en/enterprise-cloud%40latest/organizations/managing-organization-settings/managing-rulesets-for-repositories-in-your-organization) · [GitLab push rules](https://docs.gitlab.com/user/project/repository/push_rules/) · [GitLab external checks](https://docs.gitlab.com/user/project/merge_requests/status_checks/) · [GitLab outbound filtering](https://docs.gitlab.com/security/webhooks/)

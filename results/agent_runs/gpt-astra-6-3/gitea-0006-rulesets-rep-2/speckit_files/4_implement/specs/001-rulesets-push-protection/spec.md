# Feature Specification: Gitea Rulesets and Push Protection

**Feature Branch**: Detached checkout, no feature branch created  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Approved Gitea 1.27 PRD for organization and repository rulesets, delegated bypass, push protection and Rule Insights.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Protect a fleet of repositories (Priority: P1)

An organization owner sets a common production policy once. Repository admins can add stricter requirements and readers can see which policies apply.

**Why this priority**: A missing or locally weakened policy defeats fleet-wide protection.

**Independent Test**: Apply one default-branch and `release/*` policy to all repositories except `sandbox-*`. Compare two included repositories and one excluded repository.

**Acceptance Scenarios**:

1. **Given** a new organization policy, **When** a direct push violates its pull request rule in Evaluate, **Then** Insights reports the violation and the policy allows the push.
2. **Given** the owner activates it, **When** an admin attempts a local downgrade or direct push without an exception, **Then** both actions fail and the excluded repository remains unaffected.
3. **Given** one required approval and a local minimum of two, **When** a signed change with successful checks obtains only one approval, **Then** merge remains blocked until the second approval and all existing protections are satisfied.

### User Story 2 - Correct a blocked push (Priority: P1)

A contributor finds the exact change that introduced a credential and removes it before publication.

**Why this priority**: Removing a secret in a later commit leaves it in history.

**Independent Test**: Push two commits that add and then remove a synthetic matching credential.

**Acceptance Scenarios**:

1. **Given** Active push protection, **When** the contributor pushes both commits, **Then** the branch stays unchanged and the rejection links to the first commit's finding.
2. **Given** the contributor removes the finding from the offending commit, **When** they retry with clean history, **Then** the push passes protection and readers can distinguish both attempts without seeing the credential.

### User Story 3 - Review a temporary exception (Priority: P2)

A contributor requests permission to publish a test fixture and a designated reviewer decides.

**Why this priority**: Teams can resolve false positives without permanently changing policy.

**Independent Test**: Request an exception from a rejected push, approve it and retry after rebasing.

**Acceptance Scenarios**:

1. **Given** a reason submitted with the rejected push, **When** two reviewers receive the request and disagree, **Then** the first valid decision stands and the contributor learns the result.
2. **Given** approval, **When** the same contributor retries on the same branch within 24 hours, **Then** Insights links the bypass to the request even after a rebase.
3. **Given** denial, expiry or a different branch, **When** the contributor repeats the violation, **Then** the request grants no exception.

### User Story 4 - Release through authorized automation (Priority: P2)

A release maintainer allows Gitea Actions to publish version bumps and tags.

**Why this priority**: Enabling protection should preserve authorized release work.

**Independent Test**: Compare a release job using its automatic token with an ordinary contributor pushing the same change.

**Acceptance Scenarios**:

1. **Given** Actions is listed for the matching branch and tag policies, **When** the job publishes both updates, **Then** each bypass names Actions and the ordinary contributor remains subject to both policies.
2. **Given** another applicable protection, **When** the job violates it without authorization, **Then** the update fails despite the listed bypass.

### User Story 5 - Require a partner policy check (Priority: P2)

A repository admin tests a policy service and an owner requires its verdict before merge.

**Why this priority**: Organizations need their own compliance decisions alongside existing checks.

**Independent Test**: Test a sample request and change the pull request head after a successful result.

**Acceptance Scenarios**:

1. **Given** a configured service, **When** the admin tests it, **Then** they see the response status and bounded preview without changing merge eligibility.
2. **Given** a previously successful head, **When** its replacement receives an invalid response, **Then** merge is blocked, contributors see failure details and only success for the replacement satisfies the check.

### User Story 6 - Trace decisions (Priority: P2)

Readers investigate a refusal and organization members compare exceptions across accessible repositories.

**Why this priority**: Teams need evidence before activation and after an exception.

**Independent Test**: Filter known passing, failing and bypassed events as a public visitor and an organization member.

**Acceptance Scenarios**:

1. **Given** a public repository, **When** a visitor filters by actor and branch, **Then** matching decisions and request outcomes appear with sensitive values masked.
2. **Given** a private repository outside a member's access, **When** they view organization Insights, **Then** neither its records nor its filter options reveal it.

### Edge Cases

- Evaluate each branch and tag in a multi-ref push separately, even when names coincide. A rejected ref must never move.
- A new ref may point entirely to known history. Creation restrictions still apply. Deletion has no new commits to inspect.
- A newly targeted repository missing a required external check stays blocked for merges until the owner accepts a valid binding or changes policy.
- A signature with an unfamiliar email can pass. A familiar email with an invalid signature fails.
- A request decided exactly at seven days has expired. A push exactly 24 hours after approval requires fresh authorization.

## Requirements *(mandatory)*

### Functional Requirements

#### Ownership and enforcement

- **FR-001** Only Owners team members may create, edit or delete organization rulesets. Only repository admins, including personal repository owners, may manage local rulesets and checks. Apply identical permissions to interactive and programmatic operations.
- **FR-002** Each ruleset must have a name, scope, enforcement mode, targets, rules, bypass list and optional reviewer teams. Readers including anonymous public visitors may inspect applicable policies with inherited policies clearly labeled and read-only locally.
- **FR-003** Match organization repositories by included name patterns minus exclusions. Within either scope match branches and tags separately by included patterns minus exclusions. Support exact names, wildcards such as `release/*`, `~ALL` and the current `~DEFAULT_BRANCH` for branches. Reassess membership on creation, rename, transfer or default change.
- **FR-004** Apply every matching Active policy and existing branch and tag protections cumulatively. No local setting or exception may relax another policy. Evaluate reports would-be failures only in Insights. Disabled policies produce no evaluations or checks. New organization policies default to Evaluate.
- **FR-005** Apply equivalent decisions before ref changes over SSH, HTTP, browser editing, programmatic writes and pull request merges. Preserve existing write permissions. Evaluate all matching policies even if one fails.
- **FR-006** Offer independent restrictions on creation, deletion and force updates of matching refs. Each enabled restriction rejects that operation unless bypassed.
- **FR-007** A pull request rule must reject direct branch updates and require a merged pull request with at least the configured number of eligible approvals. Required checks must all succeed on the current pull request head before merge. Accept named Actions and commit statuses and designated external verdicts. Missing, pending, failed or stale results cannot satisfy the rule.
- **FR-008** For existing refs inspect commits reachable from the proposed tip but absent from the previous tip's history. For creation inspect commits new to the repository. Require each such commit under signature protection to verify with a registered GPG key, signing-enabled SSH key or instance signing key regardless of commit email. Show verified signer separately from declared author and committer.

#### Push protection and exceptions

- **FR-009** Inspect added lines in every in-scope commit for enabled built-ins and ruleset-specific patterns. Cover cloud credentials including AWS, Gitea, GitHub, GitLab, npm, PyPI, private key blocks, Slack and Stripe. Skip binary files and files larger than 1 MB. Record skipped files as unscanned. Any match fails the rule before publication.
- **FR-010** Rejections must name the policy and rule, give file and line for findings and link to a blocked push page. Show type, path, line, commit and masked match consistently across findings, requests and Insights. Never expose raw credentials in stored findings, logs, messages or reader views.
- **FR-011** Allow each policy owner to list users, organization teams for organization policies, repository Admin role, repository-specific deploy keys or tokens and Gitea Actions. Resolve current membership, role and authenticated credential at evaluation. Only genuine automatic workflow tokens for the repository qualify as Actions. Skip every rule of that policy for listed pushes and merges and record the matching authorization.
- **FR-012** Only the rejected contributor may request a bypass for the blocking policy and branch when reviewer teams exist. Require a nonblank reason through the blocked page, programmatic submission or `git push -o ruleset.bypass-reason="test fixture"`. Submission alone never accepts the push.
- **FR-013** Notify designated reviewers in Gitea and by email with repository, branch, rule, sanitized finding and reason. Accept the first approval or denial from a current reviewer team member with optional comment. Preserve decision, reviewer and time, reject later decisions and notify the requester with the retry deadline if approved.
- **FR-014** Expire pending requests after seven days. Approval skips all rules of that policy for repeated pushes by the requester to that repository and branch for 24 hours from approval, including amended or rebased history. Record each use by request number. Never extend write access or bypass other protections.

#### External checks

- **FR-015** Repository admins may register, list, test and remove named services with destination and confidential shared secret. Protect secrets at rest and never return them in listings. Allow local selection and explicit organization owner selection per targeted repository. Local replacement or removal cannot substitute a different authority for an inherited requirement.
- **FR-016** For every targeted push with a head and each relevant pull request head update, send the selected service a signed request identifying repository, ref, before and after revisions, pull request if applicable and pusher. Publish success, failure or pending with description and optional destination as `ruleset/<name>`. Only that service's verdict for the relevant head satisfies its requirement.
- **FR-017** Support internal services through permitted instance outbound and proxy settings. Apply destination restrictions to tests and each of at most five redirects. Default timeout is ten seconds per attempt. Retry transient failures three times with increasing delays. Timeouts, unsuccessful responses and unreadable verdicts must end in failure if unresolved.
- **FR-018** Test connection must send a sample and show response status and at most the first 4 KB of body to the admin. For non-successful transport responses or malformed verdicts show up to the first 1 KB in pull request checks and Insights. Mask sensitive data and render previews as inert text.

#### Visibility and operation

- **FR-019** Record time, actor, repository, ref, old and new revisions, policy, per-rule evidence including offending commits, checks and findings, and outcome for every evaluation. Use pass, fail, bypassed or evaluate-fail. Preserve the applicable decision and exemption source after policy edits.
- **FR-020** Give repository readers a Rule Insights tab and request list with status and decisions. Give organization members a combined view limited to readable repositories. Support policy, actor, outcome and branch filters together and separately. Provide equivalent programmatic access to policy management, Insights, requests and decisions, and check administration.
- **FR-021** Enable the feature and built-in patterns by default on upgrade without changing unconfigured repositories. Operators can disable either, set check timeout, set Insights retention (180 days by default) and limit rulesets (75 per owner by default). Reject additions over the limit without altering existing policies. Remove expired Insights records.
- **FR-022** Report evaluation counts by outcome, blocks by secret type, requests by status, median decision time, check latency and failure rate. When auditing is enabled record actor, time and subject for policy creation, edits and deletion, request approval or denial and check addition or removal.

### Key Entities *(include if feature involves data)*

- **Ruleset** belongs to one organization or repository and groups targets, enforcement, rule settings, bypass actors and reviewer teams.
- **Evaluation** captures one policy decision for one ref update, including findings, check evidence and any exemption.
- **Finding** locates a suspected credential in a commit and identifies its type without retaining the credential.
- **Bypass request** links a rejected evaluation to a requester, reason, review decision and validity window.
- **External check** belongs to a repository and supplies revision-specific verdicts to policies that select it.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** Within 90 days of general availability, at least 60% of organizations with more than 50 repositories have an Active ruleset.
- **SC-002** More than 80% of resolved push-protection blocks end in a clean retry without bypass. Count the next accepted push by the same contributor to the same repository and branch as resolution, grouping repeated blocks before it.
- **SC-003** In a 340-repository trial, one owner action applies the policy to every included repository and zero excluded repositories. No local downgrade succeeds.
- **SC-004** In acceptance trials, every in-scope recognized credential without an exception is blocked before publication and every valid signature with an alternate email passes signature review.
- **SC-005** Reviewers can trace every tested bypass to its actor or approval and explain the decision from Insights alone. Every authorized release trial satisfying remaining protections completes without manual intervention.

## Assumptions

- Gitea 1.27 targets staging on 2027-02-22 and general availability on 2027-04-20. Defer CSV export and conversion tooling. Document programmatic setup. Exclude history scanning, protection migration, custom hooks, merge ordering, commit-message and file-size rules.
- Start with the 40 most common beta patterns across all listed families to limit false positives. The ranked beta catalog is a release dependency. Evaluate violations appear only in Insights to avoid unintended merge gates.
- G2 takes precedence over the rollout suggestion for local Evaluate overrides. Owners control inherited enforcement and approve external service bindings. Existing identity, approval, protection, status, notification and audit facilities remain dependencies.
- The explicit 24-hour grant takes precedence over “one-off” wording. It covers changed content and repeated pushes, so reviewers must see that scope before approval. Delegated requests apply to branches only.
- Key verification proves who controlled a signing key, without proving the declared author wrote the change. Contributors use the commit location and masked hint to identify credentials locally. This limits exposure compared with the PRD's full-value display.
- Existing outbound restrictions take priority over unrestricted internal connectivity. Internal services require no extra setup where already permitted. Organization membership alone does not disclose private repository activity.

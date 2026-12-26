# Feature Specification: Gitea Rulesets & Push Protection

**Feature Branch**: Detached checkout, no feature branch created

**Created**: 2026-12-25

**Status**: Draft

**Input**: Approved Gitea 1.27 PRD for organization and repository rulesets, delegated bypass, push protection and Rule Insights.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Protect production branches across repositories (Priority: P1)

An organization owner previews one production policy, then activates it without asking each repository administrator to copy settings.

**Independent Test** — Apply one policy to two production repositories and exclude a sandbox. Compare direct pushes and reviewed merges before and after activation.

**Acceptance Scenarios**

1. **Given** repositories matching `*` except `sandbox-*`, **when** the owner targets the default branch and `release/*`, **then** both production repositories show the inherited policy and only targeted updates produce preview results.
2. **Given** an Active policy requiring one approval and successful builds, **when** a contributor pushes directly or merges with a missing approval or pending build, **then** the branch stays unchanged. A reviewed merge with successful checks and all other protections satisfied succeeds.
3. **Given** a stricter local approval requirement, **when** an admin removes it or attempts to downgrade the inherited policy, **then** the organization requirement remains enforced and the downgrade is refused.

### User Story 2 - Find and remove credentials before publication (Priority: P1)

A contributor needs enough information to locate and rotate a credential before retrying.

**Independent Test** — Push a synthetic recognized key in an intermediate commit, remove it in the next commit and inspect the rejection.

**Acceptance Scenarios**

1. **Given** Active push protection, **when** either commit introduces a match, **then** the ref stays unchanged and the contributor can follow the rejection link to the exact finding.
2. **Given** the contributor rewrites all offending commits, **when** the clean history is pushed, **then** protection passes and Insights retains the earlier failure.
3. **Given** a public repository, **when** an anonymous reader opens Insights, **then** they can identify the failed rule without learning the credential.

### User Story 3 - Verify signed releases and permit automation (Priority: P1)

Release managers protect tags and require signed work while allowing designated workflows to publish version updates.

**Independent Test** — Compare signed and unsigned updates, then run a listed release workflow against a protected branch and tag.

**Acceptance Scenarios**

1. **Given** a registered signing key, **when** a validly signed commit uses a different email, **then** it passes. An unsigned intermediate commit causes rejection.
2. **Given** a restriction on tag creation and direct branch pushes, **when** listed Gitea Actions automation publishes a tag and version bump with its automatic token, **then** both record the automation bypass. An ordinary contributor receives no such exemption.
3. **Given** independent branch protection denies that workflow, **when** the workflow retries, **then** the branch remains unchanged.

### User Story 4 - Review an exception for a fixture (Priority: P2)

A blocked contributor asks the designated team for a time-limited exception and can rebase before retrying.

**Independent Test** — Submit a reason with a rejected push, approve it, then retry on the same and a different branch.

**Acceptance Scenarios**

1. **Given** a rejected push, **when** the contributor requests review, **then** reviewers receive both notifications and can inspect the reason and finding.
2. **Given** two reviewers act concurrently, **when** approval wins, **then** the later denial has no effect. A rebased retry within 24 hours records the request number. Another user or branch receives no exemption.
3. **Given** denial, seven days without a decision or an elapsed approval window, **when** the contributor retries, **then** normal enforcement applies.

### User Story 5 - Require a partner policy check (Priority: P2)

A repository admin connects an internal service and verifies its response before making it a merge condition.

**Independent Test** — Test the connection and change the pull request head after a successful decision.

**Acceptance Scenarios**

1. **Given** an authorized internal service, **when** the admin tests it, **then** the admin sees the response status and bounded preview.
2. **Given** success on the previous head, **when** a new head receives a malformed response, **then** the merge waits for success on that head and the failure appears in checks and Insights.

### User Story 6 - Explain enforcement decisions (Priority: P2)

Readers investigate a blocked change and organization members review exceptions across repositories.

**Independent Test** — Filter a mix of passes, failures, preview violations and bypasses by actor and branch.

**Acceptance Scenarios**

1. **Given** a request-based bypass, **when** a reader opens its evaluation, **then** they can trace the decision, reviewer and applicable window.
2. **Given** an organization member lacks access to a private repository, **when** they filter organization Insights, **then** no details from that repository appear.

### Edge Cases

- A branch and tag sharing a name match only their respective target types. Exclusions win over inclusions. A default-branch change moves the symbolic target on the next evaluation.
- Evaluate every ref in a multi-ref push separately. A permitted ref cannot authorize a prohibited one. Deletion has no new commits to scan.
- A failed check cannot be replaced by success from a different source with the same display name. Removing a required check leaves it unsatisfied.
- A contributor who loses write access cannot use an outstanding approval. A rejected push remains rejected when it also submits a request.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-01** Organization Owners team members alone manage organization rulesets. Repository admins, including personal repository owners, manage local rulesets. Support listing, viewing, creating, editing and deleting within these permissions through settings and programmatic access. Show name, source, enforcement, targets, rules, bypass list and reviewer teams.
- **FR-02** Support organization repository-name includes and excludes, and branch or tag includes and excludes for every ruleset. Support exact names, wildcards such as `release/*`, `~ALL` and branch-only `~DEFAULT_BRANCH`. Reassess membership after creation, rename or transfer.
- **FR-03** Apply all matching Active rulesets alongside existing protections across HTTP and SSH pushes, browser edits, programmatic content changes and pull request merges. Reject violations before the ref moves. Evaluate records would-be failures without blocking. Disabled produces no evaluation. Local changes cannot weaken inherited policy.
- **FR-04** Independently restrict creation, deletion and force updates of matching refs. Only an applicable bypass permits a restricted operation.
- **FR-05** A required pull request permits branch changes only through a merge with at least the configured number of valid approvals. Use Gitea's current review eligibility rules.
- **FR-06** Require success for every selected Actions, published commit status and external check on the current pull request head before merge. Missing, pending and failed results do not qualify.
- **FR-07** Verify every newly introduced commit against any registered GPG or signing-enabled SSH key or instance signing key, regardless of commit email. Reject missing, invalid or unknown signatures. Show verification, signer key, author and committer separately.
- **FR-08** Inspect added lines in every newly introduced commit, including intermediate changes, in text files up to and including 1 MB. Skip binary and larger files. For existing refs consider commits reachable from the new tip but absent from the old tip. For creation exclude commits already reachable from repository refs. Block any match against enabled built-ins or ruleset-specific patterns.
- **FR-09** Cover cloud credentials including AWS, Gitea, GitHub, GitLab, npm, PyPI, private key blocks, Slack and Stripe. Reject invalid custom patterns at configuration time. Report the ruleset, rule, path, line and blocked-push link in rejection output. Show the pusher the detected value, type, file, line and commit on that page. Keep findings consistent across review and Insights.
- **FR-10** Allow explicit exemptions for users, organization teams on organization policies, repository Admin role, repository-bound deploy keys and tokens, and Gitea Actions automatic-token workflows. Match authenticated identity and current membership. Skip every rule of that ruleset for matching pushes and merges, recording the actor. No exemption grants write access or overrides another protection.
- **FR-11** Only the rejected contributor may request bypass for a blocking ruleset with reviewers. Require a reason through the blocked page, programmatic submission or `ruleset.bypass-reason` push option. Link each request to its rejection, repository, branch and ruleset.
- **FR-12** Notify designated reviewers in Gitea and by email with repository, branch, rule, safe finding summary and reason. Accept the first approval or denial from a current reviewer team member with an optional comment. Notify the requester of the decision and exact approval deadline. Expire undecided requests at seven days.
- **FR-13** For 24 hours from approval, exempt all requester pushes on that repository and branch from that ruleset, including amended and rebased commits. Record each use against the request. At the deadline resume enforcement.
- **FR-14** Repository admins can list, register, test and remove named external checks with a destination and confidential shared secret. Permit selection locally and by organization owners across targeted repositories. Preserve organization control over trusted service identity and replacement. Keep secrets encrypted and unavailable in read views.
- **FR-15** Request each selected check on every targeted push with a new tip and each pull request head update targeting a covered branch. Authenticate requests with the shared secret and convey repository, ref, before and after revisions, pull request when applicable and pusher. Publish success, failure or pending as `ruleset/<name>` with description and destination link for the evaluated revision.
- **FR-16** Support internal services without per-service operator setup, subject to instance outbound and proxy restrictions at every destination. Follow at most five redirects. Default timeout is ten seconds. Retry transient errors up to three times with increasing delays. Treat exhausted delivery errors, non-success response codes, malformed results and unknown states as failures.
- **FR-17** Connection tests send sample data and display response status and up to the first 4 KB of body to the admin. Show up to the first 1 KB of a failed response in pull request checks and Insights. Render diagnostics as inert text and redact credentials.
- **FR-18** Record each matching evaluation with time, actor, repository, ref, old and new revisions, ruleset, pass, fail, bypassed or evaluate-fail outcome and per-rule evidence including failing commits, checks, findings and exemption source. Preserve separate outcomes even when another policy blocks.
- **FR-19** Provide repository Rule Insights and an organization-wide view with ruleset, actor, outcome and branch filters. List requests, status, decision, time, reviewer and comment. Repository readers including anonymous public readers may view applicable rulesets, Insights and requests. Organization views require membership and respect repository visibility. Support equivalent programmatic reads and authorized review decisions.
- **FR-20** Enable by default on upgrade with no behavior change until configured. Operators can disable rulesets, toggle built-in patterns (default on), set check timeout, set Insights retention (180 days) and cap rulesets per owner (75). Reject creations beyond the cap without changing existing policies. Remove expired Insights history.
- **FR-21** Report counts by evaluation outcome, secret type blocked and request status, median decision time, check latency and failure rate. When auditing is enabled, record ruleset creation, edits and deletion, request decisions and check registration or removal with actor and time.

### Key Entities *(include if feature involves data)*

- **Ruleset** — An organization or repository policy combining scope, mode, rules, exceptions and reviewer teams.
- **Evaluation** — One policy decision for a ref change, linked to findings, check results and any exemption.
- **Finding** — A detected credential with type, location, revision and sensitive matched value.
- **Bypass request** — A rejected contributor's reason, scope, review history, decision and expiry.
- **External check** — A repository service registration with trusted identity and revision-specific results.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** Within 90 days of general availability, at least 60% of organizations with more than 50 repositories have an Active organization ruleset.
- **SC-02** More than 80% of resolved push-protection blocks end with a clean retry without bypass. Count the first successful retry by the same contributor on the same repository, branch and policy once per incident.
- **SC-03** In release acceptance trials, one owner action covers all matching repositories in a 340-repository organization and zero excluded repositories. No local downgrade succeeds.
- **SC-04** Across every supported update channel, all in-scope seeded credentials stop unexempted Active updates before publication. All otherwise valid signed samples with differing emails pass.
- **SC-05** Reviewers can identify who authorized each sampled exception, why and when it applied for 100% of sampled bypass requests used during retention. Every designated automation trial succeeds when other protections permit it.
- **SC-06** In beta walkthroughs, at least four of five contributors can locate the offending line and explain how to resolve the block without administrator assistance.

## Assumptions

- Gitea 1.27 targets staging on 2027-02-22, freeze on 2027-03-15 and release on 2027-04-20. Existing permissions, reviews, signing keys, status reporting, notifications, mail and outbound controls are dependencies.
- G2 takes precedence over the conflicting local Evaluate override in rollout. Only owners change inherited enforcement. Organization policies default to Evaluate, local ones to Active. Organization owners must approve changes to service bindings used by inherited checks. Missing bindings cannot satisfy a requirement.
- The explicit 24-hour grant overrides the summary's one-off wording. It covers repeated pushes and changed content, including new findings. It excludes tags and separate merge decisions. The approval screen must explain this scope.
- Key verification proves use of a registered key. It cannot establish that the named author signed. Historical scanning, binary files and oversized files remain outside the credential guarantee.
- To avoid publishing rejected secrets, only the original pusher may reveal the full match on the blocked page. Requests, emails, logs and shared Insights use masked evidence. This narrows the PRD's matched-text visibility.
- Ship all 120 beta patterns by default for coverage, subject to obtaining the beta catalog. Preview violations appear only in Insights without a neutral pull request result. Preview-only checks cannot gate merges.
- Defer CSV export and the conversion button beyond 1.27. Document manual policy setup through existing management interfaces. Exclude automatic migration, custom hook scripts, merge ordering, message and file-size rules.
- The beta usability threshold and release trial sizes are proposed acceptance measures. Adoption and resolution use the PRD targets.

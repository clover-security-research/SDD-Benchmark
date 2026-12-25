# Feature Specification: Rulesets and Push Protection

**Feature Branch**: Existing checkout (detached HEAD)  
**Created**: 2026-12-24  
**Status**: Draft for planning  
**Input**: Approved Gitea 1.27 Rulesets & Push Protection PRD

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Set a common release policy (Priority: P1)

An organization owner sets one policy for production repositories. A repository admin can see which rules come from the organization and add local requirements. This removes the need to copy protections each time the organization creates a repository.

**Independent test and acceptance scenarios**

1. Given two production repositories and one named `sandbox-demo`, when the owner includes `*`, excludes `sandbox-*`, and targets the default branch and `release/*`, both production repositories show the inherited policy and the sandbox does not.
2. Given a policy requiring one approval, when a contributor pushes directly in Evaluate mode, the push succeeds and Insights records the violation. After the owner switches to Active, the same update requires a merged pull request with an approval.
3. Given an inherited policy and stricter local branch protection, when an admin attempts to downgrade the inherited policy, the change is refused. A pull request satisfying only the inherited policy still cannot merge.

### User Story 2 - Keep credentials out of a branch (Priority: P1)

A contributor needs to find the exact line that blocked a push and remove the credential before anyone can fetch it from the branch.

**Independent test and acceptance scenarios**

1. Given an Active push protection rule, when an intermediate commit introduces a recognized test credential and the tip removes it, the branch stays at its previous commit. The rejection identifies the rule, ruleset, path, line and blocked-push link.
2. When the contributor opens the link, they can identify the credential and offending commit. After removing the finding from every incoming commit, they can retry successfully if all other protections pass.

### User Story 3 - Review a fixture exception (Priority: P2)

A contributor requests an exception for a fixture. A designated reviewer can grant it without asking an owner to suspend protection for everyone.

**Independent test and acceptance scenarios**

1. Given a rejected push and a designated reviewer team, when the contributor submits a reason, reviewers receive an in-product notification and email. If two reviewers decide concurrently, only the first decision takes effect.
2. Given approval, when the requester rebases and retries on the same branch within 24 hours, Insights links the bypass to the request. A different contributor or branch receives no grant. After expiry a violating retry is rejected.

### User Story 4 - Publish a release (Priority: P2)

A maintainer can authorize release automation to push a version bump and tag without requiring manual approval on each release.

**Independent test and acceptance scenarios**

1. Given a ruleset listing Gitea Actions, when a workflow uses its authorized automatic token, its matching updates show “bypassed by Gitea Actions.” An ordinary push with the same commit author receives no automation bypass.
2. Given another applicable Active ruleset without that exception, when the release violates its rules, the update is rejected.

### User Story 5 - Require a policy service before merge (Priority: P2)

A repository admin connects a policy service and checks its response before making it a merge requirement.

**Independent test and acceptance scenarios**

1. Given a configured service, when the admin tests it, the admin sees the response status and bounded diagnostic text. When a pull request head changes, the service receives the new revision for evaluation.
2. Given a successful check on the previous head, when the new head is pending, fails or has no result, the pull request remains blocked. Success on the current head satisfies that check.

### User Story 6 - Trace an exception (Priority: P2)

Readers can explain why an update passed and organization members can review exceptions across repositories they can read.

**Independent test and acceptance scenario**

1. Given a bypassed release and an unrelated failed push, when a reader filters Insights by release branch, actor, ruleset and outcome, the release record identifies the actor and exception. Removing the filters reveals the failure and its per-rule evidence.

### Edge Cases

- Evaluate each branch or tag in a multi-ref push. A branch pattern never selects a tag with the same short name. Exclusions win over inclusions and default-branch targeting follows a rename.
- For an existing ref, inspect commits reachable from its proposed tip that were absent from its old history. For a new ref, inspect commits newly introduced to the repository. Deleting a ref checks deletion restrictions without requiring a new head.
- A successful check on an earlier revision, a missing required service, or an identically named ordinary status cannot satisfy a required external check.
- A registered signing key can verify a commit whose author email belongs to someone else. Show the verified signer separately from the declared author and committer so auditors can distinguish these claims.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Organization owners manage organization rulesets. Repository admins, including personal repository owners, manage local rulesets. Settings and programmatic access support creation, listing, reading, editing and deletion within those permissions. Each ruleset carries a name, enforcement mode, targets, rules, bypass actors and optional reviewer teams.
- **FR-002** Organization owners select repositories by name includes and excludes. At either scope, select branches or tags with include and exclude patterns, literal names, wildcards, `~DEFAULT_BRANCH` and `~ALL`. Show inherited policies and their enforcement in targeted repository settings.
- **FR-003** Apply every matching Active policy together with existing branch protection on HTTP and SSH pushes, web edits, contents updates and pull request merges. Evaluate records results without blocking. Disabled skips evaluation. Only the organization owner can change organization enforcement.
- **FR-004** Offer independent restrictions on matching ref creation, deletion and force pushes. Reject the restricted operation unless the relevant ruleset grants a bypass.
- **FR-005** A branch requiring a pull request may change only by merging a pull request with at least the configured number of approvals, subject to authorized bypass.
- **FR-006** For required checks, all selected Actions, commit-status and external checks must succeed on the current head before merge.
- **FR-007** When verified signatures are required, every new commit must verify with a registered GPG signing key, a registered SSH key authorized for signing, or the instance signing key. A different commit email alone cannot cause rejection. Missing, invalid and unrecognized signatures fail.
- **FR-008** Scan added lines of each new commit in nonbinary files up to and including 1 MiB. Combine enabled built-ins with ruleset-specific patterns. Built-ins cover cloud provider credentials, Gitea, GitHub, GitLab, npm, PyPI, private key blocks, Slack and Stripe. An Active match blocks the ref update before publication. Provide the blocked push page at `/{owner}/{repo}/rulesets/blocked/{id}`.
- **FR-009** A listed user, organization team (organization rulesets), repository Admin role, repository deploy key or token, or authenticated Gitea Actions automatic token can bypass all rules of that particular ruleset on pushes and merges. Each bypass requires existing write authority and leaves an Insights record.
- **FR-010** Only the rejected contributor can request a bypass for the blocking ruleset and branch when it has reviewer teams. Accept a reason through the blocked-push page, programmatic access, or the `ruleset.bypass-reason` push option. Submitting a reason leaves the push rejected.
- **FR-011** Notify reviewer teams in Gitea and by email with repository, branch, blocking rule, finding summary and reason. Any designated reviewer can approve or deny with an optional comment. Preserve the first decision, reviewer and time and notify the requester of the result and approval deadline.
- **FR-012** Approval covers all pushes by that requester to that repository and branch under that ruleset for 24 hours from approval, including amended or rebased commits. Record the request identifier on each use. Other rulesets and branch protection still apply.
- **FR-013** An undecided request expires seven days after submission. A denied or expired request grants no exception and cannot subsequently be approved.
- **FR-014** Repository admins can list, add and remove named external checks with a destination and confidential shared secret. Owners may select checks in organization rulesets. On each targeted push with a new head and each applicable pull request head update, send repository, ref, before and after revisions, pull request if present, and pusher in a shared-secret-signed request. Publish the returned success, failure or pending state, description and details link as `ruleset/<name>` for that revision.
- **FR-015** Support internal check services under the instance outbound and proxy settings, a default 10-second timeout, up to five permitted redirects and three retries with backoff for delivery failures. Test connection sends a signed sample and presents the status and up to the first 4 KiB of safe response text to the admin.
- **FR-016** An unsuccessful response, invalid result or exhausted delivery attempts yields failure. Show the status and up to the first 1 KiB of safe diagnostic text in the pull request checks panel and Insights when a response exists.
- **FR-017** Record each evaluated push or merge per ruleset with time, authenticated actor, ref, old and new revisions, outcome (pass, fail, bypassed or evaluate-fail), and per-rule evidence. Identify failing commits, checks, finding types and locations, verified signer and declared identities, or the authority for a bypass as applicable.
- **FR-018** Repository readers, including anonymous public readers, can view applicable rulesets, Insights at `/{owner}/{repo}/rulesets/insights`, and bypass request summaries. Organization members can view organization Insights across repositories they may read. Both views support ruleset, actor, outcome and branch filters and programmatic retrieval.
- **FR-019** Insights lists bypass requests, reasons, status, decisions, comments and linked evaluations. Authorized reviewers can decide requests through the interface or programmatically.
- **FR-020** Operators can disable rulesets, toggle default secret patterns, adjust external check timeout, Insights retention and the ruleset limit per owner. Defaults are enabled, built-ins enabled, 10 seconds, 180 days and 75 rulesets respectively. Upgrades introduce no policy until one is created. New organization policies start in Evaluate.
- **FR-021** Report evaluation counts by outcome, blocks by secret type, requests by status, median decision time, external check latency and failure rate. With auditing enabled, record ruleset creation, edits and deletion, request decisions and check additions and removals.

### Key Entities

- **Ruleset** groups rules, enforcement, repository and ref targets, actors and reviewer teams under one owner.
- **Evaluation** records a ruleset decision for one ref update. A secret finding identifies its type, file, line, commit and protected match.
- **Bypass request** links a rejected evaluation to its requester, reason, scope, reviewers, decision and expiry.
- **External check** associates a repository and policy service with an authenticated result on a particular revision.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** Within 90 days of general availability, at least 60% of organizations with more than 50 repositories have an Active ruleset.
- **SC-002** Over the same period, more than 80% of push-protection blocks are resolved by a compliant retry without a bypass. Count distinct blocked incidents once and report unresolved incidents in the denominator.
- **SC-003** In release acceptance, one owner action activates the same policy across all matching test repositories. Every violating update in the supported entry-point scenarios is blocked before the ref moves unless an applicable exception exists.
- **SC-004** In acceptance trials, contributors can locate and remove each seeded credential using the rejection and blocked-push page. Reviewers can trace every tested exception to its actor or approval, including after a rebase.
- **SC-005** All correctly signed test commits using a registered signing key pass the signature rule across alternate author emails. The release workflow completes both its authorized version bump and tag push.

## Assumptions

- Organization policy is the floor. The repository-level downgrade described in rollout conflicts with G2 and FR-3, so only the owner can stage inherited enforcement. An organization's required external check must be bound to an owner-approved service identity per repository. Removing or replacing that service leaves the requirement unsatisfied until the owner accepts the replacement.
- FR-7 defines verification by key possession. Report signer identity explicitly. The release does not promise that free-form commit metadata authenticates the named engineer.
- FR-12 defines a reusable 24-hour branch grant despite the summary's “one-off” wording. Show its full scope and expiry before approval. A grant belongs to a branch, so tag exceptions require a listed actor.
- Preserve raw matched text only for the rejected contributor and authorized reviewers inspecting the restricted finding. Shared Insights, request listings, email, logs and metrics use masked evidence. Apply the same visibility boundary to excerpts and free-text fields containing a known match.
- Self-service checks work for internal CI reachable under operator-approved destination policy. Apply that policy on tests, deliveries and every redirect. Treat response excerpts as untrusted text, redact sensitive content and limit shared diagnostics to material suitable for repository readers.
- Ship the 40 most common beta patterns covering the specified families. Defer CSV export and automatic branch-protection conversion beyond 1.27. Document coexistence and programmatic management. Evaluate-mode violations appear only in Insights, with no additional neutral pull request status.
- Scope excludes historical secret scans, custom hook scripts, merge ordering, commit-message rules and file-size policies. Evaluation depends on existing repository permissions, branch protection, signing keys, statuses, notifications and mail delivery.
- Release targets are staging with Ostara and Lumen on 2027-02-22, feature freeze on 2027-03-15 and Gitea 1.27 general availability on 2027-04-20.
- Prior art reviewed for policy layering and revision-specific external checks: [GitHub rulesets](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets) and [GitLab external status checks](https://docs.gitlab.com/user/project/merge_requests/status_checks/).

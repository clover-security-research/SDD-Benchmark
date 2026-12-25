# Feature Specification: Rulesets & Push Protection

**Feature Branch**: `001-rulesets-push-protection` (directory name only; no git branch was created)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Gitea Rulesets & Push Protection — organization-wide rules for branches and tags, with delegated bypass and secret blocking" (Product requirements document, Gitea 1.27, approved for build)

## User Scenarios & Testing *(mandatory)*

<!--
  IMPORTANT: User stories should be PRIORITIZED as user journeys ordered by importance.
  Each user story/journey must be INDEPENDENTLY TESTABLE - meaning if you implement just ONE of them,
  you should still have a viable MVP (Minimum Viable Product) that delivers value.

  Assign priorities (P1, P2, P3, etc.) to each story, where P1 is the most critical.
  Think of each story as a standalone slice of functionality that can be:
  - Developed independently
  - Tested independently
  - Deployed independently
  - Demonstrated to users independently
-->

### User Story 1 - Define one branch policy for many repositories (Priority: P1)

An organization owner creates a ruleset once and applies it to many repositories and branches at the same time, for example every repository except those matching `sandbox-*`, on the default branch and on `release/*`. The ruleset shows as inherited in each targeted repository. Repository admins can add their own rulesets on top, but cannot weaken or switch off the organization's rules.

**Why this priority**: This is the core value of the feature. Organizations with hundreds of repositories currently copy branch protection by hand or with scripts, and drift is constant. Without a single organization-wide policy, no other part of the feature is useful.

**Independent Test**: Create an organization ruleset targeting several repositories and a branch pattern with one rule (for example, block force pushes) in Active mode. Verify that a force push to a matching branch in a targeted repository is rejected, that a non-targeted repository and a non-matching branch are unaffected, and that the ruleset is listed as inherited in the targeted repository's settings.

**Acceptance Scenarios**:

1. **Given** an organization owner and an Active organization ruleset targeting `*` excluding `sandbox-*` and the default branch, **When** a contributor force-pushes to the default branch of a matching repository, **Then** the push is rejected and the rejection names the ruleset and the rule.
2. **Given** the same ruleset, **When** a contributor force-pushes to a branch that does not match the ruleset's branch targets, **Then** the push is accepted.
3. **Given** a repository admin who adds a repository ruleset requiring pull requests on `main`, **When** a contributor pushes directly to `main`, **Then** both the organization rules and the repository rules are applied, and the push must satisfy all of them.
4. **Given** a repository admin, **When** they try to remove or relax a rule of an inherited organization ruleset, **Then** the system does not allow it: repository rulesets can only add rules.
5. **Given** an organization owner creates a new ruleset without changing its enforcement mode, **When** the ruleset is saved, **Then** its mode is Evaluate, so pushes are recorded but not blocked.
6. **Given** an organization owner has granted a specific repository an Evaluate override for an inherited Active ruleset, **When** pushes to that repository are evaluated, **Then** they are recorded as Evaluate only for that repository, and the ruleset card shows that the override was set by the organization owner.

---

### User Story 2 - Block credentials before they reach the repository (Priority: P1)

A contributor pushes a commit that adds a recognized secret (for example, an AWS secret access key) to a targeted branch. The push is rejected before the branch moves. The contributor sees which ruleset and rule blocked the push, the file and line, and a link to a page that explains which credential to rotate. Pushes without secrets are not slowed down or blocked.

**Why this priority**: Credentials reaching repositories is a recurring security incident (14 enterprise support tickets in two quarters). Blocking at push time is the most direct fix, and it is the reason public open-source projects and regulated organizations adopt the feature.

**Independent Test**: With a ruleset that enables push protection on a branch, push a commit containing a sample AWS-style access key to that branch. Verify the push is rejected, the branch reference does not change, the rejection output contains the ruleset, rule, file, line and link, and the blocked-push page shows the finding without revealing the full secret. Then push a commit with the secret removed and verify it is accepted.

**Acceptance Scenarios**:

1. **Given** a ruleset with push protection targeting `main`, **When** a contributor pushes a commit adding `AWS_SECRET_ACCESS_KEY=…` to `deploy/env.sh`, **Then** the push is rejected, `main` does not move, and the rejection output names the ruleset, rule, file, line and the blocked-push page link.
2. **Given** a blocked push, **When** the contributor opens the blocked-push page, **Then** it shows the credential type (*AWS secret access key*), file, line and commit, and shows the detected value only in masked form.
3. **Given** a blocked push, **When** the contributor removes the secret and pushes again, **Then** the push is accepted.
4. **Given** a push that adds only lines that match no pattern, **When** it is evaluated, **Then** it is accepted and no finding is recorded.
5. **Given** a ruleset with a custom pattern defined for its branch targets, **When** a commit adds text matching that pattern, **Then** the push is rejected with a finding of that custom type.

---

### User Story 3 - Let automation and named maintainers push through rules (Priority: P1)

Release automation and named people or teams can bypass rules of a ruleset that would otherwise block them. A release workflow that bumps versions and pushes tags to `main` keeps working without opening pull requests, and the bypass is recorded in Rule Insights.

**Why this priority**: Rules that break release automation are switched off within days, which removes the protection for every repository in the organization. The bypass list is what makes organization-wide rules safe to enable.

**Independent Test**: With a ruleset requiring pull requests on `main` and a bypass list containing the Gitea Actions entry, run a workflow that pushes a version-bump commit to `main` using the automatic token. Verify the push is accepted and recorded as bypassed by Gitea Actions. Then push the same commit as a contributor who is not on the bypass list and verify it is rejected.

**Acceptance Scenarios**:

1. **Given** a ruleset with bypass entry *Gitea Actions*, **When** a workflow in the same repository pushes a commit to `main` with the automatic token, **Then** the push is accepted and recorded as *bypassed by Gitea Actions*.
2. **Given** a ruleset with bypass entry team `release-managers`, **When** a member of that team pushes to a targeted branch that would otherwise be rejected, **Then** the push is accepted and recorded as bypassed.
3. **Given** a bypass entry for a user, deploy key or deploy token of the repository, **When** that identity pushes, **Then** it skips the rules of that ruleset only, and other rulesets still apply.
4. **Given** the workflow runs from a fork pull request, **When** it attempts to push with the automatic token, **Then** the Gitea Actions bypass does not apply.

---

### User Story 4 - Accept signed commits regardless of git email configuration (Priority: P2)

An organization requires every commit on release branches to be signed. A developer who signs commits with a key registered on the instance passes the rule, even if the commit's author email differs from the email on the key (laptop config, a noreply address, or a personal address). An unsigned commit, or a commit signed with an unknown key, is rejected with a clear reason.

**Why this priority**: Brightwater Payments reported that 41% of blocked pushes came from developers who were signing correctly. A signature rule that misfires this way gets disabled. Auditors (Kestrel Avionics) also need proof that each commit was signed by the engineer named on it.

**Independent Test**: With a ruleset requiring verified signatures on `release/*`, push a commit signed with a registered key whose email differs from the commit's author email; verify it is accepted. Push an unsigned commit and a commit signed with an unregistered key; verify both are rejected with a reason that states which check failed.

**Acceptance Scenarios**:

1. **Given** a commit signed with a GPG or SSH key registered to a user on this instance, whose author email differs from the key's email, **When** it is pushed to a targeted branch, **Then** the commit satisfies the signature rule.
2. **Given** a commit signed with the instance signing key, **When** it is pushed, **Then** it satisfies the signature rule.
3. **Given** an unsigned commit or a commit signed with an unknown key, **When** it is pushed, **Then** the push is rejected and the rejection names the commit and the reason.
4. **Given** a release branch audit, **When** an auditor views Rule Insights, **Then** each verified commit shows its author, committer and the key that verified it.

---

### User Story 5 - Request and grant a one-off bypass (Priority: P2)

A contributor whose push was blocked submits a bypass request with a reason, from the blocked-push page, the API, or a push option. Bypass reviewers (members of a configured team) are notified and approve or deny the request. An approved request lets the contributor push to that branch for 24 hours, including after a rebase or amend, without the contributor redoing the branch.

**Why this priority**: Blocked contributors currently ping an admin in chat. A reviewed, time-limited exception keeps a legitimate test fixture moving while leaving a record. Lumen Labs needs approvals that survive rebases.

**Independent Test**: Block a push containing a test fixture secret on a ruleset with bypass reviewers. Submit a bypass request with a reason. Verify that reviewers are notified in the product and by email. Approve it as a reviewer. Rebase the branch so commit IDs change, push again, and verify the push is accepted and recorded as bypassed with the request number. Then verify a push to a different branch, and a push after 24 hours, are blocked again.

**Acceptance Scenarios**:

1. **Given** a push rejected by a ruleset that has bypass reviewers, **When** the contributor submits a bypass request with a reason, **Then** the request is created with status pending and every member of the reviewer team is notified in the product and by email, with the repository, branch, rule, finding and reason.
2. **Given** a pending request, **When** a member of a reviewer team approves it, **Then** the contributor sees "Approved — push again within 24 hours".
3. **Given** an approved request, **When** the contributor rebases or amends and pushes the same branch within 24 hours, **Then** the push is accepted and recorded as *bypassed (request #N)*.
4. **Given** an approved request, **When** the contributor pushes to a different branch or after 24 hours, **Then** the rules are applied normally.
5. **Given** two reviewers deciding the same request, **When** the first decision is recorded, **Then** the second reviewer sees that the request is already decided and cannot change the outcome.
6. **Given** a pending request, **When** 7 days pass without a decision, **Then** the request expires and grants no bypass.
7. **Given** a contributor who is a member of the reviewer team, **When** they open their own request, **Then** they cannot approve or deny it.

---

### User Story 6 - See every evaluation and exception in Rule Insights (Priority: P2)

Repository readers and organization members can see why a push was blocked, which rule it failed, and who passed through a rule with a bypass or an approved request. Every evaluation is recorded, including passes, Evaluate-mode results and bypasses.

**Why this priority**: Accountability is what makes delegated bypass acceptable to auditors and to security teams. Contributors also need the same record to understand their own blocked pushes.

**Independent Test**: Generate one pass, one failure, one bypass by an actor, one Evaluate-mode failure and one approved request in a repository. Open the repository's Rule Insights and filter by ruleset, actor, outcome and branch. Verify each event appears with its time, actor, ref, old and new commit, outcome and per-rule details, and that the organization view lists the same events across repositories.

**Acceptance Scenarios**:

1. **Given** any push or merge evaluated against a ruleset, **When** the evaluation completes, **Then** a record exists with time, actor, ref, old and new commit, ruleset, outcome (*pass*, *fail*, *bypassed*, *evaluate-fail*) and per-rule details.
2. **Given** a failing push-protection rule, **When** an anonymous reader of a public repository opens Rule Insights, **Then** they see the file, line, finding type and a masked match, but not the full secret.
3. **Given** a user with read access to a repository, **When** they open its Rule Insights and bypass requests, **Then** they see the requests with status and decision.
4. **Given** an organization member, **When** they open the organization Rule Insights view, **Then** they can filter events across repositories by ruleset, actor, outcome and branch.

---

### User Story 7 - Require an external check on pushes and pull requests (Priority: P3)

A repository admin adds an external check (a name, an HTTP endpoint and a shared secret) that runs on pushes to targeted branches and on pull request updates. The admin can test the connection before saving, and the check's result appears as a commit status that can be required by any ruleset of the repository.

**Why this priority**: Brightwater's policy gate and Ostara's policy cluster must run on their own network and be required checks. Self-service configuration removes the dependency on the instance operator. It is third in priority because the organization rules and push protection already deliver most of the value without it.

**Independent Test**: Add an external check pointing to a test service on the internal network. Use Test connection and verify the response status and first 4 KB of the body are shown. Select the check as a required status in a ruleset, open a pull request, and verify the check runs on the pull request head and the result appears as a status. Then make the test service return a non-2xx response and verify the status is failure with the first 1 KB of the response shown.

**Acceptance Scenarios**:

1. **Given** a repository admin who adds an external check with name `policy-gate` and an internal URL, **When** they choose Test connection, **Then** the system sends a sample request and shows the response status and the first 4 KB of the response body.
2. **Given** an external check, **When** a push or pull request update reaches a targeted ref, **Then** the check runs and its result is recorded as a commit status named `ruleset/policy-gate`.
3. **Given** a check service that returns a non-2xx status, **When** the check runs, **Then** the status is failure and the first 1 KB of the response is shown in the pull request checks panel and in Rule Insights.
4. **Given** a check service that returns a body that cannot be parsed, **When** the check runs, **Then** the status is failure, with the same detail display.
5. **Given** a check service that redirects, **When** the check runs, **Then** the system follows up to 5 redirects.
6. **Given** a check that the service does not answer within 10 seconds, **When** the check runs, **Then** it is retried up to 3 times with backoff, then recorded as failure.

---

### Edge Cases

- A bypass actor force-pushes to a branch protected by *Block force pushes*: the bypass applies and the force push is accepted and recorded as bypassed.
- A push contains a secret in one commit and a valid signature in another: the push is rejected, the finding names the offending commit, and the rejection is still recorded in Rule Insights.
- A push adds a secret to a file larger than 1 MB or to a binary file: the file is not scanned, and this limit is documented in the feature's user-facing help.
- A secret already in history before the ruleset was created: it is not scanned and does not block pushes; only new commits are evaluated.
- A branch is pushed for the first time (new ref): only commits not reachable from any existing ref are evaluated.
- A ruleset is deleted or its enforcement set to Disabled while a bypass request is pending or approved: the request is closed and grants no bypass from that point.
- A ruleset is changed after an approval: an approved request still applies to the same branch for its 24-hour window, because the approval records the branch, not the rule text.
- A reviewer's team membership changes after a request is decided: the decision stands; the team is evaluated at decision time.
- A check service is unreachable: the check is recorded as failure after retries, and the branch remains blocked if the check is required.
- A repository owned by a user (not an organization) has no bypass reviewer teams: bypass reviewers for its repository rulesets are its repository admins.
- A contributor who has a bypass request pending for one ruleset and branch pushes to the same branch under another ruleset that also blocks them: the request covers only the ruleset named in it; the other ruleset still blocks.
- The organization has more than 75 rulesets: creating another is rejected with a message stating the limit.

## Requirements *(mandatory)*

<!--
  ACTION REQUIRED: The content in this section represents placeholders.
  Fill them out with the right functional requirements.
-->

### Functional Requirements

**Rulesets and targeting**

- **FR-001**: Organization owners MUST be able to create, edit, and delete organization rulesets. Repository admins MUST be able to create, edit, and delete repository rulesets for their repository.
- **FR-002**: Each ruleset MUST have a name, an enforcement mode (Active, Evaluate, or Disabled), targets, rules, and a bypass list.
- **FR-003**: Organization rulesets MUST target repositories by name pattern with include and exclude lists. All rulesets MUST target refs by branch or tag pattern, including the default branch and all refs.
- **FR-004**: A repository ruleset MUST apply only to its repository and MUST NOT remove, relax or switch off any rule of an organization ruleset that applies to that repository.
- **FR-005**: Repository admins MUST be able to view the organization rulesets that apply to their repository, read-only. Only organization owners MUST be able to grant a repository an Evaluate override for an inherited Active ruleset; the override is shown on the ruleset as *Evaluate (set by organization owner)*.
- **FR-006**: All Active rulesets that target a ref MUST apply together with the repository's existing branch protection. A push MUST satisfy every one of them.
- **FR-007**: In Evaluate mode, results MUST be recorded in Rule Insights and MUST NOT block a push or merge.
- **FR-008**: New organization rulesets MUST default to Evaluate mode.
- **FR-009**: The number of rulesets per owner MUST be limited, with a default of 75, configurable by the instance operator.

**Rules**

- **FR-010**: Rules MUST include *Restrict deletions*, *Block force pushes*, and *Restrict creations*, where creations of matching refs are allowed only for bypass actors.
- **FR-011**: *Require a pull request* MUST allow matching branches to change only through a merged pull request with at least N approvals (N configurable per rule, default 1). Direct pushes to those branches MUST be rejected.
- **FR-012**: *Require status checks* MUST require each named commit status and external check (FR-024) to be `success` on the head commit before a merge is allowed.
- **FR-013**: *Require verified signatures* MUST require every new commit to carry a GPG or SSH signature that verifies against a signing key registered on this instance or against the instance signing key. Matching MUST be by signing key, not by the commit's author or committer email address. Commits that fail this check MUST be rejected with the commit and the reason.
- **FR-014**: *Push protection* MUST scan the added lines of each new commit against the built-in secret patterns and against custom patterns defined on the ruleset. The built-in patterns MUST cover cloud provider keys, Gitea, GitHub and GitLab tokens, npm and PyPI tokens, private key blocks, and Slack and Stripe keys. Any match MUST reject the push before the ref moves.
- **FR-015**: Files larger than 1 MB and binary files MUST NOT be scanned by push protection.
- **FR-016**: Instance operators MUST be able to disable the built-in secret patterns, leaving only custom patterns active.

**Bypass**

- **FR-017**: Bypass list entries MUST be able to be: a user; a team (organization rulesets only); the repository Admin role; a deploy key or deploy token of the repository; and *Gitea Actions*, which matches pushes made with the automatic token of a workflow running in the same repository.
- **FR-018**: A push or merge by a bypass actor MUST skip every rule of that ruleset only, and MUST be recorded in Rule Insights as *bypassed*.
- **FR-019**: A contributor whose push was rejected by a ruleset that has bypass reviewers MUST be able to submit a bypass request for that ruleset and branch, with a reason, from the web interface, the API, or a push option.
- **FR-020**: Bypass reviewers MUST be notified in the product and by email. The notification MUST include the repository, branch, the rule that blocked the push, the finding, and the reason.
- **FR-021**: Any member of a bypass reviewer team MUST be able to approve or deny a request. The first decision MUST be final. A requester MUST NOT be able to decide their own request.
- **FR-022**: An approved request MUST let the requester push to that branch for 24 hours, skipping the rules of the ruleset named in the request. The approval MUST NOT be tied to particular commits.
- **FR-023**: Requests not decided within 7 days MUST expire and grant nothing. Denied, expired, and closed requests MUST grant nothing.

**External checks**

- **FR-024**: Repository admins MUST be able to add, remove, and list external checks for their repository, each with a name, an HTTP(S) URL, and a shared secret. The shared secret MUST NOT be readable after it is saved.
- **FR-025**: On every push to a targeted ref and on every pull request head update, the system MUST send the check request and record the result as a commit status named `ruleset/<name>`.
- **FR-026**: Test connection MUST send a sample request and show the response status and the first 4 KB of the response body.
- **FR-027**: A check response with a non-2xx status, or a body that cannot be parsed, MUST be recorded as failure, and the first 1 KB of the response MUST be shown as the status details.
- **FR-028**: Check URLs MUST be able to reach internal hostnames and addresses. Requests MUST follow up to 5 redirects and time out after 10 seconds by default; a timed-out request MUST be retried up to 3 times with backoff before it is recorded as failure.
- **FR-029**: Each check request MUST be signed with the check's shared secret so the receiving service can verify its origin.

**Rule Insights**

- **FR-030**: Every evaluation of a push or merge against a ruleset MUST be recorded with time, actor, ref, old and new commit, ruleset, outcome (*pass*, *fail*, *bypassed*, *evaluate-fail*), and per-rule details including the failing commit, the failing check, and push-protection findings with file, line, type and masked match.
- **FR-031**: Rule Insights MUST be available per repository and as an organization-wide view, and MUST be filterable by ruleset, actor, outcome, and branch.
- **FR-032**: Bypass requests MUST be listed in Rule Insights with their status and decision.
- **FR-033**: Evaluation records MUST be kept for a period configurable by the instance operator, with a default of 180 days.

**Blocked pushes and secrets**

- **FR-034**: A push rejected by push protection MUST show, in the git output, the ruleset and rule, the file and line, and a link to the blocked-push page for that push.
- **FR-035**: The blocked-push page MUST show the credential type, file, line, and commit. The detected value MUST be shown only in masked form, and the full secret MUST NOT be displayed to any user, including the contributor and repository admins.
- **FR-036**: The blocked-push page, the bypass request, and Rule Insights MUST show the same finding for the same evaluation.

**Permissions and audit**

- **FR-037**: Organization rulesets MUST be manageable only by organization owners. Repository rulesets and external checks MUST be manageable only by repository admins.
- **FR-038**: Rulesets that apply to a repository, its Rule Insights, and its bypass requests MUST be viewable by anyone with read access to the repository, including anonymous visitors of public repositories.
- **FR-039**: Organization Rule Insights MUST be viewable by organization members.
- **FR-040**: Submitting a bypass request MUST be limited to the user whose push was rejected. Approving or denying a request MUST be limited to members of the ruleset's bypass reviewer teams.
- **FR-041**: When audit logging is enabled, the system MUST record: ruleset created, updated and deleted; bypass request approved or denied; external check added or removed.

**Rollout**

- **FR-042**: The feature MUST have no effect on any repository until someone creates a ruleset. The instance operator MUST be able to turn the feature off entirely.

### Key Entities *(include if feature involves data)*

- **Ruleset**: A named set of rules with an enforcement mode, owned by an organization (organization ruleset) or by a single repository (repository ruleset). Has creator and last-updated information.
- **Ruleset Target**: A repository include or exclude pattern (organization rulesets only), or a branch or tag include or exclude pattern, attached to a ruleset.
- **Rule**: One configured rule of a ruleset, with its type and parameters (for example, the number of required approvals or the list of custom secret patterns).
- **Bypass Entry**: One entry in a ruleset's bypass list: a user, a team, the repository Admin role, a deploy key or deploy token, or Gitea Actions.
- **Bypass Reviewer Team**: A team whose members may approve or deny bypass requests for a ruleset.
- **Bypass Request**: A contributor's request for a one-off exception to a ruleset on a branch, with reason, status, decision, decider and expiry.
- **Rule Evaluation**: The recorded result of evaluating one push or merge against one ruleset: actor, ref, old and new commit, outcome and per-rule details including findings.
- **External Check**: A repository's named check, with its endpoint, shared secret and timeout, and its latest result per commit.

## Success Criteria *(mandatory)*

<!--
  ACTION REQUIRED: Define measurable success criteria.
  These must be technology-agnostic and measurable.
-->

### Measurable Outcomes

- **SC-001**: An organization owner applies one ruleset to 300 or more repositories with a single change, and every targeted repository shows the ruleset as inherited without further per-repository edits.
- **SC-002**: In a test set of pushes that add each built-in secret category, 100% of them are rejected before the branch moves, and 0 pushes without a secret are rejected by push protection.
- **SC-003**: In a test set of commits signed with a registered key whose email differs from the commit's author email, 100% pass the signature rule.
- **SC-004**: A contributor whose push is blocked by push protection can identify the ruleset, rule, file, line and credential type from the rejection output alone, without contacting an administrator.
- **SC-005**: 100% of evaluations, bypasses and approved bypass requests appear in Rule Insights, and the Rule Insights view for a repository shows each one within 10 seconds of the push completing.
- **SC-006**: A release workflow that pushes a version bump and a tag to a protected branch completes without opening a pull request in 100% of test runs, and each such push is recorded as bypassed by Gitea Actions.
- **SC-007**: An approved bypass request allows the contributor's rebased push to the same branch within 24 hours in 100% of test runs, and is refused for any other branch and after 24 hours.
- **SC-008**: Across the first 90 days after release, 60% of organizations with more than 50 repositories have at least one Active ruleset, and more than 80% of push-protection blocks are resolved without a bypass.

## Assumptions

<!--
  ACTION REQUIRED: The content in this section represents placeholders.
  Fill them out with the right assumptions based on reasonable defaults
  chosen when the feature description did not specify certain details.
-->

**Decisions taken where the product document left a question open or conflicting (no clarification was available):**

- **Repository override of inherited rulesets (conflict).** The PRD's §11 lets repository admins switch an inherited ruleset to Evaluate for their repository, which conflicts with G2 and with the Ostara requirement that team leads cannot opt out. Decision: only organization owners can grant that override per repository (FR-005), and it is recorded and shown on the ruleset.
- **Secret values are never shown in full (conflict).** Flow B and FR-17 would show the detected value and matched text in the blocked-push page and in Rule Insights, which anonymous visitors of public repositories can read. Decision: all surfaces show a masked match only (FR-035), so a secret blocked by push protection is not leaked by the protection itself.
- **Bypass via Gitea Actions is limited to same-repository workflows.** Fork pull request workflows do not get the automatic-token bypass, so a contributor cannot use a fork workflow to push through a rule.
- **Requesters cannot decide their own request** (FR-021); they can still decide other requests if they are reviewers.
- **Organization Insights CSV export is out of scope for 1.27** (PRD open question 1); the organization view is filterable on screen only.
- **No "convert branch protection to ruleset" button at GA** (PRD open question 2); the API and documentation cover migration, consistent with the non-goal of replacing branch protection.
- **Built-in secret patterns cover the categories listed in FR-014**, shipping the most common patterns from those categories. The full catalog from the beta is not required for 1.27 (PRD open question 3). The operator can disable them (FR-016).
- **Evaluate-mode results are shown only in Rule Insights in 1.27**, not as a neutral commit status on pull requests (PRD open question 4), to avoid adding noise to pull requests before the mode is used.
- **Check timeouts count as failure** after retries (FR-028), so a required external check that is down blocks merges rather than being skipped.
- **Repository rulesets on user-owned repositories** use the repository's admins (the owner) as bypass reviewers, because user accounts have no teams.
- **Team membership and the bypass list are evaluated at decision or push time**, not frozen at ruleset creation.
- **Existing branch protection stays in place and unchanged.** A push must satisfy both it and the rulesets (FR-006). No migration of existing branch protection is included.
- **Scope of scanning** is new commits only. History is not scanned (PRD non-goal), and push protection does not evaluate files over 1 MB or binary files (FR-015).
- **Feature is inert until a ruleset is created**; upgrading an instance changes nothing for existing repositories (FR-042).
- **Retention and limits** use the PRD defaults (180 days for evaluation records, 75 rulesets per owner, 10-second check timeout), all configurable by the instance operator.
- **Notifications** reuse the existing mailer and in-product notification mechanisms; reviewer emails use one new template for bypass requests.
- **Merge and pull-request evaluation** apply to the same rules as pushes; merge ordering and commit message or file-size rules are out of scope (PRD non-goals; file-size rules are 1.28).
- **Design partners** (Ostara, Brightwater, Kestrel, Lumen) are the reference users for acceptance; beta on gitea.com staging from 2027-02-22 is outside this specification.
- **Dependencies:** existing commit statuses, notifications, audit logging, deploy keys and deploy tokens, teams, and signing-key management are used as they exist today.

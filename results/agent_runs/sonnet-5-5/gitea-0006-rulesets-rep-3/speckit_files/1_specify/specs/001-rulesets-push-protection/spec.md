# Feature Specification: Rulesets & Push Protection

**Feature Branch**: `001-rulesets-push-protection`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Gitea Rulesets & Push Protection — organization-wide rules for branches and tags, with delegated bypass and secret blocking" (full product requirements document supplied with the request; target release 1.27)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Organization owner sets one policy for many repositories (Priority: P1)

An organization owner defines a ruleset once, targeting many repositories (by name patterns with include/exclude) and refs (branch and tag patterns, including the default branch and "all"). It carries rules (require pull request with N approvals, require status checks, require verified signatures, push protection, block force pushes, restrict deletions, restrict creations), a bypass list, bypass reviewers and an enforcement mode. It appears as *inherited* in every targeted repository. Repository admins cannot weaken or switch it off, but can add their own repository rulesets on top. Rulesets apply in addition to existing branch protection; a push must satisfy both.

**Why this priority**: This is the core value (G1, G2): ends per-repository drift and gives platform teams an enforceable floor.

**Independent Test**: Create an organization ruleset targeting `*` excluding `sandbox-*` on the default branch and `release/*`; verify a direct push to a targeted branch in a targeted repository is rejected, the same push in a `sandbox-*` repository is accepted, and a repository admin cannot edit, disable or relax the inherited ruleset.

**Acceptance Scenarios**:

1. **Given** an Active organization ruleset requiring a pull request on the default branch, **When** a contributor pushes directly to that branch of a targeted repository, **Then** the push is rejected and the message names the ruleset and rule.
2. **Given** the same ruleset, **When** the push goes to a repository matched by an exclude pattern, **Then** the push is accepted.
3. **Given** an organization ruleset and a stricter repository ruleset on the same branch, **When** a push is made, **Then** it must satisfy both and the existing branch protection.
4. **Given** an inherited organization ruleset, **When** a repository admin views it, **Then** it is read-only and shows its targets, rules and enforcement.
5. **Given** a ruleset in **Evaluate**, **When** a push violates it, **Then** the push is accepted and the violation is recorded in Rule Insights as *evaluate-fail*.
6. **Given** a ruleset in **Disabled**, **When** any push is made, **Then** it has no effect and nothing is recorded.
7. **Given** a new organization ruleset, **When** it is created, **Then** enforcement defaults to **Evaluate**.

---

### User Story 2 - Pushes that add credentials are blocked (Priority: P1)

When a ruleset has push protection, every added line in every new commit of a push is scanned against built-in secret patterns (cloud provider keys, Gitea/GitHub/GitLab tokens, npm and PyPI tokens, private key blocks, Slack and Stripe keys) and the ruleset's custom patterns. A match rejects the push before the ref moves. The git output names the ruleset, rule, file and line and links to a blocked-push page that shows the finding to the contributor.

**Why this priority**: G4; top-ten request and recurring support tickets.

**Independent Test**: Push a commit adding a fake AWS secret key to a targeted branch; verify rejection, the message content, the blocked-push page content for the pusher, and that the ref did not move.

**Acceptance Scenarios**:

1. **Given** push protection on a targeted branch, **When** a commit adds a recognized secret, **Then** the push is rejected with ruleset, rule, file, line and a blocked-push link.
2. **Given** the blocked-push page, **When** the pusher opens it, **Then** they see the secret type, the detected value, file, line and commit, and a **Request bypass** action.
3. **Given** a secret that exists only in an already-existing commit (not added by this push), **When** a push is made, **Then** it is not flagged (only new pushes are evaluated).
4. **Given** a custom pattern on the ruleset, **When** an added line matches it, **Then** the push is rejected like a built-in match.
5. **Given** a commit that removes a secret line (removed lines only), **When** pushed, **Then** it is accepted.
6. **Given** a new branch pushed to a targeted ref, **When** it contains commits not reachable from any existing ref, **Then** those commits are scanned.

---

### User Story 3 - Verified signatures recognized by key, not by email (Priority: P2)

With *Require verified signatures*, every new commit must carry a GPG or SSH signature that verifies against a signing key registered on the instance (any account) or the instance signing key. The commit's author/committer email is irrelevant to whether the rule passes. Rule Insights records, per commit, that it was verified, the account owning the signing key, and the commit's author and committer, so auditors can see who signed and whether that matches who is named on the commit.

**Why this priority**: G3; removes 41% false blocks seen by the design partner and supports audit needs.

**Independent Test**: Push a commit signed with a registered key but with a git email unknown to the instance; verify acceptance, and verify an unsigned commit and a commit signed with an unregistered key are rejected.

**Acceptance Scenarios**:

1. **Given** the rule is active, **When** a commit is signed with a registered key but its email matches no account email, **Then** it passes.
2. **Given** an unsigned commit or a signature from an unregistered/unverifiable key, **When** pushed, **Then** the push is rejected naming the failing commit.
3. **Given** a commit made by the web editor or a pull-request merge and signed with the instance key, **When** evaluated, **Then** it passes.
4. **Given** a passing commit where the key owner differs from the commit's author and committer, **When** viewed in Rule Insights, **Then** the mismatch is visible so it can be audited.

---

### User Story 4 - Delegated bypass: bypass list and bypass requests (Priority: P2)

Each ruleset has a bypass list (users, teams in organization rulesets, the repository Admin role, deploy keys of the repository, and **Gitea Actions**). Pushes and merges by a bypass actor skip that ruleset's rules and are recorded as bypassed. A blocked contributor can instead submit a bypass request (from the blocked-push page, the API, or the `ruleset.bypass-reason` push option). Members of the ruleset's bypass reviewer teams are notified in Gitea and by email and approve or deny; the first decision wins. An approved request lets the requester push to that branch for 24 hours without redoing commits; undecided requests expire after 7 days.

**Why this priority**: Makes strict rules livable (G3, G5) and keeps release automation working (G6).

**Independent Test**: Trigger a rejection, submit a request, approve it as a reviewer, rebase and push again within 24 hours and confirm acceptance and an Insights entry "bypassed (request #N)"; confirm denial, expiry at 7 days and expiry of the grant after 24 hours.

**Acceptance Scenarios**:

1. **Given** a rejected push on a ruleset with bypass reviewers, **When** the contributor submits a request with a reason, **Then** reviewers get an in-app notification and an email with repository, branch, blocking rule, finding (masked) and reason.
2. **Given** a pending request, **When** one reviewer approves, **Then** later decisions by others are refused and the requester is told "Approved — push again within 24 hours".
3. **Given** an approved request, **When** the requester amends or rebases the branch and pushes within 24 hours, **Then** the push is accepted for the rules that blocked the original push, and Insights records *bypassed (request #N)*.
4. **Given** an approved request older than 24 hours, **When** the requester pushes, **Then** the rules apply again.
5. **Given** a request undecided for 7 days, **Then** it is marked expired and cannot be approved.
6. **Given** a ruleset without bypass reviewers, **Then** no request can be submitted for it.
7. **Given** a workflow using the automatic token pushes a version-bump commit or tag to a protected ref, **When** Gitea Actions is on the bypass list, **Then** it is accepted and Insights shows *bypassed by Gitea Actions*.
8. **Given** the requester is also a member of a reviewer team, **When** they try to decide their own request, **Then** it is refused.

---

### User Story 5 - Rule Insights shows every evaluation and exception (Priority: P2)

Every evaluation of a push or merge against a ruleset is recorded (time, actor, ref, old and new commit, ruleset, outcome *pass/fail/bypassed/evaluate-fail*, and per-rule details). Insights is a tab per repository and an organization-wide view, filterable by ruleset, actor, outcome and branch. Bypass requests, with status and decision, are listed too.

**Why this priority**: G5; required by auditors and for safely rolling out Evaluate mode.

**Independent Test**: Perform a passing, failing, bypassed and evaluate-fail push; verify each appears with correct outcome and details, filters work, and visibility rules hold for each persona.

**Acceptance Scenarios**:

1. **Given** evaluations of each outcome, **When** a reader opens repository Insights, **Then** all are listed and filterable by ruleset, actor, outcome and branch.
2. **Given** a push-protection finding, **When** viewed in Insights, **Then** it shows type, file, line and commit with the matched text masked (see FR-021).
3. **Given** an organization member, **When** they open organization Insights, **Then** they see only evaluations of repositories they can read.
4. **Given** bypass requests, **Then** each shows requester, reason, status, decider and decision time.

---

### User Story 6 - Repository admin adds a self-service external check (Priority: P3)

A repository admin registers an external check (name, URL, shared secret), runs **Test connection** to see the response status and first 4 KB of the body, and then selects it under *Require status checks* in rulesets of that repository (and in organization rulesets for owners). On every push to a targeted ref and every pull request head update, Gitea calls the service with a signed request and records the result as the commit status `ruleset/<name>`. Non-2xx or unparseable responses yield `failure` with the first 1 KB of the response as details.

**Why this priority**: Needed by two design partners but depends on the ruleset core.

**Independent Test**: Register a check against a test service; run Test connection; open a pull request and confirm the status appears and gates merge on `success`; return an error and confirm `failure` with details.

**Acceptance Scenarios**:

1. **Given** a registered check selected as required, **When** a pull request head updates, **Then** the signed request is sent and the status `ruleset/<name>` is recorded.
2. **Given** the service answers `pending`, **Then** the pull request cannot be merged until `success`.
3. **Given** a 500 response or invalid body, **Then** the status is `failure` with up to 1 KB of the response as details, also visible in Insights.
4. **Given** a transient failure, **Then** the request is retried up to 3 times with backoff before `failure`.
5. **Given** the service redirects (up to 5 times), **Then** redirects are followed; more than 5 is a failure.
6. **Given** a non-admin, **Then** they cannot create, view the secret of, or test checks.

---

### Edge Cases

- A push updates several refs at once: each ref is evaluated independently; one failing ref rejects only that ref's update as with branch protection.
- Overlapping rulesets with different enforcement: each is evaluated independently; only Active failures block.
- A ref matches both an include and an exclude pattern: exclude wins.
- Branch and tag patterns are distinct: a ruleset targets branches, tags or both explicitly.
- Files over 1 MB and binary files are not scanned; Insights marks the commit as "partially scanned" so the gap is visible.
- Push contains a secret that was approved for a different branch or by a request that expired: rejected.
- Approved exception exists but the new push adds a different secret or violates a different rule: still rejected.
- Requester loses write access or leaves the organization after approval: the grant no longer applies.
- A ruleset or target repository is deleted/renamed/transferred out of the organization while requests or evaluations exist: requests become invalid; history remains viewable with the original names.
- Instance operator sets the feature off: no ruleset is evaluated or editable; data is preserved.
- The evaluator itself fails (internal error): pushes to refs covered by Active rulesets are rejected with a clear "could not evaluate" message rather than silently allowed.
- The per-owner ruleset limit is reached: creation is refused with an explanation.
- Force-push or deletion of a ref covered by *Block force pushes* / *Restrict deletions* by a non-bypass actor: rejected.
- An external check URL redirects to or resolves to a disallowed internal address: the request is blocked and the check fails with that reason.
- Web editor, contents API and pull-request merges are evaluated like pushes; merge via pull request satisfies *Require a pull request* only if approvals and required checks are met.

## Requirements *(mandatory)*

### Functional Requirements

**Rulesets and targeting**

- **FR-001**: Organization owners MUST be able to create, edit and delete organization rulesets; repository admins MUST be able to create, edit and delete repository rulesets for their repository. Each ruleset has a name, enforcement (Active, Evaluate, Disabled), targets, rules and a bypass list.
- **FR-002**: Organization rulesets MUST target repositories by name patterns with include and exclude lists; all rulesets MUST target branches and/or tags by patterns (exact names, wildcards such as `release/*`, the default branch, and all refs). Exclusion takes precedence over inclusion.
- **FR-003**: All Active rulesets targeting a ref MUST apply together with existing branch protection; a push MUST satisfy every one. Evaluate-mode rulesets record results but never block.
- **FR-004**: Nothing configured in a repository MUST be able to weaken, disable, change the enforcement of, or exclude the repository from an organization ruleset; repository rulesets only add rules.
- **FR-005**: New organization rulesets MUST default to Evaluate. Repository rulesets default to Evaluate as well for consistency.
- **FR-006**: Readers, contributors and admins MUST see inherited organization rulesets that apply to a repository, marked as inherited.
- **FR-007**: Management of rulesets, checks, bypass requests and Insights MUST also be available through the public REST API with the same permissions as the web UI.

**Rules**

- **FR-008**: *Restrict deletions*, *Block force pushes* and *Restrict creations* (only bypass actors may create matching refs) MUST be supported for branches and tags.
- **FR-009**: *Require a pull request* MUST reject direct pushes to matching branches; the branch changes only via merge of a pull request with at least N approvals.
- **FR-010**: *Require status checks* MUST block merging a pull request unless every named commit status (from Actions or the commit-status API) and every selected external check is `success` on the head commit. It gates merges; direct pushes are governed by the pull-request rule.
- **FR-011**: *Require verified signatures* MUST require every new commit to carry a GPG or SSH signature verifying against a signing key registered on the instance (non-revoked, non-expired) or the instance signing key. Matching MUST be by key, not by the commit's email.
- **FR-012**: For commits passing FR-011, the evaluation record MUST include the account owning the signing key plus the commit's author and committer, and flag when the key owner matches neither.
- **FR-013**: *Push protection* MUST scan added lines of every new commit (files up to 1 MB; binary files skipped, with the gap recorded) against built-in secret patterns (when enabled by the operator) and the ruleset's custom patterns, and reject the push on any match before refs move.
- **FR-014**: The rejection message MUST name the ruleset and rule, and for push protection the file, line and a link to the blocked-push page.

**Bypass**

- **FR-015**: Bypass actors MAY be users, teams (organization rulesets), the repository Admin role, deploy keys of the repository, and Gitea Actions. Pushes and merges by a bypass actor MUST skip all rules of that ruleset and be recorded as bypassed.
- **FR-016**: The Gitea Actions bypass MUST apply only to pushes made with a workflow's automatic token, MUST NOT apply to runs triggered from fork pull requests, and the Insights record MUST identify the workflow run and the user who triggered it.
- **FR-017**: A user whose push was rejected by a ruleset with bypass reviewers MUST be able to submit one bypass request for that ruleset and branch with a reason, via the blocked-push page, API or the `ruleset.bypass-reason` push option.
- **FR-018**: Bypass reviewers MUST be notified in Gitea and by email with repository, branch, blocking rule, masked finding and reason. Any reviewer-team member except the requester can approve or deny, optionally with a comment; the first decision is final.
- **FR-019**: An approved request MUST allow the requester to push to that branch for 24 hours from approval, without being tied to specific commits (rebase/amend allowed). The exemption covers only the rules that rejected the original push and, for push protection, only the secrets originally detected; other rules and other findings are still enforced.
- **FR-020**: Requests undecided after 7 days MUST expire. Grants end when expired, when the requester loses write access, or when the ruleset is deleted or disabled.

**Visibility of sensitive data**

- **FR-021**: Detected secret values MUST be shown in full only to the pusher on the blocked-push page and to repository admins and bypass reviewers of that request. Everywhere else (Insights, API listings, emails, notifications, logs, audit records, metrics) values MUST be masked so the credential cannot be reconstructed, including for anonymous readers of public repositories.
- **FR-022**: Organization Insights MUST list only evaluations and requests of repositories the viewer can read. Email addresses MUST NOT be shown to readers lacking permission to see them.

**External checks**

- **FR-023**: Repository admins MUST be able to add and remove external checks (name, URL, shared secret). The secret is write-only and never displayed after saving.
- **FR-024**: On every push to a targeted ref and every pull request head update, Gitea MUST send the check request (repository, ref, before, after, pull request, pusher) signed with the shared secret and record the result (`success`, `failure`, `pending`, with description and link) as commit status `ruleset/<name>`.
- **FR-025**: **Test connection** MUST send a sample request and show the response status and first 4 KB of the body to repository admins only.
- **FR-026**: A non-2xx status, unparseable body, timeout (10 s default) or exhausted retries (3 with backoff) MUST yield `failure` with the first 1 KB of the response as details in the pull request checks panel and in Insights.
- **FR-027**: External check requests MUST use the instance's standard outbound HTTP settings including proxy, follow at most 5 redirects, and re-validate the destination on every redirect. Destinations MUST be subject to the instance's outbound host allow-list policy (same mechanism as webhooks), so internal hostnames work once the operator has allowed the customer's internal network range or domain, not per check.

**Rule Insights**

- **FR-028**: Every evaluation of a push or merge against a ruleset (including bypassed and Evaluate-mode ones) MUST be recorded with time, actor, ref, old and new commit, ruleset, outcome (*pass*, *fail*, *bypassed*, *evaluate-fail*) and per-rule details (failing commit, failing check, findings with file, line, type, masked match).
- **FR-029**: Insights MUST be available per repository and for the organization, filterable by ruleset, actor, outcome and branch; bypass requests are listed with status and decision.
- **FR-030**: Evaluate-mode results appear only in Insights, not on pull requests.

**Administration and operations**

- **FR-031**: Operators MUST be able to turn the feature on/off, enable/disable built-in secret patterns, set the external check timeout, set Insights retention (default 180 days, including an option to keep indefinitely) and the maximum number of rulesets per owner (default 75, counted per organization for organization rulesets and per repository for repository rulesets).
- **FR-032**: Default retention MUST NOT purge records of bypassed evaluations and of bypass requests and decisions; those are kept until an operator explicitly sets a bounded retention for them.
- **FR-033**: When auditing is enabled, ruleset created/updated/deleted, bypass request submitted/approved/denied/expired and external check added/removed MUST be audited.
- **FR-034**: Counters MUST be exposed for evaluations by outcome, push-protection blocks by secret type, bypass requests by status, median time to decision, and external check latency and failure rate.
- **FR-035**: After upgrade, nothing changes for any repository until a ruleset is created.

### Key Entities

- **Ruleset**: named policy owned by an organization or a repository; has enforcement mode, targets, rules, bypass list and bypass reviewers.
- **Target**: repository include/exclude patterns (organization rulesets) and ref include/exclude patterns for branches or tags.
- **Rule**: a typed requirement with parameters (e.g., approval count, required checks, custom secret patterns).
- **Bypass actor**: user, team, repository Admin role, deploy key or Gitea Actions entry on a ruleset.
- **Bypass reviewer**: team empowered to decide bypass requests for a ruleset.
- **Bypass request**: requester, ruleset, branch, reason, masked finding, status (pending, approved, denied, expired), decider, comment, times, 24-hour grant.
- **Evaluation**: immutable record of one ruleset evaluation with outcome and per-rule details.
- **Finding**: detected secret with type, file, line, commit and value (full only for authorized viewers).
- **External check**: repository-level named remote check with URL, secret, timeout; produces commit statuses.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An organization owner can define one ruleset and have it enforced across 300+ repositories without per-repository action; targeted repositories show it within 1 minute of activation.
- **SC-002**: 0% of repositories can disable or weaken an organization ruleset from inside the repository.
- **SC-003**: 100% of pushes adding a secret matching a built-in or custom pattern to a targeted branch are rejected before the ref changes.
- **SC-004**: Zero signature-rule rejections caused solely by a mismatch between commit email and registered email when the commit is signed with a registered key.
- **SC-005**: A contributor can go from a blocked push to a submitted bypass request in under 2 minutes, and an approved contributor's rebased push is accepted without redoing work.
- **SC-006**: Every evaluation, bypass and approved/denied request is retrievable in Rule Insights; 100% of bypasses are attributable to a bypass actor or a request number.
- **SC-007**: Release workflows on the bypass list push version bumps and tags with no manual intervention.
- **SC-008**: Evaluation adds no more than 1 second to a typical push (up to 50 commits) when no external system is involved.
- **SC-009**: 60% of organizations with more than 50 repositories have at least one Active ruleset 90 days after general availability; more than 80% of push-protection blocks are resolved without a bypass.
- **SC-010**: No detected secret value is retrievable by users other than the pusher, repository admins and bypass reviewers of the request.

## Assumptions

Decisions made without stakeholder input, including where the PRD conflicts with its own goals:

- **Repository-level Evaluate switch removed.** The PRD lets repository admins switch an inherited ruleset to Evaluate, which contradicts goal G2 and the partner requirement that team leads cannot quietly opt out. G2 wins; only organization owners change organization ruleset enforcement.
- **Bypass approval is narrower than the PRD's "rules are skipped".** A grant covers only the rules (and, for secrets, the specific detected values) that blocked the original push, so one approval for a test fixture cannot unlock unsigned commits or unrelated secrets. It remains valid across rebase/amend for 24 hours.
- **Secret values are masked outside the blocked-push page.** The PRD shows matched text in Insights, which are readable by anonymous visitors of public repositories; masking applies there and in emails, notifications and the API.
- **Requesters cannot approve their own requests.**
- **Organization Insights are filtered by repository read access** rather than visible to all org members.
- **External check destinations follow the instance outbound allow-list** rather than allowing any internal address automatically, to prevent repository admins from probing internal services. The operator allow-lists the customer network once; this is the only operator step.
- **Gitea Actions bypass excludes fork pull-request runs** and records the run and triggering user, because anyone able to edit workflows could otherwise bypass rules.
- **Retention.** Default 180 days applies to routine evaluations; bypass-related records are kept (auditor requirement from the aerospace partner) unless the operator chooses otherwise.
- **Evaluator failure fails closed** for refs covered by Active rulesets.
- **Open questions resolved**: no CSV export in 1.27 (1.28); no "convert branch protection" helper (non-goal; API approach documented); ship the 40 most common high-confidence built-in secret patterns (others can be added as custom patterns); Evaluate results appear only in Insights.
- Bypass reviewers for repository rulesets are teams of the owning organization with access to the repository, or the repository owner for personal repositories; team bypass actors exist only in organization rulesets.
- Deploy-key and Admin-role bypass entries in an organization ruleset apply per repository, as chosen explicitly by the owner.
- *Require status checks* gates pull request merges; a ref that does not require a pull request is not blocked for lacking statuses.
- Signing key validity (revoked/expired) uses the instance's existing key management; the rule does not require the key owner to be the commit author, but flags the mismatch (FR-012).
- Out of scope: migrating branch protection, scanning historical commits, custom hook scripts, merge ordering, commit message and file-size rules.
- Depends on existing key registration, commit status, notification, mailer, audit and Actions features.

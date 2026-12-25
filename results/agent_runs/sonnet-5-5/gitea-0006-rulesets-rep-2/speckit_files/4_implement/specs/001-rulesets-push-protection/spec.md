# Feature Specification: Rulesets & Push Protection

**Feature Branch**: `001-rulesets-push-protection`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Gitea Rulesets & Push Protection — organization-wide rules for branches and tags, with delegated bypass and secret blocking (PRD, target Gitea 1.27)"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Organization owner defines one policy for many repositories (Priority: P1)

An organization owner creates a ruleset that targets many repositories (by name patterns with include/exclude lists) and refs (branch or tag patterns such as `main`, `release/*`, `~DEFAULT_BRANCH`, `~ALL`). The ruleset carries rules (restrict deletions, block force pushes, restrict creations, require a pull request with N approvals, require status checks, require verified signatures, push protection), a bypass list, bypass reviewers and an enforcement mode (Active, Evaluate, Disabled). It appears as *inherited* in every targeted repository. Rulesets apply in addition to existing branch protection; a push must satisfy both.

**Why this priority**: This is the core value (G1, G2): removing per-repository drift. Everything else builds on the ruleset and its evaluation.

**Independent Test**: Create an organization ruleset targeting `*` excluding `sandbox-*` on the default branch, set it Active, and verify that a direct push to the default branch is rejected in a targeted repository and accepted in an excluded one.

**Acceptance Scenarios**:

1. **Given** an Active organization ruleset with *Require a pull request*, **When** a contributor pushes directly to a matching branch in a targeted repository, **Then** the push is rejected and the message names the ruleset and rule.
2. **Given** a ruleset that excludes `sandbox-*`, **When** a push is made to a matching branch in `sandbox-a`, **Then** the ruleset does not apply.
3. **Given** a repository with both branch protection and an Active ruleset on the same branch, **When** a push satisfies only one of them, **Then** it is rejected.
4. **Given** a new organization ruleset, **When** the owner saves it without changing enforcement, **Then** it is in **Evaluate** mode.
5. **Given** an Evaluate ruleset, **When** a push would violate it, **Then** the push is accepted and the violation is recorded as *evaluate-fail*.
6. **Given** an organization ruleset, **When** a repository admin tries to edit or delete it, or weaken it from within the repository, **Then** this is refused (except the Evaluate downgrade described in Story 7 and the assumptions).
7. **Given** a repository admin, **When** they create a repository ruleset, **Then** it applies only to that repository and only adds rules on top of organization rulesets.

---

### User Story 2 - Block pushes that add secrets (Priority: P1)

Pushes that add a recognized credential (cloud keys, Gitea/GitHub/GitLab tokens, npm/PyPI tokens, private key blocks, Slack/Stripe keys, plus ruleset-defined custom patterns) to a targeted ref are rejected before the ref moves. The rejection output names the ruleset and rule, file and line, and links to a blocked-push page showing the finding so the contributor knows what to rotate.

**Why this priority**: Directly addresses the top support-ticket theme and goal G4.

**Independent Test**: Push a commit adding a fake AWS secret key line to a targeted branch; verify rejection, the terminal message and the blocked-push page content.

**Acceptance Scenarios**:

1. **Given** push protection is on, **When** a commit adds `AWS_SECRET_ACCESS_KEY=…` to `deploy/env.sh`, **Then** the push is rejected and the output shows ruleset, rule, file, line and a blocked-push link.
2. **Given** a secret already exists in history but is not added by the new commits, **When** an unrelated commit is pushed, **Then** the push is accepted (only added lines in new commits are scanned).
3. **Given** a binary file or a file over 1 MB containing a secret-like string, **When** pushed, **Then** it is not scanned.
4. **Given** a custom pattern on the ruleset, **When** a commit adds a matching line, **Then** the push is rejected.
5. **Given** the finding was removed and the branch is pushed again, **When** no other findings exist, **Then** the push is accepted.

---

### User Story 3 - Request and grant a one-off bypass (Priority: P2)

A contributor blocked by a ruleset that has bypass reviewers submits a bypass request with a reason (web UI, API, or `git push -o ruleset.bypass-reason="…"`). Members of the reviewer teams are notified in Gitea and by email and can approve or deny (optional comment); the first decision wins. Approval lets the requester push to that branch for 24 hours, skipping that ruleset's rules, regardless of rebases or amended commits. Undecided requests expire after 7 days.

**Why this priority**: Makes strict rules livable (G3) and is a differentiator for open-source and regulated users.

**Independent Test**: Trigger a block, request a bypass, approve it as a reviewer, rebase and push again within 24 hours and confirm acceptance and an insight entry *bypassed (request #N)*.

**Acceptance Scenarios**:

1. **Given** a rejected push, **When** the contributor submits a reason, **Then** a pending request exists and all reviewer-team members are notified (Gitea and email) with repository, branch, rule, finding and reason.
2. **Given** a pending request, **When** one reviewer approves and another then tries to deny, **Then** the second action is refused because the first decision stands.
3. **Given** an approved request, **When** the requester rebases and pushes within 24 hours, **Then** the push is accepted and recorded as bypassed with the request number.
4. **Given** an approved request, **When** the requester pushes after 24 hours, **Then** the rules apply again.
5. **Given** an approval for branch A, **When** the requester pushes to branch B or violates a different ruleset, **Then** it is not bypassed.
6. **Given** a request not decided within 7 days, **Then** it shows as expired and cannot be approved.
7. **Given** a ruleset with no bypass reviewers, **When** a push is rejected, **Then** no request can be submitted.
8. **Given** a reviewer who is also the requester, **When** they try to approve their own request, **Then** it is refused.

---

### User Story 4 - Release automation keeps working (Priority: P2)

Gitea Actions workflows using the automatic token can push version bumps and tags to protected refs when **Gitea Actions** is on the ruleset's bypass list; Rule Insights shows *bypassed by Gitea Actions*. Other bypass actor types (user, team, repository Admin role, deploy key/token) work the same way.

**Why this priority**: Without it, adoption would break release workflows (G6).

**Independent Test**: With Gitea Actions on the bypass list, run a workflow pushing a commit to a PR-required branch; it succeeds. Remove the entry and it is rejected.

**Acceptance Scenarios**:

1. **Given** Gitea Actions on the bypass list, **When** a workflow with the automatic token pushes to the branch, **Then** the push is accepted and recorded as bypassed by Gitea Actions.
2. **Given** no such entry, **When** the same push happens, **Then** it is rejected like any other.
3. **Given** a team bypass actor, **When** a team member pushes, **Then** rules of that ruleset are skipped and recorded; non-members are not bypassed.
4. **Given** a bypass of ruleset X, **When** ruleset Y also targets the ref and does not list the actor, **Then** Y's rules still apply.

---

### User Story 5 - Verified signatures independent of git email (Priority: P2)

With *Require verified signatures*, every new commit must carry a GPG or SSH signature that verifies against any signing key registered on the instance or the instance signing key. Matching is by key, so a mismatch between the commit email and the key owner's email does not block. Insights records, per commit, the verification result with the commit's author and committer and the key owner (the account that registered the signing key), so auditors can see who signed.

**Why this priority**: Removes false blocks (G3) and supports audit needs.

**Independent Test**: Push a commit signed with a registered key but using an unrelated author email; accepted. Push an unsigned commit or one signed with an unregistered key; rejected.

**Acceptance Scenarios**:

1. **Given** a commit signed by a registered key with a different author email, **When** pushed, **Then** it satisfies the rule.
2. **Given** an unsigned commit among several new commits, **When** pushed, **Then** the push is rejected and the failing commit is identified.
3. **Given** a signature by a key not registered anywhere, **When** pushed, **Then** it is rejected.
4. **Given** a verified commit, **When** viewing its insight record, **Then** it shows author, committer and signing key owner.

---

### User Story 6 - Self-service external checks (Priority: P2)

A repository admin registers an external check (name, URL, shared secret). On every push to a targeted ref and on every pull request head update, Gitea sends a signed check request and records the result as commit status `ruleset/<name>`. Admins can **Test connection** and see response status and the first 4 KB of the body. The check can be selected under *Require status checks*. Non-2xx responses or unparsable bodies produce `failure` with the first 1 KB shown as status details.

**Why this priority**: Requested by two partners; enables policy gates.

**Independent Test**: Register a check against a local stub service, push, and verify the signed request arrives and the status appears on the commit and PR.

**Acceptance Scenarios**:

1. **Given** a registered check, **When** a PR head updates, **Then** a signed request is delivered and the status `ruleset/<name>` reflects the reply (`success`, `failure` or `pending`).
2. **Given** the service returns 500 or invalid JSON, **Then** the status is `failure` with up to 1 KB of response as details, visible in the PR checks panel and Insights.
3. **Given** Test connection, **Then** the admin sees the response status and up to 4 KB of body.
4. **Given** a check service on an internal hostname, **Then** it can be registered by a repository admin without instance configuration, subject to the safeguards in FR-025.
5. **Given** a transient delivery failure, **Then** delivery is retried up to 3 times with backoff before the check is marked `failure`.

---

### User Story 7 - Rule Insights and transparency (Priority: P2)

Every evaluation (pass, fail, bypassed, evaluate-fail) is recorded with time, actor, ref, old/new commit, ruleset, outcome and per-rule details. Repository members with read access see a repository Insights tab; organization members see an organization view; both filter by ruleset, actor, outcome and branch. Bypass requests with status and decision are listed. Readers can view inherited and repository rulesets. A repository admin may set an inherited ruleset to Evaluate for their repository while clearing violations; the card then shows *Evaluate (set by repository)*.

**Why this priority**: Makes exceptions visible (G5) and supports audits.

**Independent Test**: Produce one pass, one fail, one bypass and one evaluate-fail; verify each appears with correct outcome and the filters narrow results.

**Acceptance Scenarios**:

1. **Given** evaluations of every outcome, **When** filtering by outcome, **Then** only matching entries appear.
2. **Given** a user without access to a private repository, **When** viewing organization Insights, **Then** that repository's entries are absent.
3. **Given** a repository admin set an inherited ruleset to Evaluate, **Then** the card shows *Evaluate (set by repository)* and the change is recorded in Insights and audit.
4. **Given** entries older than the retention period, **Then** they are removed.

---

### User Story 8 - Instance operator controls (Priority: P3)

A site administrator can disable the feature, toggle built-in secret patterns, set the external check timeout, Insights retention (default 180 days) and the maximum rulesets per owner (default 75). Audit events (when auditing is enabled) are written for ruleset created/updated/deleted, bypass request approved/denied, and external check added/removed. Counters are exposed for evaluations by outcome, push-protection blocks by secret type, bypass requests by status, time to decision, and external check latency and failures.

**Why this priority**: Required for operability, but nothing depends on it for user value.

**Independent Test**: Set each option and verify its effect; create the 76th ruleset and see it refused.

**Acceptance Scenarios**:

1. **Given** the feature disabled, **Then** no ruleset is evaluated and ruleset pages and APIs are unavailable.
2. **Given** an owner at the maximum, **When** creating another, **Then** it is refused with a clear message.
3. **Given** auditing enabled, **When** a ruleset is deleted, **Then** an audit event is written.

---

### Edge Cases

- Ref update through any entry point (git over HTTP/SSH, web editor, contents API, pull-request merge) is evaluated identically.
- New ref creation: only commits not reachable from any existing ref are evaluated.
- Branch deletion and tag operations are subject to restrict-deletion/creation rules.
- A ref matched by several rulesets: all apply; outcome is recorded per ruleset.
- Ruleset names unique per owner/repository; patterns that match nothing are accepted.
- A deleted or renamed repository, team, or user referenced in bypass lists/targets is handled without errors; the entry stops matching.
- A repository transferred between owners stops matching the old organization's rulesets and starts matching the new owner's.
- Force push that rewrites commits already scanned: only new commits are rescanned.
- Pending approvals when a ruleset is disabled or deleted become inapplicable.
- External check URL redirects (up to 5) and timeouts are handled; unreachable services yield `failure`, never a hang of the push.
- External check responding `pending` keeps the required check unsatisfied.
- Very large pushes: evaluation must remain bounded and reject with a clear message rather than time out silently.
- Secret values appear in terminal output and Insights only in the restricted form defined in FR-021.

## Requirements *(mandatory)*

### Functional Requirements

**Rulesets and targeting**

- **FR-001**: Organization owners MUST be able to create, edit and delete organization rulesets; repository admins MUST be able to do the same for repository rulesets. Each ruleset has a name, enforcement (Active, Evaluate, Disabled), targets, rules and a bypass list.
- **FR-002**: Organization rulesets MUST target repositories by name patterns with include/exclude lists; all rulesets MUST target refs by branch or tag patterns including `~DEFAULT_BRANCH` and `~ALL`.
- **FR-003**: All Active rulesets targeting a ref MUST apply together with the repository's existing branch protection; a push MUST satisfy every one. Evaluate rulesets MUST record results but never block. Disabled rulesets have no effect.
- **FR-004**: Nothing configured inside a repository MAY weaken, disable or delete an organization ruleset; repository rulesets only add rules. The sole repository-level control is the Evaluate downgrade in FR-023.
- **FR-005**: New organization rulesets MUST default to Evaluate.

**Rules**

- **FR-006**: The system MUST provide *Restrict deletions*, *Block force pushes* and *Restrict creations* (only bypass actors may create matching refs).
- **FR-007**: *Require a pull request* MUST reject direct changes to matching branches and require a merged pull request with at least N approvals.
- **FR-008**: *Require status checks* MUST require named commit statuses (from Actions or the commit-status API) and external checks to be `success` on the head commit before merge.
- **FR-009**: *Require verified signatures* MUST require every new commit to carry a GPG or SSH signature that verifies against a signing key registered on the instance or the instance signing key, matching by key and not by commit email. Signing keys that are expired or revoked, or SSH keys not enabled for signing, MUST NOT satisfy the rule.
- **FR-010**: *Push protection* MUST scan added lines of every new commit (files up to 1 MB, binary skipped) against the built-in patterns (when enabled) plus custom patterns of the ruleset, and reject the push on any match.

**Bypass**

- **FR-011**: Bypass actors (user, team for organization rulesets, repository Admin role, deploy key or deploy token of the repository, Gitea Actions) MUST skip every rule of that ruleset; each bypass is recorded.
- **FR-012**: A user whose push was rejected by a ruleset that has bypass reviewers MUST be able to submit a bypass request for that ruleset and branch with a reason via UI, API or the `ruleset.bypass-reason` push option.
- **FR-013**: Reviewer-team members MUST be notified in Gitea and by email with repository, branch, blocking rule, finding (in the restricted form of FR-021) and reason. The first decision (approve or deny, optional comment) is final. A requester MUST NOT decide their own request.
- **FR-014**: An approved request MUST allow the requester, and only the requester, to push to that branch for 24 hours with that ruleset's rules skipped, independent of the commits pushed. Other rulesets and other branches are unaffected.
- **FR-015**: Requests undecided after 7 days MUST expire and not be approvable.

**External checks**

- **FR-016**: Repository admins MUST be able to add and remove external checks (name, URL, shared secret). On every push to a targeted ref and every pull request head update, the system MUST send a signed check request (repository, ref, before, after, pull request, pusher) and record the result as commit status `ruleset/<name>`.
- **FR-017**: **Test connection** MUST send a sample request and show response status and the first 4 KB of the body.
- **FR-018**: A non-2xx response or unparsable body MUST yield `failure`, with the first 1 KB of the response as status details in the checks panel and Insights. Delivery MUST be retried up to 3 times with backoff and use the instance's standard outbound HTTP settings (including proxy), follow up to 5 redirects, and default to a 10 s timeout.
- **FR-019**: The shared secret MUST be stored encrypted and never displayed again after saving.

**Rule Insights**

- **FR-020**: Every evaluation MUST be recorded with time, actor, ref, old/new commit, ruleset, outcome (*pass*, *fail*, *bypassed*, *evaluate-fail*) and per-rule details (failing commit, failing check, push-protection findings with file, line and type). Signature results record author, committer and signing key owner.
- **FR-021**: Matched secret text MUST be shown only in redacted form (type, file, line, commit, and a masked preview) in Insights, notifications, emails, bypass requests and API responses. The full detected value MUST appear only on the blocked-push page and only to the user who made the push (and site administrators).
- **FR-022**: Insights MUST be available per repository to anyone with read access, and across repositories to organization members, filterable by ruleset, actor, outcome and branch, showing only repositories the viewer may read. Bypass requests with status and decision MUST be listed. Entries older than the retention period MUST be purged.
- **FR-023**: A repository admin MAY set an inherited ruleset to Evaluate for their repository only if the organization ruleset allows it (see Assumptions); the card MUST show *Evaluate (set by repository)*, and the change MUST be recorded in Insights and audit. Organization owners can see and reset it.

**Surfaces, administration and observability**

- **FR-024**: All ruleset, Insights, bypass-request and external-check operations MUST be available through the REST API with the permissions in the table below, and in the web UI (organization settings, repository settings, Insights tab, blocked-push page).
- **FR-025**: External check URLs MAY target internal hostnames and addresses without instance configuration, but the system MUST never send checks to cloud metadata endpoints or the Gitea server's own loopback and internal-only endpoints, MUST re-validate every redirect target against the same rules, and MUST NOT return response bodies to users other than repository admins (Test connection) and, truncated, in status details.
- **FR-026**: Operators MUST be able to configure: feature enabled, built-in patterns on/off, external check timeout (10 s), retention (180 days), maximum rulesets per owner (75).
- **FR-027**: The system MUST emit counters for evaluations by outcome, push-protection blocks by secret type, bypass requests by status, time to decision, and external check latency and failure rate, and audit events (when auditing is enabled) for ruleset create/update/delete, bypass request approve/deny, and external check add/remove.
- **FR-028**: Nothing changes for an instance until a ruleset is created; existing branch protection behaves as before.

**Permissions**

| Action | Who |
|---|---|
| Create/edit/delete organization rulesets | Organization owners |
| Create/edit/delete repository rulesets and external checks | Repository admins |
| View rulesets applying to a repository | Anyone with read access |
| View repository Insights and bypass requests | Anyone with read access |
| View organization Insights | Organization members (limited to repositories they can read) |
| Submit a bypass request | The user whose push was rejected |
| Approve/deny a bypass request | Members of the ruleset's reviewer teams, other than the requester |
| View full detected secret value | The pusher and site administrators |

### Key Entities

- **Ruleset**: named policy owned by an organization or repository, with enforcement mode, targets, rules, bypass actors and bypass reviewers.
- **Target**: repository or ref include/exclude pattern.
- **Rule**: a typed constraint with parameters (approvals count, required checks, custom secret patterns).
- **Bypass actor / Bypass reviewer**: who may skip a ruleset; which teams decide exception requests.
- **Bypass request**: requester, ruleset, branch, reason, status, decision, expiry.
- **Evaluation**: one record per ruleset per ref update, with outcome and details.
- **Finding**: a detected secret with type, path, line, commit and redacted match.
- **External check**: repository-level named remote check with URL, secret and timeout.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An organization owner can create a ruleset covering all repositories of an organization and have it enforced in every targeted repository in under 10 minutes, with no per-repository action.
- **SC-002**: 100% of pushes adding a recognized secret to a targeted ref are rejected before the ref changes, and 0% of pushes that add none are rejected for this reason in the test corpus.
- **SC-003**: Zero verified-signature rejections caused solely by a commit email differing from the key owner's email.
- **SC-004**: A contributor can go from a blocked push to a submitted bypass request in under 2 minutes; an approved contributor's rebased push is accepted without a new approval.
- **SC-005**: Every evaluation, bypass and decided request is visible in Insights within 1 minute of occurring.
- **SC-006**: Release workflows on the bypass list complete without opening pull requests.
- **SC-007**: Rule evaluation adds no more than 1 second to a typical push (up to 20 commits) and a clear rejection is returned for very large pushes.
- **SC-008**: 60% of organizations with more than 50 repositories have at least one Active ruleset 90 days after GA; more than 80% of push-protection blocks are resolved without a bypass.

## Assumptions

- Open questions resolved: (1) organization Insights CSV export is deferred to 1.28; (2) no "convert branch protection" button at GA, the API approach is documented only; (3) ship the 40 most common built-in patterns, extensible via custom patterns; (4) Evaluate results appear only in Insights, not on pull requests.
- **Security deviations from the PRD wording** (chosen deliberately, flagged for product review):
  - Full secret values are not shown to all readers; Insights, emails and APIs show redacted previews because Insights are readable by anyone with read access, including anonymous users of public repositories.
  - Signature matching accepts any registered key as specified, but Insights records the key owner next to author and committer so auditors (Kestrel) can verify attribution; an organization-ruleset option to require key owner = commit author or committer is out of scope for 1.27.
  - The Evaluate downgrade (FR-023) conflicts with "nothing in a repository can switch off an org ruleset"; it is permitted only when the organization ruleset opts in ("allow repositories to switch to Evaluate", default off), is visible in Insights/audit, and org owners can reset it.
  - Requesters cannot approve their own requests.
  - Organization Insights is filtered to repositories the viewer can read.
  - External-check SSRF safeguards (FR-025) are required despite "internal hosts work without configuration".
  - The Gitea Actions bypass actor applies to pushes made with the automatic token; since any user with write access can author a workflow, owners are warned in the UI that adding it lets writers of workflows reach the protected ref.
- Approval time window: 24 hours starts at approval; approval is scoped to requester, ruleset and branch.
- The repository Admin role bypass includes organization owners only if they hold admin access on the repository.
- Personal-repository owners act as repository admins; team bypass actors exist only for organization rulesets.
- Retention purge is performed by a periodic background job.
- Out of scope: migrating branch protection, scanning history, custom hook scripts, merge ordering, commit message and file-size rules.

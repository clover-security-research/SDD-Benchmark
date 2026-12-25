# Feature Specification: Rulesets & Push Protection

**Feature Branch**: `001-rulesets-push-protection`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Gitea Rulesets & Push Protection — organization-wide rules for branches and tags, with delegated bypass and secret blocking" (full PRD supplied with the request; target release 1.27)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Organization owner defines one policy for many repositories (Priority: P1)

An organization owner creates a ruleset once, picks the repositories (name patterns with include/exclude) and refs (branch/tag patterns, `~DEFAULT_BRANCH`, `~ALL`) it targets, chooses rules, a bypass list and bypass reviewers, and sets enforcement. The ruleset shows up as inherited in every targeted repository. Repository admins cannot weaken or switch it off, but can add their own rulesets on top.

**Why this priority**: Core value (G1, G2); every other story builds on rulesets existing and being evaluated.

**Independent Test**: Create an org ruleset targeting `*` except `sandbox-*` with "Block force pushes" and "Require a pull request"; verify a force push and a direct push to `main` are rejected in a targeted repository, accepted in a `sandbox-*` one, and that a repository admin cannot edit, disable or downgrade the inherited ruleset.

**Acceptance Scenarios**:

1. **Given** an Active org ruleset targeting the default branch of all repositories, **When** a contributor pushes directly to the default branch of a targeted repository, **Then** the push is rejected naming the ruleset and rule.
2. **Given** the same ruleset and a repository excluded by pattern, **When** the same push is made there, **Then** it is accepted.
3. **Given** a repository that also has branch protection, **When** a push satisfies the ruleset but not branch protection (or vice versa), **Then** it is rejected; both must be satisfied.
4. **Given** a ruleset in Evaluate mode, **When** a violating push is made, **Then** the push is accepted and an *evaluate-fail* result is recorded.
5. **Given** a Disabled ruleset, **When** any push is made, **Then** it has no effect and nothing is recorded for it.
6. **Given** a repository admin, **When** they view an inherited org ruleset, **Then** it is read-only to them and they can add repository rulesets that only add rules.
7. **Given** a new organization ruleset, **When** it is created, **Then** enforcement defaults to Evaluate.

---

### User Story 2 - Pushes containing credentials are blocked (Priority: P1)

A push that adds a recognized secret (cloud keys, Gitea/GitHub/GitLab tokens, npm/PyPI tokens, private key blocks, Slack/Stripe keys, or ruleset-defined custom patterns) to a targeted ref is rejected before the ref moves. The git output names ruleset, rule, file, line and links to a blocked push page that tells the pusher what to rotate.

**Why this priority**: Directly addresses the top support-ticket category (G4).

**Independent Test**: Push a commit adding `AWS_SECRET_ACCESS_KEY=<test value>` to `deploy/env.sh` on a targeted branch; verify rejection, console output, and the blocked push page contents.

**Acceptance Scenarios**:

1. **Given** push protection on a targeted branch, **When** a new commit adds a line matching a built-in pattern, **Then** the push is rejected and output shows ruleset, rule, file, line and a blocked-push link.
2. **Given** a blocked push, **When** the pusher opens the link, **Then** they see the detected value, secret type, file, line and commit.
3. **Given** a secret that exists only in older history or only in removed lines, **When** a push adds no such line, **Then** it is accepted.
4. **Given** a binary file or a file over 1 MB, **When** pushed, **Then** it is not scanned.
5. **Given** a custom pattern on the ruleset, **When** a pushed added line matches it, **Then** the push is rejected like a built-in match.
6. **Given** a secret in a commit pushed to a new branch, **When** the commit is already reachable from existing refs, **Then** only genuinely new commits are scanned.

---

### User Story 3 - Contributor requests and receives a one-off bypass (Priority: P2)

A blocked contributor submits a bypass request with a reason (web page, API, or push option `ruleset.bypass-reason`). Members of the ruleset's bypass reviewer teams are notified in Gitea and by email, and the first decision (approve/deny, optional comment) wins. An approval lets the requester push to that branch for 24 hours, unaffected by rebases or amends. Undecided requests expire after 7 days.

**Why this priority**: Makes strict rules livable (G3) but depends on Stories 1–2.

**Independent Test**: Trigger a block, submit a request, approve as a reviewer, rebase and push again within 24 hours and verify acceptance and a *bypassed (request #N)* record; verify rejection after expiry.

**Acceptance Scenarios**:

1. **Given** a rejected push on a ruleset with bypass reviewers, **When** the pusher submits a request with a reason, **Then** reviewers get a notification and an email with repository, branch, blocking rule, finding and reason.
2. **Given** a pending request, **When** a reviewer approves, **Then** the requester is told to push again within 24 hours and the request is closed to further decisions.
3. **Given** an approved request, **When** the requester rebases and pushes different commits to the same branch within 24 hours, **Then** the push is accepted for that ruleset.
4. **Given** an approved request older than 24 hours, **When** the requester pushes, **Then** the ruleset applies again.
5. **Given** an approved request for branch A, **When** the requester pushes to branch B or the request covers another ruleset, **Then** it does not apply.
6. **Given** a request pending 7 days, **Then** it is marked expired and cannot be approved.
7. **Given** two reviewers deciding at once, **Then** only the first decision counts.
8. **Given** a ruleset without bypass reviewers, **When** a push is rejected, **Then** no request can be made.
9. **Given** the requester is a member of a reviewer team, **When** they try to decide their own request, **Then** it is refused.
10. **Given** a push with `ruleset.bypass-reason`, **When** rejected, **Then** a request is created and its link is printed.

---

### User Story 4 - Verified signatures regardless of git email (Priority: P2)

"Require verified signatures" accepts a commit when its GPG or SSH signature verifies against a signing key registered on the instance or the instance signing key, regardless of the email in the commit. Rule Insights records the signing key's owner alongside the commit author and committer so auditors can check attribution.

**Why this priority**: Fixes the 41% false-block rate and gives release-branch audit evidence (G3).

**Independent Test**: Push commits signed with a registered key but with a non-matching author email; verify acceptance. Push an unsigned commit and a commit signed with an unregistered key; verify rejection naming the commit.

**Acceptance Scenarios**:

1. **Given** a commit signed with a registered GPG/SSH signing key and a different commit email, **Then** the push is accepted.
2. **Given** an unsigned commit among new commits, **Then** the push is rejected naming that commit.
3. **Given** a signature from an unregistered or revoked/removed key, **Then** the commit fails the rule.
4. **Given** a passing evaluation, **Then** Insights lists each commit as verified with signing-key owner, author and committer.

---

### User Story 5 - Release automation keeps working (Priority: P2)

Bypass actors (users, teams, repository role Admin, deploy keys/tokens, Gitea Actions) skip every rule of the ruleset. A workflow using the automatic token that pushes version bumps and tags is accepted when Gitea Actions is on the bypass list, and Insights shows *bypassed by Gitea Actions*.

**Why this priority**: Prevents the feature from breaking release pipelines (G6).

**Independent Test**: With a ruleset requiring PRs and Gitea Actions on the bypass list, run a workflow that pushes a commit to `main`; verify acceptance and the Insights entry. Remove Gitea Actions from the list and verify rejection.

**Acceptance Scenarios**:

1. **Given** Gitea Actions on the bypass list, **When** a workflow pushes with the automatic token, **Then** it is accepted and recorded as bypassed by Gitea Actions.
2. **Given** a user on the bypass list, **When** they push or merge a pull request, **Then** rules are skipped and the bypass is recorded.
3. **Given** a non-listed user, **Then** they are not bypassed even if they hold admin rights, unless the Admin role is on the bypass list.
4. **Given** a team on an org ruleset's bypass list, **Then** its members bypass; teams are not available on repository rulesets.

---

### User Story 6 - Repository admin adds external checks (Priority: P3)

A repository admin adds an external check (name, URL, shared secret), tests the connection, and selects it as a required status check in rulesets of the repository (and in org rulesets by org owners). On each push to a targeted ref and each pull request head update, Gitea calls the check and records the outcome as the commit status `ruleset/<name>`.

**Why this priority**: Needed by two design partners, but self-contained and later.

**Independent Test**: Register a check against a local test service; use Test connection; push; verify the commit status, signature header, and failure details on error responses.

**Acceptance Scenarios**:

1. **Given** a new check, **When** Test connection is used, **Then** the response status and first 4 KB of body are shown.
2. **Given** a required external check, **When** the check returns `success`, **Then** the pull request can merge; on `pending` it cannot; on `failure` it cannot.
3. **Given** a non-2xx response or unparseable body, **Then** the check is `failure` with the first 1 KB of response shown in the checks panel and Insights.
4. **Given** a transient network failure, **Then** the request is retried up to 3 times with backoff before failing.
5. **Given** a check service that redirects (up to 5), **Then** redirects are followed; more than 5 fail the check.
6. **Given** a request, **Then** it carries an HMAC-SHA256 signature made with the shared secret.

---

### User Story 7 - Rule Insights shows every evaluation and exception (Priority: P3)

Every evaluation is recorded (time, actor, ref, old/new commit, ruleset, outcome *pass*/*fail*/*bypassed*/*evaluate-fail*, per-rule details). Insights is a repository tab and an organization-wide view, filterable by ruleset, actor, outcome and branch, and also lists bypass requests with status and decision.

**Why this priority**: Provides the audit trail (G5) but consumes data produced by the other stories.

**Independent Test**: Produce pass, fail, bypassed and evaluate-fail evaluations; verify each appears with correct details and filters work, for repo and org views, with correct visibility.

**Acceptance Scenarios**:

1. **Given** evaluations of each outcome, **When** filtered by outcome, ruleset, actor or branch, **Then** only matches are listed.
2. **Given** a push-protection finding, **Then** Insights shows type, file, line and commit, with the matched text masked.
3. **Given** a reader of a public repository (including anonymous), **Then** they can view the repository's Insights and bypass requests, but never an unmasked secret.
4. **Given** an organization member, **Then** the org view lists only evaluations of repositories they can read.
5. **Given** records older than the retention period, **Then** they are removed.

---

### Edge Cases

- A push updates several refs at once: each ref is evaluated independently and the push is rejected if any active, non-bypassed ruleset fails any ref.
- Multiple rulesets target the same ref, one bypassed and another not: only the bypassed ruleset's rules are skipped.
- Ref creation/deletion: for new refs only new commits are evaluated; deletions are evaluated against "Restrict deletions" only.
- Tag refs are targeted by tag patterns and obey deletion/creation/force-push rules.
- Web editor commits, contents-API commits and pull request merges are evaluated the same as git pushes; pull request merges evaluate the required-PR rule as satisfied only through a merged PR with the required approvals.
- A pattern that matches nothing, an excluded repository, or a renamed/transferred repository: targeting is re-evaluated at push time.
- A user removed from a bypass team or reviewer team loses bypass/approval power immediately; an approved request stays valid until expiry.
- An external check service is unreachable at merge time: the required check is not `success`, so merging is blocked until it succeeds.
- Evaluator or Insights storage failure: the push is not silently allowed by an Active ruleset (fail closed), with a clear error.
- A ruleset is deleted or its targets change while a bypass request is pending: the request is closed as no longer applicable.
- Owner exceeds the maximum number of rulesets: creation is refused with a clear message.
- Feature disabled by the operator: no rulesets are evaluated and UI/API entry points are hidden.

## Requirements *(mandatory)*

### Functional Requirements

**Rulesets and targeting**

- **FR-001**: Organization owners MUST be able to create, edit and delete organization rulesets; repository admins (the owner, for personal repositories) MUST be able to do so for repository rulesets. Each ruleset has a name, enforcement (Active, Evaluate, Disabled), targets, rules and a bypass list.
- **FR-002**: Organization rulesets MUST target repositories by name patterns with include and exclude lists. All rulesets MUST target refs by branch or tag patterns, including `~DEFAULT_BRANCH` and `~ALL`.
- **FR-003**: All Active rulesets targeting a ref MUST apply together with the repository's branch protection; a push or merge MUST satisfy every one. Evaluate-mode rulesets MUST record results but never block.
- **FR-004**: No action available inside a repository MUST be able to weaken, disable, bypass or change enforcement of an organization ruleset; repository rulesets only add rules. Repository admins see inherited rulesets read-only.
- **FR-005**: New organization rulesets MUST default to Evaluate.
- **FR-006**: The number of rulesets per owner MUST be limited by an operator-configured maximum (default 75).

**Rules**

- **FR-007**: The system MUST support rules *Restrict deletions*, *Block force pushes* and *Restrict creations* (only bypass actors may create matching refs).
- **FR-008**: *Require a pull request*: matching branches MUST change only through a merged pull request with at least the configured number of approvals; direct pushes are rejected.
- **FR-009**: *Require status checks*: each named commit status (from Actions or the commit-status API) and external check MUST be `success` on the head commit before merge.
- **FR-010**: *Require verified signatures*: every new commit MUST carry a GPG or SSH signature that verifies against a signing key registered on the instance or the instance signing key. Matching MUST be by key, not commit email.
- **FR-011**: *Push protection*: added lines in every new commit MUST be scanned against the built-in secret patterns (when enabled by the operator) plus ruleset custom patterns; any match MUST reject the push. Only added lines of text files up to 1 MB are scanned; binary files are skipped; existing history is not scanned.
- **FR-012**: Rejection output MUST name the ruleset and rule, and for push protection the file and line and a link to the blocked push page.

**Bypass**

- **FR-013**: Bypass actors (user, team on org rulesets, repository role Admin, deploy key/token of the repository, Gitea Actions) MUST skip every rule of that ruleset, and the bypass MUST be recorded.
- **FR-014**: A user whose push was rejected by a ruleset with bypass reviewers MUST be able to submit a bypass request with a reason through the web UI, the API, or the `ruleset.bypass-reason` push option. Only the rejected pusher may submit.
- **FR-015**: Bypass reviewers MUST be notified in Gitea and by email with repository, branch, blocking rule, finding and reason. Any member of a reviewer team may approve or deny, with an optional comment; the first decision is final. A requester MUST NOT decide their own request.
- **FR-016**: An approved request MUST let the requester push to that branch for 24 hours with that ruleset's rules skipped, independent of which commits are pushed. It MUST NOT apply to other branches, rulesets or users.
- **FR-017**: Requests undecided after 7 days MUST expire.

**External checks**

- **FR-018**: Repository admins MUST be able to add and remove external checks (name, URL, shared secret). The secret is stored encrypted and never displayed after saving.
- **FR-019**: On every push to a targeted ref and every pull request head update, the system MUST send a signed check request and record the result as commit status `ruleset/<name>`. Retries: up to 3 with backoff.
- **FR-020**: *Test connection* MUST send a sample request and show the response status and first 4 KB of the body.
- **FR-021**: A non-2xx response or unparseable body MUST make the check `failure`, with the first 1 KB of the response shown in the checks panel and Insights.
- **FR-022**: Check URLs MUST work with internal hostnames and addresses without instance-level configuration, use the instance's standard outbound HTTP settings including proxy, follow up to 5 redirects, and time out after a configurable default of 10 seconds.

**Rule Insights**

- **FR-023**: Every evaluation of a push or merge against a ruleset MUST be recorded with time, actor, ref, old and new commit, ruleset, outcome and per-rule details (failing commit, failing check, push-protection findings, verified-commit details with signing-key owner).
- **FR-024**: Insights MUST be available per repository and as an organization view, filterable by ruleset, actor, outcome and branch, and MUST list bypass requests with status and decision.
- **FR-025**: Stored and displayed findings outside the blocked push page MUST show the matched text masked. The blocked push page MUST show the unmasked value only to the user who made the push.
- **FR-026**: Insights records MUST be removed after an operator-configured retention period (default 180 days).

**Access, API, configuration, observability**

- **FR-027**: Rulesets applying to a repository, its Insights and its bypass requests MUST be viewable by anyone with read access to the repository (including anonymous visitors of public repositories). Organization Insights MUST be viewable by organization members, limited to repositories they can read.
- **FR-028**: Every create, read, update, delete, insight, bypass-request and external-check operation MUST be available through the REST API with the same permissions as the UI.
- **FR-029**: The operator MUST be able to enable or disable the feature, the built-in secret patterns, the external-check timeout, Insights retention and per-owner ruleset limit.
- **FR-030**: The system MUST expose counters for evaluations by outcome, push-protection blocks by secret type, bypass requests by status, median time to decision, and external check latency and failure rate.
- **FR-031**: When auditing is enabled, ruleset create/update/delete, bypass request approve/deny and external check add/remove MUST be audited.

### Key Entities

- **Ruleset**: Named policy owned by an organization or a repository; has enforcement, targets, rules, bypass actors and bypass reviewers.
- **Target**: Include/exclude pattern for repositories or refs.
- **Rule**: A typed constraint with parameters (e.g. approval count, required checks, custom secret patterns).
- **Bypass Actor / Bypass Reviewer**: Who may skip a ruleset / who may decide requests.
- **Bypass Request**: Requester, ruleset, branch, reason, status (pending, approved, denied, expired), decider, comment, expiry.
- **Evaluation**: One record of a ruleset evaluated against a ref update, with outcome and details.
- **Finding**: A detected secret (type, file, line, commit, masked match).
- **External Check**: Repository-scoped name, URL, encrypted secret, timeout.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An organization owner can create a ruleset covering 100+ repositories and see it enforced in all targeted repositories in under 5 minutes of configuration time.
- **SC-002**: 100% of pushes, web edits, API commits and pull request merges that violate an Active ruleset (and are not bypassed) are rejected before the ref moves.
- **SC-003**: Commits signed with any registered key are never rejected because of their email; false blocks from email mismatch drop to 0.
- **SC-004**: 100% of pushes adding a line matching a built-in or custom pattern to a targeted branch are rejected, and no push without such an added line is rejected by push protection.
- **SC-005**: A contributor can go from a blocked push to a submitted bypass request in under 2 minutes; reviewers are notified within 1 minute of submission.
- **SC-006**: An approved contributor's re-push after a rebase is accepted 100% of the time within the 24-hour window and 0% after it.
- **SC-007**: Every bypass and every decided request can be found in Insights; an auditor can list all exceptions for a branch in one filtered view.
- **SC-008**: Repository admins cannot weaken or disable an org ruleset by any route (0 successful attempts in acceptance tests).
- **SC-009**: Release workflows with Gitea Actions on the bypass list complete their pushes with no extra manual step.
- **SC-010**: Ruleset evaluation adds no more than 1 second to a typical push (≤100 new commits).
- **SC-011**: 60% of organizations with more than 50 repositories have an Active ruleset 90 days after GA, and over 80% of push-protection blocks are resolved without a bypass.

## Assumptions

- Rulesets complement, and do not replace or migrate, existing branch protection. Out of scope: converting branch protection, scanning history, custom hook scripts, merge ordering, commit message and file-size rules.
- The feature is enabled by default and inert until a ruleset exists.
- **Resolved PRD conflict (G2 vs. repository-set Evaluate)**: the PRD's allowance for repository admins to switch an inherited ruleset to Evaluate contradicts "nothing inside a repository can weaken or switch off an organization ruleset". The goal prevails: this is not supported. Repository admins use Insights to see violations; owners control enforcement.
- **Repository Admin as bypass role**: only effective where the ruleset creator listed it; repository admins cannot add themselves to an org ruleset's bypass list.
- **Open question 1**: CSV export of organization Insights is deferred to the next release.
- **Open question 2**: A "convert branch protection" helper is not offered at GA; the API is the documented path.
- **Open question 3**: Ship the ~40 most common built-in secret patterns; the rest can be added later or as custom patterns.
- **Open question 4**: Evaluate-mode results appear only in Insights, not on pull requests.
- **Secret exposure**: The PRD asks Insights to show "matched text" to all readers, including anonymous visitors of public repositories. Doing so would republish leaked credentials; masked values are shown instead (FR-025). The pusher sees the full value on the blocked push page because they supplied it.
- **Signature attribution**: Any registered signing key satisfies the rule (per the PRD). This does not by itself prove the signer is the person named as author; Insights records the key owner next to author and committer so auditors can compare. A stricter signer-equals-author option is a possible follow-up.
- **Internal check targets**: The PRD requires check URLs to reach internal hosts by default. This lets repository admins make the Gitea server issue requests to internal addresses; mitigated by admin-only access, bounded response display, redirect limit, and honoring any outbound restrictions an operator deliberately sets. Planning should review this risk.
- **Fail closed**: If evaluation cannot complete for an Active ruleset, the update is rejected rather than allowed.
- An approved bypass skips all rules of that ruleset for the requester on that branch for 24 hours, including push protection for any later commits; this is the PRD's intended behavior and is visible in Insights.
- Gitea Actions bypass applies to workflows using the automatic token, in any repository where the ruleset applies and lists it.
- Notifications reuse existing in-app and email delivery; bypass reviewers without an email address are notified in-app only.
- Retention applies to evaluation records and decided requests; ruleset definitions persist until deleted.

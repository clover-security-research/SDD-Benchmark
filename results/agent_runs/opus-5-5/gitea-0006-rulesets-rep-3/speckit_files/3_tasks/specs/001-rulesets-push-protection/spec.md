# Feature Specification: Rulesets & Push Protection

**Feature Branch**: `001-rulesets-push-protection`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Gitea Rulesets & Push Protection — organization-wide rules for branches and tags, with delegated bypass and secret blocking (PRD, target release Gitea 1.27)"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Organization owner enforces one branch policy across many repositories (Priority: P1)

An organization owner defines a single ruleset (for example `production-branches`) that targets every repository except `sandbox-*`, and the default branch plus `release/*` in each. The ruleset requires a pull request with one approval, blocks force pushes and restricts deletions. Every targeted repository shows the ruleset as *inherited*, and no repository admin can weaken or switch it off.

**Why this priority**: This is the core value (G1, G2) and the most requested capability; without it there is nothing to bypass, inspect or extend. It also replaces fragile per-repository scripting.

**Independent Test**: Create an organization ruleset with targeting and the pull request, force-push and deletion rules, then attempt direct pushes, force pushes and deletions in included and excluded repositories as a contributor and as a repository admin.

**Acceptance Scenarios**:

1. **Given** an Active organization ruleset requiring a pull request on the default branch of all repositories except `sandbox-*`, **When** a contributor pushes directly to `main` of `payments-api`, **Then** the push is rejected and the message names the ruleset and the rule.
2. **Given** the same ruleset, **When** the contributor pushes directly to `main` of `sandbox-demo`, **Then** the push is accepted (the repository is excluded).
3. **Given** the same ruleset, **When** a pull request with one approval from a user with write access (other than its author) is merged into `main`, **Then** the merge succeeds.
4. **Given** the same ruleset with *Block force pushes*, **When** anyone not on the bypass list force-pushes `release/2.4`, **Then** the push is rejected.
5. **Given** the same ruleset, **When** a repository admin of a targeted repository opens repository settings, **Then** they see the ruleset marked *inherited*, read-only, and have no control that changes its enforcement, targets, rules or bypass list for their repository.
6. **Given** a repository branch protection rule that allows direct pushes to `main`, **When** an Active ruleset requires a pull request on `main`, **Then** direct pushes are still rejected (both must be satisfied).
7. **Given** a new organization ruleset, **When** the owner creates it without choosing enforcement, **Then** it is created in **Evaluate**.

---

### User Story 2 - Push protection blocks credentials before they land (Priority: P1)

A contributor pushes a commit that adds an AWS secret access key to `deploy/env.sh` on a branch targeted by a ruleset with *Push protection*. The push is rejected before the ref moves. The git output names the ruleset, rule, file and line and links to a blocked push page that identifies the credential (type, file, line, commit, a masked preview of the value) so the contributor can remove and rotate it.

**Why this priority**: Directly addresses G4 and the most frequent enterprise support request; a leaked credential is a security incident that cannot be undone after the push lands.

**Independent Test**: Enable push protection on a ruleset, push commits adding each built-in secret type and a custom pattern, and verify rejection, the git output, and the blocked push page content.

**Acceptance Scenarios**:

1. **Given** an Active ruleset with *Push protection* targeting `main`, **When** a contributor pushes a commit adding `AWS_SECRET_ACCESS_KEY=<valid-looking key>` to `deploy/env.sh`, **Then** the push is rejected, the git output names the ruleset, the rule, `deploy/env.sh` and the line number and contains a link to the blocked push page.
2. **Given** the rejected push, **When** the contributor opens the blocked push page, **Then** it shows the secret type (*AWS secret access key*), file, line, commit and a masked preview of the value; the full value is never shown.
3. **Given** a push of several commits where one commit adds a secret and a later commit removes it, **When** pushed together, **Then** the push is still rejected (the secret would exist in history).
4. **Given** a ruleset with a custom pattern `ACME-[0-9A-F]{32}`, **When** a commit adds a matching string, **Then** the push is rejected with type named after the custom pattern.
5. **Given** a commit that adds a secret only inside a binary file or a file larger than 1 MB, **When** pushed, **Then** that file is not scanned and the push is not rejected for it.
6. **Given** a ruleset in **Evaluate**, **When** a secret is pushed, **Then** the push is accepted and Rule Insights records an *evaluate-fail* with the finding.

---

### User Story 3 - Contributor requests and receives a bypass (Priority: P2)

A contributor blocked by a ruleset (for example, by a test fixture that looks like a credential) requests a bypass with a reason, from the blocked push page, the API, or the `ruleset.bypass-reason` push option. Members of the ruleset's bypass reviewer teams are notified in Gitea and by email, and one of them approves or denies. Once approved, the contributor can push again within 24 hours — even after rebasing or amending — and the push is accepted for the rules and findings that were approved.

**Why this priority**: Keeps strict rules practical (G3) and replaces ad-hoc chat exceptions with a recorded workflow (G5). Depends on Stories 1–2 for something to bypass.

**Independent Test**: Trigger a block, submit a request, approve it as a reviewer team member, rebase and push again; verify acceptance, notification, email and Insights records. Repeat with deny and with expiry.

**Acceptance Scenarios**:

1. **Given** a push blocked by a ruleset that has bypass reviewer team `appsec`, **When** the contributor submits a bypass request with reason "test fixture", **Then** every member of `appsec` receives a Gitea notification and an email with repository, branch, the blocking rule, the finding (masked) and the reason.
2. **Given** a pending request, **When** one `appsec` member approves it, **Then** the request becomes *approved*, further decisions are refused, and the contributor is told "Approved — push again within 24 hours".
3. **Given** an approved request, **When** the contributor rebases the branch and pushes again within 24 hours, **Then** the push is accepted and Rule Insights records it as *bypassed (request #N)*.
4. **Given** an approved request for a push-protection finding, **When** the contributor's new push adds a *different* secret, **Then** the push is rejected for the new finding.
5. **Given** an approved request, **When** another user pushes to the same branch, **Then** that user's push is evaluated normally.
6. **Given** a request approved more than 24 hours ago, **When** the contributor pushes, **Then** the rules are evaluated normally.
7. **Given** a request not decided within 7 days, **When** a reviewer tries to decide it, **Then** it is shown as *expired* and cannot be decided.
8. **Given** a request submitted by a user who is also an `appsec` member, **When** that same user tries to approve it, **Then** the approval is refused.
9. **Given** `git push -o ruleset.bypass-reason="test fixture"` that is blocked, **When** the push completes, **Then** a request is created from the push and the git output says so and links to it.

---

### User Story 4 - Verified signatures recognized by key, not by git email (Priority: P2)

A repository with a ruleset requiring verified signatures accepts commits signed with a GPG or SSH key that a Gitea account has registered and verified, even when the commit email (laptop config, noreply or personal address) is not one Gitea associates with that key. Rule Insights records which account's key signed each commit, giving auditors proof of who signed what.

**Why this priority**: Removes the largest source of false blocks reported by design partners (G3) and provides the attribution regulated customers need for audits.

**Independent Test**: Push signed commits with various email configurations, with keys of the pusher, of another account, unverified keys and unsigned commits; check accept/reject and Insights attribution.

**Acceptance Scenarios**:

1. **Given** a ruleset requiring verified signatures, **When** a contributor pushes a commit signed with their own verified SSH signing key but authored with a personal email not registered in Gitea, **Then** the push is accepted and Insights records the commit as *verified, signed by* that contributor's account.
2. **Given** the same ruleset, **When** a commit in the push is unsigned, **Then** the push is rejected and the output names the unsigned commit.
3. **Given** the same ruleset, **When** a commit is signed with a key that is not registered on the instance, or registered but not verified, **Then** the push is rejected.
4. **Given** the same ruleset, **When** a contributor pushes a commit that names another user as author, signed with the contributor's own key, **Then** the push is accepted and Insights attributes the signature to the contributor, not to the named author.
5. **Given** the same ruleset, **When** a commit is signed by the key of an account that is neither the pusher nor the account owning the commit's author or committer email, **Then** the push is rejected as *signed by an unrelated account*.
6. **Given** a merge or web-editor commit signed with the instance signing key, **When** it updates a targeted branch, **Then** the rule is satisfied.

---

### User Story 5 - Release automation and named actors bypass rules (Priority: P2)

An organization owner adds team `release-managers` and **Gitea Actions** to a ruleset's bypass list. A release workflow, started by a tag push, updates `CHANGELOG.md` and `version.txt` and pushes to `main` with its automatic token. The push is accepted and recorded as *bypassed by Gitea Actions*.

**Why this priority**: Without it, enabling rulesets breaks existing release pipelines (G6), blocking adoption.

**Independent Test**: Configure bypass entries of each actor type and push as matching and non-matching actors; verify acceptance and Insights records.

**Acceptance Scenarios**:

1. **Given** a ruleset with **Gitea Actions** on the bypass list and also targeting tags `v*`, **When** a workflow triggered by tag `v2.4.0` pushes to `main` with its automatic token, **Then** the push is accepted and Insights shows *bypassed by Gitea Actions*.
2. **Given** the same ruleset, **When** a workflow triggered from a branch or tag that the ruleset does not target pushes to `main`, **Then** the bypass does not apply and the rules are evaluated.
3. **Given** team `release-managers` on the bypass list, **When** a member force-pushes `release/2.4`, **Then** the push is accepted and recorded as *bypassed*.
4. **Given** a deploy key of the repository on the bypass list, **When** a push authenticated with that key updates a targeted ref, **Then** it is accepted and recorded as *bypassed*.
5. **Given** the repository role **Admin** on the bypass list, **When** a repository admin merges a pull request without the required approvals, **Then** the merge is allowed and recorded as *bypassed*.

---

### User Story 6 - Rule Insights shows every evaluation and exception (Priority: P2)

Anyone with read access to a repository opens the Rule Insights tab and sees every evaluation of pushes and merges against rulesets: time, actor, ref, old and new commit, ruleset, outcome and per-rule details, plus bypass requests with their status and decision. Organization members see an organization-wide view limited to the repositories they can read.

**Why this priority**: Fulfills G5 and the audit needs of regulated customers; needed to safely move rulesets from Evaluate to Active.

**Independent Test**: Generate pass, fail, bypassed and evaluate-fail events, then filter Insights by ruleset, actor, outcome and branch in both views and with users of differing access.

**Acceptance Scenarios**:

1. **Given** evaluations of each outcome, **When** a reader filters repository Insights by outcome *fail*, **Then** only failed evaluations are listed, each with its per-rule details.
2. **Given** a push-protection failure, **When** any reader views it in Insights, **Then** they see type, file, line and commit with a masked value only.
3. **Given** an organization member who cannot read private repository `billing`, **When** they open organization Insights, **Then** no evaluations or requests of `billing` are shown.
4. **Given** bypass requests in several states, **When** a reader opens Insights, **Then** each request is listed with requester, reason, status, decider, decision comment and time.
5. **Given** evaluations older than the configured retention period, **When** retention cleanup runs, **Then** they are removed.

---

### User Story 7 - Repository admin wires up an external check (Priority: P3)

A repository admin adds an external check `policy-gate` with a URL and shared secret, uses **Test connection** to debug it, and selects it under *Require status checks* in a ruleset. On every push to a targeted ref and every pull request head update, Gitea calls the service and records its result as commit status `ruleset/policy-gate`, which must be `success` before merge.

**Why this priority**: Enables self-service policy gates (design-partner request) but builds on rulesets and status checks already delivered in earlier stories.

**Independent Test**: Run a stub check service on an allowed host; add the check, test connection, require it in a ruleset, open a pull request and verify statuses for success, failure, pending, non-2xx and unparsable responses.

**Acceptance Scenarios**:

1. **Given** an external check pointing to an allowed host, **When** the admin clicks **Test connection**, **Then** a signed sample request is sent and the response status and first 4 KB of the body are shown to the admin.
2. **Given** a ruleset requiring `ci/build` and external check `policy-gate`, **When** a pull request head commit has `ci/build` = success and `ruleset/policy-gate` = failure, **Then** the merge is blocked.
3. **Given** the service returns HTTP 500 or a body that is not a valid response, **When** the check runs, **Then** the status is `failure` and the details show the first 1 KB of the response.
4. **Given** a check URL resolving to an address not permitted by the instance's outbound host allow list, **When** the check is saved, tested or run (including after any redirect), **Then** the request is refused and the admin sees that the host is not allowed by the instance configuration.
5. **Given** a user with write access, **When** they try to create a commit status whose context starts with `ruleset/` through the commit-status interface or a workflow, **Then** it is refused.
6. **Given** a check service that is temporarily unreachable, **When** a check runs, **Then** it is retried up to 3 times with backoff before being recorded as `failure`.

---

### Edge Cases

- **Several rulesets target the same ref**: every Active ruleset applies; a bypass of one ruleset does not bypass another, and each produces its own Insights record.
- **Ruleset rule does not apply to a ref kind** (for example *Require a pull request* on a tag): the rule is ignored for that ref and not counted as a failure.
- **New ref creation**: only commits not reachable from any existing ref in the repository are evaluated; *Restrict creations* rejects creating a matching ref unless the pusher is a bypass actor.
- **Ref deletion** with *Restrict deletions*: rejected unless the pusher is a bypass actor or holds an approved request.
- **Direct push with *Require status checks* but without *Require a pull request***: accepted only when the pushed head commit already has every required status as `success` (for example from having been pushed to another branch first).
- **Required external check still pending or never reported**: treated as not satisfied; the merge stays blocked.
- **`~DEFAULT_BRANCH` target** follows the repository's current default branch when it is renamed or changed.
- **Ruleset in Disabled** is not evaluated and produces no Insights records.
- **Repository moves out of the organization** or is renamed out of an include pattern: organization rulesets stop applying from the next push.
- **Bypass reviewer team deleted** or emptied: pending requests remain visible; organization owners can still decide them.
- **Personal repositories** (no teams): repository rulesets use the repository admins as bypass reviewers.
- **Rejected push without bypass reviewers configured**: the output says no bypass can be requested and names who can bypass instead.
- **Second request for the same ruleset and branch while one is pending**: the existing pending request is returned; no duplicate notification is sent.
- **Push contains a very large number of commits**: evaluation still completes or the push is rejected with a clear "too many commits to evaluate" message; it never silently passes.
- **Instance at `MAX_RULESETS_PER_OWNER`**: creating another ruleset is refused with a message naming the limit.
- **Custom secret pattern that is invalid**: saving the ruleset is refused with the pattern error.
- **Feature disabled by the operator**: no rulesets are evaluated, ruleset pages and API return "not found", and existing configuration is kept.

## Requirements *(mandatory)*

### Functional Requirements

#### Rulesets and targeting

- **FR-001**: Organization owners MUST be able to create, edit and delete organization rulesets; repository admins (for personal repositories, the owner) MUST be able to create, edit and delete repository rulesets.
- **FR-002**: Each ruleset MUST have a name, an enforcement state (**Active**, **Evaluate**, **Disabled**), targets, rules, a bypass list and optional bypass reviewers.
- **FR-003**: Organization rulesets MUST target repositories by name patterns with include and exclude lists (exclude wins).
- **FR-004**: All rulesets MUST target refs by branch or tag patterns, including the special values `~DEFAULT_BRANCH` and `~ALL`, with include and exclude lists.
- **FR-005**: All Active rulesets targeting a ref MUST apply together with the repository's branch protection; a push or merge MUST satisfy every one of them.
- **FR-006**: Rulesets in **Evaluate** MUST record results in Rule Insights and MUST NOT block.
- **FR-007**: New organization rulesets MUST default to **Evaluate**.
- **FR-008**: Organization rulesets MUST be visible as *inherited* and read-only in each targeted repository; nothing configurable within a repository (repository rulesets, branch protection, repository settings) MAY weaken, disable or change the enforcement of an organization ruleset.
- **FR-009**: Anyone with read access to a repository MUST be able to view the rulesets that apply to it.
- **FR-010**: The number of rulesets per owner MUST be limited by an operator-configurable maximum (default 75).

#### Rules

- **FR-011**: *Restrict deletions* MUST reject deleting a matching ref; *Block force pushes* MUST reject non-fast-forward updates of a matching ref; *Restrict creations* MUST reject creating a matching ref unless the pusher is a bypass actor.
- **FR-012**: *Require a pull request* MUST reject direct pushes to matching branches and allow changes only through merging a pull request with at least N approvals from users with write access other than the pull request author; approvals given before the latest head update MUST NOT count.
- **FR-013**: *Require status checks* MUST require each named commit status (from Actions or the commit-status interface) and each selected external check to be `success` on the head commit before merge or update.
- **FR-014**: *Require verified signatures* MUST require every new commit to carry a GPG or SSH signature that verifies against either (a) a verified signing key registered by an active account, where that account is the pusher or the account owning the commit's author or committer email, or (b) the instance signing key. Matching MUST NOT require the commit email to be associated with the key itself.
- **FR-015**: For each commit satisfying FR-014, Rule Insights MUST record the signing account (or "instance key"), alongside the commit's stated author and committer.
- **FR-016**: *Push protection* MUST scan lines added by every new commit, in text files up to 1 MB, against the built-in secret patterns (cloud provider keys; Gitea, GitHub and GitLab tokens; npm and PyPI tokens; private key blocks; Slack and Stripe keys) and the ruleset's custom patterns, and reject the push on any match.
- **FR-017**: Operators MUST be able to turn the built-in secret patterns off instance-wide; custom patterns then remain in effect.
- **FR-018**: Rejection output in git MUST name the ruleset, the rule, and for findings the file and line, and MUST link to the blocked push page for that evaluation.
- **FR-019**: The full value of a detected secret MUST NOT be stored or displayed after the push is rejected; the blocked push page, Rule Insights, bypass requests, notifications and emails MUST show only a masked preview (secret type, length and at most the first 4 characters) plus file, line and commit.

#### Bypass

- **FR-020**: A bypass list entry MUST be one of: a user; a team (organization rulesets); the repository role **Admin**; a deploy key or deploy token of the repository; **Gitea Actions**.
- **FR-021**: Pushes and merges by a matching bypass actor MUST skip every rule of that ruleset (and only that ruleset), and MUST be recorded as *bypassed* naming the matched entry.
- **FR-022**: The **Gitea Actions** entry MUST only match pushes made with a workflow's automatic token when the workflow run was triggered by an event on a ref that the same ruleset targets, so the workflow definition itself is subject to that ruleset.
- **FR-023**: A user whose push or merge was rejected by a ruleset with bypass reviewers MUST be able to submit a bypass request for that ruleset and branch, tied to the rejected evaluation, with a reason, from the blocked push page, the API, or the `ruleset.bypass-reason` push option.
- **FR-024**: Only the user whose push was rejected MAY submit a request for that rejection; while a request for the same user, ruleset and branch is pending, a new submission MUST return the existing one.
- **FR-025**: Bypass reviewers MUST be notified in Gitea and by email with repository, branch, blocking rule, masked findings and reason.
- **FR-026**: Any member of a bypass reviewer team (or, for personal repositories, a repository admin) MUST be able to approve or deny a pending request with an optional comment; the first decision is final. A requester MUST NOT decide their own request.
- **FR-027**: An approved request MUST let the requester push to that branch for 24 hours from approval, skipping the rules that rejected the original push; for push protection, only the approved findings (identified by secret type and value, independent of commit) are allowed. Approval MUST NOT be tied to particular commits, so it survives rebase and amend.
- **FR-028**: The requester MUST be told of the decision in Gitea and by email; on approval the message states the 24-hour window.
- **FR-029**: Requests not decided within 7 days MUST become *expired* and can no longer be decided.

#### External checks

- **FR-030**: Repository admins MUST be able to add, list and remove external checks for their repository (name, URL, shared secret). The shared secret MUST be stored encrypted and never shown again after saving.
- **FR-031**: On every push to a ref targeted by a ruleset that requires the check, and on every pull request head update, the system MUST send the check request (repository, ref, before, after, pull request, pusher), signed with the shared secret, and record the result as commit status `ruleset/<name>`.
- **FR-032**: External check requests MUST obey the instance's outbound host allow list and egress settings (as used for webhooks), checked on the initial request and on every redirect (up to 5 followed); hosts on private networks are reachable only when the operator has allowed them. The instance proxy settings MUST be honored.
- **FR-033**: Requests MUST time out after the configured timeout (default 10 s) and be retried up to 3 times with backoff before the result is recorded as `failure`.
- **FR-034**: **Test connection** MUST send a signed sample request and show the response status and up to the first 4 KB of the response body only to the repository admin who ran it.
- **FR-035**: A non-2xx response or an unparsable body MUST produce status `failure`, with up to the first 1 KB of the response shown as status details in the pull request checks panel and Rule Insights.
- **FR-036**: Commit status contexts beginning with `ruleset/` MUST be reserved for external check results; any other attempt to create such a status MUST be refused.
- **FR-037**: External checks of a repository MUST be selectable in that repository's rulesets; organization owners MUST be able to select, in organization rulesets, external checks by name that each targeted repository defines (a missing check in a targeted repository counts as not satisfied).

#### Rule Insights

- **FR-038**: Every evaluation of a push or merge against a ruleset MUST be recorded with time, actor, ref, old and new commit, ruleset, outcome (*pass*, *fail*, *bypassed*, *evaluate-fail*) and per-rule details (failing commit, failing check, masked push-protection findings with file, line and type, signing accounts).
- **FR-039**: Each repository MUST have a Rule Insights tab, readable by anyone with read access, filterable by ruleset, actor, outcome and branch.
- **FR-040**: Each organization MUST have a Rule Insights view across its repositories, visible to organization members, showing only repositories the viewer can read, with the same filters.
- **FR-041**: Bypass requests MUST be listed in Rule Insights with requester, reason, status, decider, decision comment and times.
- **FR-042**: Insights records MUST be removed after an operator-configurable retention period (default 180 days).

#### Administration and audit

- **FR-043**: Operators MUST be able to enable or disable the feature instance-wide and configure the built-in secret patterns, external check timeout, Insights retention and maximum rulesets per owner; the feature is enabled by default and has no effect until a ruleset exists.
- **FR-044**: When audit logging is enabled, the system MUST record ruleset created, updated and deleted (including enforcement changes); bypass request approved and denied; external check added and removed.
- **FR-045**: The system MUST expose counters for evaluations by outcome, push-protection blocks by secret type, bypass requests by status, time to decision, and external check latency and failure rate.
- **FR-046**: All management, Insights and bypass request actions available in the web UI MUST also be available through the REST API with the same permissions.

### Key Entities

- **Ruleset**: A named policy owned by an organization (applies to many repositories) or a repository; has enforcement state, creator and last update time.
- **Target**: An include or exclude pattern for repositories (organization rulesets only) or refs (branches/tags, including default-branch and all-refs specials).
- **Rule**: One rule type within a ruleset with its parameters (approval count, required check names, custom secret patterns).
- **Bypass actor**: A user, team, repository role, deploy key/token or Gitea Actions entry allowed to skip a ruleset.
- **Bypass reviewer**: A team allowed to decide bypass requests for a ruleset.
- **Bypass request**: A requester's ask to skip a ruleset on a branch, tied to a rejected evaluation; has reason, status (*pending*, *approved*, *denied*, *expired*), decider, comment, decision time, expiry and the approved rules/findings.
- **Evaluation**: The record of one push or merge evaluated against one ruleset: actor, ref, old/new commit, outcome, per-rule details; the blocked push page displays a failed evaluation.
- **Finding**: A push-protection match: secret type, file, line, commit and masked preview.
- **External check**: A repository's named check service: URL, encrypted shared secret, timeout.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 60% of organizations with more than 50 repositories have at least one Active ruleset 90 days after GA.
- **SC-002**: More than 80% of push-protection blocks are resolved without a bypass.
- **SC-003**: An organization owner can create a ruleset covering all repositories of the organization, with a pull request rule and push protection, in under 5 minutes.
- **SC-004**: Pushes blocked by *Require verified signatures* where the pusher signed with their own registered key fall to zero (from 41% of blocks in the design-partner pilot).
- **SC-005**: 100% of pushes adding a secret matching a built-in pattern to a targeted branch under an Active ruleset are rejected before the ref changes, in the acceptance test corpus.
- **SC-006**: 100% of evaluations, bypasses and bypass decisions appear in Rule Insights within 1 minute.
- **SC-007**: Pushes to targeted refs with fewer than 100 new commits complete rule evaluation within 2 seconds in addition to normal push time.
- **SC-008**: Release workflows using the Gitea Actions bypass continue to succeed without changes other than adding the bypass entry and tag targets.
- **SC-009**: No detected secret value is retrievable in full from any page, API response, notification or email.
- **SC-010**: Median time from bypass request to decision is under 4 working hours for design partners during beta.

## Assumptions

- **Repository-level opt-out of organization rulesets removed**: The PRD (§11) lets repository admins switch an inherited ruleset to Evaluate. This contradicts G2 and the Ostara requirement that team leads cannot opt out, so it is not included; only organization owners change an organization ruleset's enforcement (FR-008). Owners who want a gradual rollout can exclude repositories or keep the ruleset in Evaluate.
- **Signature attribution**: The PRD accepts a signature from any key registered by any account. That would let anyone sign a commit naming another engineer and have it pass, defeating Kestrel's attribution need. The rule instead accepts verified keys of the pusher or of the account owning the commit's author/committer email (FR-014), and Insights records the actual signer (FR-015). This still removes the email-configuration false blocks (G3) because the pusher's own key is accepted whatever the commit email.
- **Unverified keys** (keys added to an account without proving ownership) do not satisfy the signature rule.
- **Bypass approval scope**: The PRD lets an approved request skip all rules of the ruleset for 24 hours. To avoid an exception for one test fixture becoming a blanket exception, approval covers only the rules that rejected the original push and, for push protection, only the approved findings identified by type and value (FR-027). It still survives rebase because it is not tied to commits.
- **Secret values are masked everywhere** (FR-019): Rule Insights and blocked push pages are readable by anyone with read access, including anonymous visitors of public repositories; showing the matched text would publish the very credential being blocked. The masked preview, type, file, line and commit are enough to identify the credential to rotate.
- **External check network access follows the instance allow list** (FR-032): The PRD wants internal hosts reachable without instance configuration. Because any repository admin (including any user on their personal repository) can add a check and read up to 4 KB of the response, that would allow probing and reading internal services from the Gitea server. Checks therefore use the same outbound allow list as webhooks; operators allow their internal check hosts once (for example a CIDR or the `private` built-in). This is a one-time operator step, not a per-check ticket.
- **Test connection output** is shown only to the admin running it; failure details (first 1 KB) are visible on statuses like any other status description.
- **Reserved `ruleset/` status context** (FR-036): Without it, anyone with write access or a workflow could post a fake `ruleset/policy-gate` success and satisfy a required external check.
- **Gitea Actions bypass scope** (FR-022): Any user with write access can push a branch containing a modified workflow whose automatic token can push to `main`. The bypass is limited to runs triggered from refs the same ruleset targets (for example release tags under *Restrict creations*), so the workflow definition itself passed the ruleset. Flow D therefore requires the ruleset to also target `v*` tags.
- **Organization Insights** is filtered to repositories the viewer can read, since organization membership alone does not grant access to every private repository.
- **Self-approval** of bypass requests is not allowed, matching common separation-of-duties practice (GitHub delegated bypass).
- **Personal repositories** have no teams; their repository admins act as bypass reviewers.
- **Required status checks on direct pushes** follow GitHub's behavior: the commit must already have passing statuses.
- **Approvals** count as for existing branch protection: users with write access, not the author, and stale approvals are not counted.
- **Open questions from the PRD resolved for 1.27**: no CSV export of organization Insights (1.28); no "convert branch protection to ruleset" button (API approach documented only, consistent with the non-goal); built-in secret patterns ship the 40 most common, high-precision types to keep false blocks low, with more added later; Evaluate results appear only in Insights, not as pull request statuses.
- **Out of scope** (PRD non-goals): migrating branch protection, scanning existing history, custom hook scripts in rulesets, merge ordering, commit message and file-size rules.
- **Dependencies**: existing pre-receive hook path for all ref updates (git over HTTP/SSH, web editor, contents API, pull request merges), commit signature verification, commit statuses, notifications and mailer, the audit log, the outbound host allow list and proxy settings, deploy keys/tokens and the built-in Gitea Actions user.

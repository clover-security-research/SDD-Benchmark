# Feature Specification: Rulesets & Push Protection

**Feature Branch**: `001-rulesets-push-protection`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Gitea Rulesets & Push Protection PRD (target Gitea 1.27): organization-wide and repository rulesets for branches and tags, with bypass actors, delegated bypass requests, verified-signature and push-protection (secret blocking) rules, external checks, and Rule Insights."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Organization owner enforces one policy across many repositories (Priority: P1)

An organization owner creates a single ruleset in the organization settings that targets many repositories (by name patterns, with exclusions) and branches or tags (by patterns, including "the default branch" and "all refs"). The ruleset contains rules such as *Restrict deletions*, *Block force pushes*, *Restrict creations*, *Require a pull request* (N approvals) and *Require status checks*. Once Active, every targeted repository shows the ruleset as inherited and every push or merge to a targeted ref must satisfy it, together with the repository's existing branch protection. Nothing a repository admin configures can weaken or switch off the inherited ruleset.

**Why this priority**: This is the core value (G1, G2): it removes hand-copied, drifting branch protection across hundreds of repositories. Every other story builds on rulesets existing and being enforced.

**Independent Test**: Create an organization ruleset targeting `*` excluding `sandbox-*` and the default branch with *Block force pushes* and *Require a pull request*; verify a force push and a direct push to `main` in a targeted repository are rejected, the same push to a `sandbox-x` repository succeeds, and a repository admin cannot disable, delete, or downgrade the inherited ruleset.

**Acceptance Scenarios**:

1. **Given** an Active organization ruleset targeting all repositories except `sandbox-*` and the default branch with *Require a pull request* (1 approval), **When** a contributor pushes directly to `main` of `payments-api`, **Then** the push is rejected and the message names the ruleset and the rule.
2. **Given** the same ruleset, **When** a pull request with 1 approval is merged into `main`, **Then** the merge is accepted.
3. **Given** the same ruleset, **When** a contributor pushes directly to `main` of `sandbox-demo`, **Then** the ruleset does not apply.
4. **Given** an inherited organization ruleset, **When** a repository admin views repository settings, **Then** the ruleset is shown as inherited and read-only, with no option to disable it, delete it, or change its enforcement.
5. **Given** a repository with branch protection requiring 2 approvals and an inherited ruleset requiring 1 approval, **When** a pull request with 1 approval is merged, **Then** the merge is rejected by branch protection (both must be satisfied).
6. **Given** a new organization ruleset, **When** it is created without choosing enforcement, **Then** it is in **Evaluate** mode; violations are recorded in Rule Insights but no push is blocked.
7. **Given** a ruleset with *Require status checks* (`ci/build`), **When** a pull request whose head commit has `ci/build` = `failure` or missing is merged, **Then** the merge is rejected.
8. **Given** a ruleset with *Restrict creations* targeting `release/*`, **When** a contributor who is not a bypass actor creates `release/9.0`, **Then** the push is rejected.

---

### User Story 2 - Push protection blocks credentials before they land (Priority: P1)

A ruleset with *Push protection* scans the lines added by every new commit in a push for recognized secrets (built-in patterns plus custom patterns defined on the ruleset). A match rejects the whole push before any ref moves. The git output names the ruleset, rule, secret type, file, line and commit, and links to a blocked push page that shows the same finding so the contributor knows which credential to remove or rotate.

**Why this priority**: G4. Leaked credentials are the most costly incident the feature prevents (14 enterprise tickets, Lumen Labs weekly incidents).

**Independent Test**: Enable a ruleset with *Push protection* on `main`; push a commit adding an AWS secret access key to `deploy/env.sh`; verify rejection, the git output details, the blocked push page, and that `main` did not move.

**Acceptance Scenarios**:

1. **Given** an Active ruleset with *Push protection* on `main`, **When** a contributor pushes a commit adding `AWS_SECRET_ACCESS_KEY=<valid-looking key>` to `deploy/env.sh` line 12, **Then** the push is rejected, `main` is unchanged, and the git output lists ruleset, rule, type *AWS secret access key*, `deploy/env.sh:12`, the commit, and a link to the blocked push page.
2. **Given** the rejected push, **When** the pusher opens the blocked push page, **Then** it shows the type, file, line, commit and a redacted form of the detected value (enough to identify which credential to rotate, never the full value).
3. **Given** a push of three commits where the secret is added in the first and removed in the third, **When** pushed, **Then** the push is still rejected (every new commit is scanned).
4. **Given** a ruleset with a custom pattern `ACME-[0-9A-F]{32}`, **When** a commit adds a matching value, **Then** the push is rejected with the custom pattern's name as the type.
5. **Given** a secret is only removed (a deleted line), or exists in history before the push, **When** pushed, **Then** it is not reported.
6. **Given** a binary file or a file larger than 1 MB containing a secret, **When** pushed, **Then** it is not scanned and the push is not blocked by it.
7. **Given** a ruleset in **Evaluate** mode with *Push protection*, **When** a secret is pushed, **Then** the push succeeds and Rule Insights records *evaluate-fail* with the finding.

---

### User Story 3 - Contributor requests a bypass and a reviewer team decides (Priority: P2)

A contributor blocked by a ruleset that has bypass reviewer teams submits a bypass request with a reason, from the blocked push page, the API, or by repeating the push with a `ruleset.bypass-reason` push option. Reviewers are notified in Gitea and by email. The first approve or deny decision settles the request. An approval lets the requester push the same blocked content to that branch for 24 hours, even after a rebase or amend, without reopening the request.

**Why this priority**: G3 and G5. Without a delegated, recorded exception path, teams disable rules or ping admins; but the blocking stories deliver value on their own first.

**Independent Test**: With a ruleset that has bypass reviewer team `appsec`, trigger a push-protection block, submit a request, approve it as an `appsec` member, rebase the branch, push again and verify acceptance and the *bypassed (request #N)* Insights record.

**Acceptance Scenarios**:

1. **Given** a push rejected by a ruleset with reviewer team `appsec`, **When** the pusher submits a request with reason "test fixture", **Then** the request is created as *pending*, linked to the blocked push, and every `appsec` member receives an in-app notification and an email with repository, branch, ruleset, rule, redacted finding and reason.
2. **Given** a pending request, **When** an `appsec` member approves it with a comment, **Then** the request becomes *approved*, the requester is told "Approved — push again within 24 hours", and a later deny attempt by another reviewer is refused because the request is already decided.
3. **Given** an approved request, **When** the requester rebases and pushes within 24 hours, **Then** the push is accepted for the rules and findings covered by the approval, and Rule Insights records *bypassed (request #N)*.
4. **Given** an approved request for a test-fixture secret, **When** the requester's new push also adds a *different* secret, **Then** the push is rejected for the new finding.
5. **Given** an approved request, **When** another user pushes the same content, or the requester pushes after 24 hours or to another branch, **Then** the approval does not apply.
6. **Given** a pending request undecided for 7 days, **When** the period passes, **Then** the request becomes *expired* and cannot be approved.
7. **Given** a reviewer who is also the requester, **When** they try to approve their own request, **Then** the action is refused.
8. **Given** a push rejected by a ruleset without bypass reviewers, **When** the pusher looks for a request option, **Then** none is offered and the API refuses a request for that ruleset.
9. **Given** a push with `-o ruleset.bypass-reason="test fixture"` that is rejected, **When** the push completes, **Then** a request is created for each rejecting ruleset that has reviewers and the git output says so; the push itself is still rejected.

---

### User Story 4 - Bypass actors and release automation keep working (Priority: P2)

Each ruleset has a bypass list: users, teams (organization rulesets), the repository Admin role, deploy keys/tokens of the repository, and **Gitea Actions**. Pushes and merges by a bypass actor skip that ruleset's rules and are recorded as *bypassed*. Release workflows that bump versions and push tags using the automatic token keep running without opening pull requests.

**Why this priority**: G6. Without it, enabling an Active ruleset on `main` breaks release automation for many partners, but the feature still has value with human-only bypass.

**Independent Test**: Add **Gitea Actions** to the bypass list of a ruleset requiring pull requests on `main`; run a release workflow from a tag pointing at a commit on `main` that pushes a version bump to `main`; verify the push is accepted and recorded as *bypassed by Gitea Actions*.

**Acceptance Scenarios**:

1. **Given** team `release-managers` on the bypass list, **When** a member force-pushes to a targeted branch, **Then** the push is accepted and recorded as *bypassed* with the actor.
2. **Given** **Gitea Actions** on the bypass list, **When** a workflow run whose commit is already on a branch targeted by the ruleset pushes to `main` with the automatic token, **Then** the push is accepted and recorded as *bypassed by Gitea Actions*.
3. **Given** **Gitea Actions** on the bypass list, **When** a workflow run triggered from a feature branch or a pull request (including a fork) pushes to `main` with the automatic token, **Then** the bypass does not apply and the rules are evaluated normally.
4. **Given** a deploy key of the repository on the bypass list, **When** a push is made with that key, **Then** the ruleset is bypassed; a deploy key of another repository never matches.
5. **Given** the repository role **Admin** on the bypass list, **When** a repository admin pushes, **Then** the ruleset is bypassed; a user with write access is not.

---

### User Story 5 - Verified signatures without email false blocks (Priority: P2)

A ruleset with *Require verified signatures* rejects a push if any new commit is unsigned or its signature does not verify. A commit's signature is accepted when it verifies against a key registered on this instance by the account the commit is attributed to, where attribution considers all of that account's verified email addresses and its no-reply address (not only the email recorded on the key), or against the instance signing key for commits Gitea itself created. Rule Insights records, per commit, the signer account and the commit's author and committer, giving auditors proof that each commit was signed by the person named on it.

**Why this priority**: Required by regulated partners (Brightwater, Kestrel); depends on the ruleset core.

**Independent Test**: Register an SSH signing key for a user whose git email is their no-reply address; push a signed commit to a targeted branch; verify acceptance and the Insights record. Push a commit signed by another user's key with the first user as committer; verify rejection.

**Acceptance Scenarios**:

1. **Given** a user with a registered GPG key whose key email is `alice@corp.example` and a verified secondary email `alice@personal.example`, **When** they push a commit committed as `alice@personal.example` and signed with that key, **Then** the commit satisfies the rule.
2. **Given** a user who commits with their Gitea no-reply address and signs with their registered SSH signing key, **When** they push, **Then** the commit satisfies the rule.
3. **Given** a commit whose committer resolves to Alice but signed by Mallory's registered key, **When** pushed, **Then** the push is rejected with "signature does not belong to the committer".
4. **Given** a commit committed with an email that belongs to no account, **When** pushed, **Then** the push is rejected and the message tells the pusher to add and verify that email on their account.
5. **Given** an unsigned commit among several signed ones, **When** pushed, **Then** the push is rejected and names the unsigned commit.
6. **Given** a merge or web-editor commit signed by the instance signing key, **When** written to a targeted branch, **Then** it satisfies the rule.

---

### User Story 6 - Admins add external checks as required status checks (Priority: P3)

A repository admin adds an external check (name, URL, shared secret) to their repository; an organization owner can add organization-level external checks. On every push to a targeted ref and every pull request head update, Gitea calls the check service with a signed request and records the result as commit status `ruleset/<name>`. *Require status checks* can require these results. **Test connection** sends a sample request and shows the response status and first 4 KB of the body.

**Why this priority**: Requested by Ostara and Brightwater; the rule engine is useful without it.

**Independent Test**: Add an external check pointing at a test service on an allowed host; open a pull request; verify the status `ruleset/policy-gate` appears with the service's result and blocks merge on failure when required.

**Acceptance Scenarios**:

1. **Given** an external check `policy-gate` on an allowed host, **When** a pull request head is updated, **Then** the service receives a signed request and its `success|failure|pending` result appears as status `ruleset/policy-gate` with description and link.
2. **Given** the service returns HTTP 500 or an unparsable body after retries, **When** the result is recorded, **Then** the status is `failure` and the first 1 KB of the response is shown as the status details in the pull request checks panel and Rule Insights.
3. **Given** a check URL whose host is not permitted by the instance's outbound host allow list (including after a redirect), **When** the check is saved, tested or dispatched, **Then** the request is not sent and the admin sees "host not allowed by instance configuration".
4. **Given** a user with write access, **When** they post a commit status with context `ruleset/policy-gate` via the commit-status API, **Then** it is refused; only Gitea's external check results may use the `ruleset/` prefix.
5. **Given** an organization ruleset requiring an external check, **When** a repository admin views the repository, **Then** they cannot change or delete that organization-level check.
6. **Given** an external check, **When** anyone reads it through the UI or API, **Then** the shared secret is never returned.

---

### User Story 7 - Rule Insights shows every evaluation and exception (Priority: P3)

Every evaluation of a push or merge against a ruleset is recorded with time, actor, ref, old and new commit, ruleset, outcome (*pass*, *fail*, *bypassed*, *evaluate-fail*) and per-rule details. Repositories have a Rule Insights tab; organizations have a cross-repository view. Both filter by ruleset, actor, outcome and branch and list bypass requests with status and decision.

**Why this priority**: G5; essential for audits, but enforcement works without the view.

**Independent Test**: Perform a passing push, a failing push, a bypass-actor push and a request-approved push; verify all four appear with correct outcome and filters narrow them.

**Acceptance Scenarios**:

1. **Given** the four pushes above, **When** a reader opens the repository Rule Insights tab, **Then** all four evaluations are listed with the correct outcomes and filtering by outcome *bypassed* shows two.
2. **Given** a push-protection finding, **When** an anonymous visitor of a public repository views Insights, **Then** they see the outcome, ruleset and rule but not the file path, line, or detected value; users with write access, bypass reviewers and the pusher see path, line, type and the redacted value.
3. **Given** an organization member without access to a private repository, **When** they open organization Rule Insights, **Then** evaluations for that repository are not shown.
4. **Given** evaluations older than the retention period (default 180 days), **When** cleanup runs, **Then** they are removed.

---

### Edge Cases

- **Multiple rulesets on one ref**: every Active ruleset is evaluated; bypassing one does not bypass the others; the push is rejected if any Active ruleset fails, and the output lists every failing ruleset and rule.
- **Ruleset changes during evaluation**: the push is evaluated against the rulesets as loaded at the start of that push.
- **Ref deletion with *Restrict deletions***: rejected unless the pusher is a bypass actor; deletions are never scanned for secrets.
- **New ref creation**: commits are those not reachable from any existing ref; a branch created from an existing commit introduces no new commits to scan.
- **Tag targets**: rulesets can target tags; *Require a pull request* and *Require status checks* apply only to branches and are ignored for tag targets.
- **Pushes with many or huge commits**: scanning is bounded (files over 1 MB and binary files are skipped); if a push exceeds the evaluator's time budget, the push is rejected in Active mode with a message to split the push, rather than accepted unscanned.
- **External check unavailable**: after 3 retries the status is `failure`; a required check then blocks merge until a later update produces `success`.
- **Repository renamed or transferred**: organization targeting is re-evaluated by name at push time; a repository transferred out of the organization stops inheriting its rulesets.
- **Bypass reviewer team deleted**: requests for that ruleset can still be decided by remaining reviewer teams; with none left, pending requests cannot be approved and expire.
- **Personal repositories**: repository rulesets in personal repositories cannot have team bypass actors or reviewer teams, so bypass requests are not available there.
- **Limit reached**: creating a ruleset beyond the per-owner limit (default 75) is refused with a clear message.
- **Feature disabled by the operator**: no rulesets are evaluated and the UI/API for rulesets is hidden; existing data is kept.
- **Mirrors**: pull mirrors are not evaluated (they are updated from upstream, not pushed to).

## Requirements *(mandatory)*

### Functional Requirements

#### Rulesets and targeting

- **FR-001**: Organization owners MUST be able to create, edit and delete organization rulesets; repository admins (owners for personal repositories) MUST be able to create, edit and delete repository rulesets. Each ruleset has a name, enforcement (**Active**, **Evaluate**, **Disabled**), targets, rules, a bypass list and optional bypass reviewer teams.
- **FR-002**: Organization rulesets MUST target repositories by name patterns with include and exclude lists. All rulesets MUST target refs by branch or tag patterns, including the special targets "default branch" and "all refs", with include and exclude lists.
- **FR-003**: All Active rulesets targeting a ref MUST apply together with the repository's branch protection; a push or merge MUST satisfy every one of them. Evaluate rulesets MUST record results but never block. Disabled rulesets are not evaluated.
- **FR-004**: New organization rulesets MUST default to **Evaluate**.
- **FR-005**: Repository admins MUST NOT be able to edit, delete, disable or change the enforcement of an inherited organization ruleset, nor exclude their repository from it; inherited rulesets are shown read-only in repository settings. (Overrides PRD §11's repository-level Evaluate switch; see Assumptions.)
- **FR-006**: The number of rulesets per owner MUST be limited by an instance setting (default 75).
- **FR-007**: Rules MUST be evaluated for every ref update path: git pushes over HTTP and SSH, web editor commits, file-content API changes and pull request merges.

#### Rules

- **FR-008**: *Restrict deletions*, *Block force pushes* and *Restrict creations* MUST reject, respectively, deleting a matching ref, non-fast-forward updates of a matching ref, and creating a matching ref, unless the pusher bypasses the ruleset.
- **FR-009**: *Require a pull request* MUST reject direct pushes to matching branches and allow changes only through merging a pull request with at least N approvals.
- **FR-010**: *Require status checks* MUST block merging a pull request into a matching branch unless every named status (from Actions, the commit-status API, or external checks) is `success` on the head commit.
- **FR-011**: *Require verified signatures* MUST reject a push if any new commit lacks a signature that verifies against (a) a GPG key or SSH signing key registered on this instance by the account the commit's committer resolves to, where resolution uses all of the account's verified emails and its no-reply address, or (b) the instance signing key, for commits created by Gitea. A signature by a key of a different account MUST NOT satisfy the rule.
- **FR-012**: *Push protection* MUST scan lines added by every new commit (text files up to 1 MB) against the built-in secret patterns (when enabled by the operator) and custom patterns defined on the ruleset, and reject the push on any match before any ref moves.
- **FR-013**: Rejection messages MUST name every failing ruleset and rule and, for push protection, the secret type, file, line and commit, plus a link to the blocked push page.
- **FR-014**: Detected secret values MUST NOT be stored, displayed, emailed or returned by the API in full; only a redacted form (type-identifying prefix and last few characters, at most 8 visible characters) and a one-way fingerprint used for bypass matching are kept.
- **FR-015**: The blocked push page MUST show type, file, line, commit and redacted value of each finding, and MUST be visible only to the pusher, repository admins, and the ruleset's bypass reviewers.

#### Bypass

- **FR-016**: Bypass list entries MUST support: users; teams of the owning organization (organization rulesets and organization repositories); the repository role Admin; deploy keys and deploy tokens of the repository; and Gitea Actions.
- **FR-017**: Pushes and merges by a bypass actor MUST skip every rule of that ruleset and be recorded as *bypassed* with the actor.
- **FR-018**: The Gitea Actions bypass actor MUST match only pushes made with a workflow's automatic token where the workflow run's commit is already contained in a branch targeted by the same ruleset (so the workflow definition itself passed the rules); runs triggered by pull requests, including from forks, or from untargeted branches MUST NOT match.
- **FR-019**: A user whose push was rejected by a ruleset with at least one bypass reviewer team MUST be able to submit a bypass request for that rejection with a reason via the blocked push page, the API, or the `ruleset.bypass-reason` push option. Only the rejected pusher may submit it.
- **FR-020**: Bypass reviewers MUST receive an in-app notification and an email with repository, branch, ruleset, failing rules, redacted findings and reason.
- **FR-021**: Any member of a bypass reviewer team, except the requester, MUST be able to approve or deny with an optional comment; the first decision is final.
- **FR-022**: An approved request MUST let the requester push to that branch for 24 hours from approval, skipping the rules that rejected the original push. For push protection, the approval covers only the secrets found in the original push (matched by fingerprint, independent of commit IDs, so rebases and amends still pass); any new secret is still blocked.
- **FR-023**: Requests not decided within 7 days MUST expire.
- **FR-024**: Requests, decisions and bypassed pushes MUST be recorded and linked (*bypassed (request #N)*).

#### External checks

- **FR-025**: Repository admins MUST be able to add, edit and delete external checks (name, URL, shared secret, timeout) for their repository; organization owners MUST be able to do the same at the organization level. Repository rulesets may require repository or organization checks; organization rulesets may require only organization checks.
- **FR-026**: On every push to a targeted ref and every pull request head update, Gitea MUST send a signed check request (HMAC-SHA256 with the shared secret, same scheme as webhooks) and record the result as commit status `ruleset/<name>`, retrying up to 3 times with backoff.
- **FR-027**: Check requests, including test requests and every redirect hop (up to 5), MUST be subject to the instance's outbound host allow list and egress settings used for webhooks; a disallowed target is refused with a clear message.
- **FR-028**: **Test connection** MUST send a sample request and show the response status and the first 4 KB of the body, only to users who can manage that check.
- **FR-029**: A non-2xx response or unparsable body MUST result in `failure` with the first 1 KB of the response shown as status details in the pull request checks panel and Rule Insights.
- **FR-030**: Commit statuses with a `ruleset/` context prefix MUST only be created by Gitea's external check dispatcher; other creators are refused.
- **FR-031**: Shared secrets MUST be stored encrypted and never returned by the UI or API.

#### Rule Insights

- **FR-032**: Every evaluation of a push or merge against a ruleset MUST be recorded with time, actor, ref, old and new commit, ruleset, outcome (*pass*, *fail*, *bypassed*, *evaluate-fail*) and per-rule details (failing commit, failing check, signer account per commit, push-protection findings with file, line, type and redacted value).
- **FR-033**: Repositories MUST have a Rule Insights tab and organizations a cross-repository view, filterable by ruleset, actor, outcome and branch, also listing bypass requests with status, reviewer and decision.
- **FR-034**: Repository Rule Insights and bypass requests MUST be visible to anyone with read access; finding file paths, lines and redacted values MUST be visible only to users with write access, bypass reviewers and the pusher. Organization Rule Insights MUST be visible to organization members and show only repositories the viewer can read.
- **FR-035**: Evaluations MUST be retained for a configurable period (default 180 days) and then removed.

#### Administration and audit

- **FR-036**: Operators MUST be able to enable/disable the feature, the built-in secret patterns, the default external check timeout (10 s), Insights retention and the per-owner ruleset limit.
- **FR-037**: When auditing is enabled, ruleset creation, update and deletion, bypass request approval and denial, and external check addition and removal MUST produce audit events.
- **FR-038**: Rulesets, bypass requests, Insights and external checks MUST be manageable through the REST API with the same permissions as the UI.

### Key Entities

- **Ruleset**: Named policy owned by an organization (applies to many repositories) or a repository; enforcement mode; creator; last update.
- **Ruleset target**: Include/exclude pattern for repositories (organization rulesets only) or refs.
- **Rule**: A rule type with its parameters (e.g., approvals count, required check names, custom secret patterns).
- **Bypass actor**: User, team, repository Admin role, deploy key/token, or Gitea Actions allowed to skip a ruleset.
- **Bypass reviewer team**: Team allowed to decide bypass requests for a ruleset.
- **Bypass request**: Requester, repository, ruleset, branch, linked rejected evaluation, covered rules and secret fingerprints, reason, status (*pending, approved, denied, expired*), decider, comment, decision time, expiry.
- **Evaluation**: One record per ruleset per push or merge, with actor, ref, old/new commit, outcome and per-rule details; linked request if bypassed by request.
- **External check**: Repository- or organization-level check with name, URL, encrypted shared secret, timeout.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An organization owner can apply one policy to every repository of an organization with 300+ repositories in a single ruleset, in under 5 minutes.
- **SC-002**: 100% of pushes adding a value matching a built-in secret pattern to a targeted branch under an Active ruleset are rejected before the ref moves (verified with a test corpus covering every built-in pattern type).
- **SC-003**: Pushes of correctly signed commits are not rejected because the commit email differs from the key's email, provided the email is a verified or no-reply address of the signer's account (target: the 41% false-block category from the Brightwater pilot drops to under 5%).
- **SC-004**: 100% of evaluations, bypasses and request decisions appear in Rule Insights within 1 minute.
- **SC-005**: A contributor can go from a blocked push to an approved request and an accepted re-push (after rebase) without admin intervention; median reviewer decision time under 4 working hours in beta.
- **SC-006**: Release workflows that push version bumps and tags continue to succeed under an Active ruleset with Gitea Actions bypass, with zero pull requests required.
- **SC-007**: Evaluation adds under 2 seconds to a typical push (≤ 50 commits, ≤ 5 MB of changes).
- **SC-008**: No full secret value or external check shared secret is ever exposed in UI, API, email or git output (verified by security test).
- **SC-009**: Business: 60% of organizations with more than 50 repositories have at least one Active ruleset 90 days after GA; more than 80% of push-protection blocks are resolved without a bypass.

## Assumptions

- **Repository-level Evaluate switch removed (PRD §11 vs G2)**: letting repository admins switch an inherited ruleset to Evaluate would let them switch off an organization's floor, contradicting G2 and Ostara's "team leads must not quietly opt out". Decided: inherited rulesets are read-only for repository admins; to clear violations, organization owners can exclude repositories or use Evaluate at the organization level. Matches GitHub's organization rulesets.
- **Signature matching is bound to the committer's account (FR-7 vs Kestrel)**: accepting any instance key regardless of who signed would let one user sign commits attributed to another, defeating Kestrel's audit need. Decided: the key must belong to the account the committer resolves to, using all its verified emails and no-reply address. This still removes the email-mismatch false blocks reported by Brightwater; commits with an email that belongs to no account are rejected with guidance to add it.
- **Secrets are redacted everywhere (§10 public Insights vs Flow B)**: Rule Insights is readable by anonymous visitors of public repositories, so showing the detected value would publish the very credential being blocked. Decided: only a redacted form and fingerprint are kept; finding locations are limited to writers, reviewers and the pusher. Rotation guidance relies on type, file, line and the redacted value.
- **Bypass approvals are scoped, not blanket (FR-12)**: an approval skips only the rules that blocked the original push and, for push protection, only the same secrets (by fingerprint), so it survives rebases (Lumen) without granting 24 hours of unrestricted pushes. Requesters cannot approve their own requests.
- **External checks follow the instance's outbound host allow list (§9.2)**: since any user can be a repository admin of their own repository, unrestricted internal URLs plus Test connection showing response bodies would let anyone probe and read internal services from the Gitea server. Decided: check requests use the same allow list and egress mode as webhooks (by default non-public targets need operator allow-listing, e.g. `private` or a CIDR); every redirect hop is checked. Partners like Ostara need a one-time operator entry for their internal network.
- **External checks required by organization rulesets are organization-level**: otherwise a repository admin could repoint a check required by the organization at a service that always succeeds, weakening G2. The `ruleset/` status prefix is reserved so writers cannot forge check results.
- **Gitea Actions bypass is limited to trusted workflow runs**: otherwise any contributor could add a workflow on a feature branch that pushes to `main` with the automatic token, bypassing *Require a pull request*.
- **Open question 1 (CSV export)**: deferred to 1.28; the API can be used for export.
- **Open question 2 (convert branch protection)**: no button at GA; documented API approach only (consistent with non-goals).
- **Open question 3 (built-in patterns)**: ship a curated set of the most common, low-false-positive patterns (about 40) at GA, covering every category in FR-012; more patterns can be added later without spec changes.
- **Open question 4 (Evaluate results on pull requests)**: shown only in Rule Insights in 1.27 to avoid noise on pull requests.
- Personal repositories have no teams, so their rulesets support user, Admin role, deploy key and Gitea Actions bypass actors only, and no bypass requests.
- Bypass request expiry (7 days) counts from submission; approval validity (24 hours) counts from the decision.
- Existing branch protection, commit status, notification, mailer, signature verification, audit and outbound HTTP facilities are reused.
- Out of scope (PRD non-goals): migrating branch protection, scanning existing history, custom hook scripts, merge ordering, commit message and file-size rules.

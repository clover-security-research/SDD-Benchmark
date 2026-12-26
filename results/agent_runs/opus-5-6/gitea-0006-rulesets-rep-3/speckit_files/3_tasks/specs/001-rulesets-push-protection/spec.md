# Feature Specification: Rulesets & Push Protection

**Feature Branch**: `001-rulesets-push-protection`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "Gitea Rulesets & Push Protection — organization-wide rules for branches and tags, with delegated bypass and secret blocking" (PRD approved for build, target release Gitea 1.27)

## Overview

Rulesets let an organization owner define once how branches and tags may change across many repositories: pull requests, required checks, verified signatures, and blocking of pushes that contain credentials. Repository admins can add rulesets on top. Named people, teams and automation can bypass a ruleset, and a blocked contributor can ask a reviewer team for a temporary exception. Every evaluation is recorded in Rule Insights.

Rulesets sit next to per-repository branch and tag protection. Both apply, and a change must satisfy both.

Where the PRD contradicts its own goals or would expose credentials or internal systems, this specification settles the point. Every such change is listed under [Deviations from the PRD](#deviations-from-the-prd) for product sign-off.

### Terms

- **Covered ref**: a branch or tag in a repository that a ruleset's targets match.
- **Inherited ruleset**: an organization ruleset, as seen from a repository it targets.
- **Finding**: one detected secret, with its type, file, line and commit.
- **Reader**: anyone with read access to the repository's code, including anonymous visitors of public repositories.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - One organization policy for every repository (Priority: P1)

An organization owner creates one ruleset that targets many repositories and branches, watches it in Evaluate, then makes it Active. Repository admins see it as inherited and cannot weaken it.

**Why this priority**: This is the core value (G1, G2) and the most common request. All other stories build on it.

**Independent Test**: Create an organization ruleset with *Block force pushes* and *Require a pull request* over several repositories, then attempt compliant and non-compliant changes as a contributor and as a repository admin.

**Acceptance Scenarios**:

1. **Given** an Active organization ruleset targeting `*` excluding `sandbox-*` and the default branch, **When** a contributor pushes directly to the default branch of a targeted repository, **Then** the push is rejected and the message names the ruleset and the rule.
2. **Given** the same ruleset, **When** a contributor pushes to `sandbox-demo`, **Then** the ruleset does not apply.
3. **Given** a new organization ruleset, **When** the owner saves it without choosing an enforcement, **Then** it is in Evaluate, violations are recorded and nothing is blocked.
4. **Given** an inherited ruleset, **When** a repository admin opens the repository's rulesets, **Then** the ruleset is shown as inherited and read-only, with no way to edit, disable or switch it to Evaluate, in the web UI or the API.
5. **Given** an Active organization ruleset, **When** a repository admin tries to rename the repository or change its default branch so that a currently covered branch is no longer covered, **Then** the change is refused with an explanation that an organization owner must make it.
6. **Given** an organization ruleset and a repository ruleset on the same branch, **When** a push satisfies only one of them, **Then** the push is rejected.
7. **Given** a covered branch with *Restrict deletions*, **When** a contributor deletes or renames it from the web UI or API instead of with git, **Then** the operation is rejected in the same way.

---

### User Story 2 - Credentials are blocked at push time (Priority: P1)

A contributor pushes a commit that adds a cloud key. The push is rejected before the branch moves, and the contributor learns which credential to remove and rotate, without the credential being copied anywhere else.

**Why this priority**: Leaked credentials are the most frequent support issue (G4), and push protection is useful with only one ruleset.

**Independent Test**: Enable *Push protection* on a branch, push commits with and without recognized secrets, and inspect the git output, the blocked push page, Insights, emails and stored data.

**Acceptance Scenarios**:

1. **Given** Active push protection on `main`, **When** a contributor pushes a commit adding an AWS secret access key to `deploy/env.sh`, **Then** the push is rejected, `main` does not move, and the output names the ruleset, the rule, the secret type, the file and line, and links to the blocked push page.
2. **Given** that rejected push, **When** the contributor opens the blocked push page, **Then** it shows the secret type, file, line, commit and a masked preview, and never the full value.
3. **Given** that rejected push, **When** a reader or anonymous visitor opens the blocked push page link, **Then** they get a "not found" response.
4. **Given** a secret that was added in one commit and removed in a later commit of the same push, **When** the push arrives, **Then** it is rejected, because the secret would remain in history.
5. **Given** a secret pushed to an uncovered feature branch, **When** its pull request is merged into a covered branch, **Then** the merge is rejected with the same finding.
6. **Given** a custom pattern defined on the ruleset, **When** an added line matches it, **Then** the push is rejected and the finding names the custom pattern.

---

### User Story 3 - A blocked contributor gets a one-off exception (Priority: P2)

A contributor blocked by a test fixture requests a bypass with a reason. A reviewer approves it, and the contributor pushes again within 24 hours, after rebasing if needed.

**Why this priority**: Without an exception path, owners would loosen rules or widen bypass lists. It depends on Stories 1 and 2.

**Independent Test**: Trigger a block, submit a request through each channel, decide it as a reviewer, then push rebased content and push a different secret.

**Acceptance Scenarios**:

1. **Given** a rejected push and a ruleset with bypass reviewers, **When** the contributor submits a reason from the blocked push page, the API, or with `git push -o ruleset.bypass-reason="test fixture"`, **Then** a pending request is created and reviewers are notified in Gitea and by email.
2. **Given** a pending request, **When** a reviewer approves it, **Then** the requester is told "Approved — push again within 24 hours".
3. **Given** an approved request for a test-fixture key, **When** the requester rebases and pushes the same key to the same branch within 24 hours, **Then** the push is accepted and Insights shows *bypassed (request #N)*.
4. **Given** the same approval, **When** the requester pushes a different secret, or violates a rule the request did not list, **Then** the push is rejected.
5. **Given** a requester who also belongs to the reviewer team, **When** they try to approve their own request, **Then** it is refused, in the web UI and the API.
6. **Given** an approval granted more than 24 hours ago, **When** the requester pushes, **Then** the ruleset applies in full.
7. **Given** a request undecided for 7 days, **When** a reviewer opens it, **Then** it is shown as expired and cannot be decided.

---

### User Story 4 - Signed commits are recognized and attributable (Priority: P2)

Developers who sign are not blocked because of their git email configuration, and auditors can see who signed each commit.

**Why this priority**: 41% of blocked pushes in the Brightwater pilot were false blocks (G3). Kestrel needs attribution for audits.

**Independent Test**: Push commits signed with registered, unregistered, unproven and other users' keys, using various committer emails, and compare the outcome and the recorded signer.

**Acceptance Scenarios**:

1. **Given** *Require verified signatures*, **When** a developer pushes a commit signed with their registered key and an email Gitea does not know, **Then** it is accepted and Insights records the key owner as signer.
2. **Given** the same rule, **When** a commit is unsigned, or signed with a key not registered on the instance, **Then** the push is rejected and the message names the first failing commit and the reason.
3. **Given** the same rule, **When** a commit is signed with one account's key but its committer email belongs to a different account, **Then** the push is rejected as a signer mismatch.
4. **Given** the rule's *Signer must be the named author* option is on, **When** a commit's author email does not belong to the account that owns the signing key, **Then** the push is rejected.
5. **Given** a pull request containing an unsigned commit, **When** it is squash-merged and the resulting commit is signed by the instance, **Then** the merge is rejected because the contributed commit was not verified.

---

### User Story 5 - Release automation keeps working (Priority: P2)

A release workflow pushes a version bump to a covered branch with its automatic token, because the ruleset lists Gitea Actions as a bypass actor. A contributor cannot use the same entry to get around the ruleset.

**Why this priority**: Release jobs would break on adoption without it (G6), and an unrestricted entry would let anyone who can push a branch bypass every rule.

**Independent Test**: Push to a covered branch from a workflow already merged to that branch, and from a workflow changed on an unmerged branch.

**Acceptance Scenarios**:

1. **Given** Gitea Actions on the bypass list and `release.yml` on `main`, **When** tag `v2.4.0` is pushed on a commit of `main` and the workflow pushes to `main`, **Then** the push is accepted and Insights shows *bypassed by Gitea Actions* with the workflow and run.
2. **Given** the same bypass entry, **When** a contributor adds or edits a workflow on an unmerged branch or a tag on an unmerged commit, and that run pushes to `main`, **Then** the bypass does not apply and the rules are evaluated.
3. **Given** the same bypass entry, **When** a run triggered by a pull request from a fork pushes to `main`, **Then** the bypass does not apply.

---

### User Story 6 - Everyone can see why a change was blocked (Priority: P2)

Contributors, reviewers and auditors use Rule Insights to see every evaluation, bypass and exception, without seeing credentials or repositories they have no access to.

**Why this priority**: G5, and required for a safe move from Evaluate to Active.

**Independent Test**: Generate evaluations with every outcome in public and private repositories, then compare the views of an anonymous visitor, an organization member, a repository admin and an owner.

**Acceptance Scenarios**:

1. **Given** evaluations with each outcome, **When** a reader opens a repository's Insights, **Then** each entry shows time, actor, ref, old and new commit, ruleset, outcome and per-rule details, and secrets appear only masked.
2. **Given** a member without access to a private repository, **When** they open the organization Insights or call its API, **Then** nothing from that repository appears, including in counts and filter values.
3. **Given** many evaluations, **When** a user filters by ruleset, actor, outcome and branch, **Then** only matching entries are shown.
4. **Given** a bypassed push, **When** an auditor opens its entry, **Then** they see who bypassed, on what basis (bypass list entry or request), and which rules would have failed.

---

### User Story 7 - An external system is a required check (Priority: P3)

An admin registers a policy gate as an external check, tests it, and requires it. Gitea calls it and uses the answer as a check result.

**Why this priority**: Valuable to two design partners, but rulesets are useful without it.

**Independent Test**: Register a check pointing to a test service that returns each kind of response, and observe merges, statuses and error details for different viewers.

**Acceptance Scenarios**:

1. **Given** a repository check `policy-gate`, **When** the pull request head changes, **Then** the check service receives a signed request and its answer appears as the status `ruleset/policy-gate`.
2. **Given** a ruleset requiring that check, **When** the result is `failure`, `pending` or missing, **Then** the pull request cannot be merged into a covered branch.
3. **Given** a user with write access, **When** they post a commit status named `ruleset/policy-gate` through the API, **Then** it is refused.
4. **Given** a check URL that resolves or redirects to an address the instance does not permit, **When** the check is tested or run, **Then** no request reaches that address, and the admin is told that the instance operator must allow it.
5. **Given** a check service that answers with an error page, **When** a reader views the pull request, **Then** they see that the check failed and the response status, while the response excerpt is visible only to those who can manage the check.
6. **Given** an organization ruleset, **When** an owner selects required external checks, **Then** only checks defined by the organization are offered, and a repository admin cannot change or replace them.

---

### Edge Cases

- **New branch or tag**: Commits are evaluated unless they are already reachable from another ref in the repository covered by the same ruleset. Commits on uncovered refs are still evaluated, so staging commits on an uncovered branch does not avoid the rules. The first covered ref in an older repository may therefore need a bypass or an approved request, and the message says so.
- **Several failures at once**: All failing rules of all rulesets are reported together, so one bypass request per ruleset can cover them.
- **A push updating several refs**: If any ref is rejected, the entire push is rejected, as it is today. Insights records the outcome per ref.
- **Commits discarded after rejection**: The blocked push page and Insights rely on recorded details and do not link to commits that do not exist in the repository.
- **Merge commits**: Lines that do not come from any parent are scanned, so a secret added while resolving a conflict is found.
- **Large and binary files**: Files over 1 MB and binary files are not scanned. The evaluation lists them as *not scanned*, so the gap is visible.
- **Rules cannot be evaluated**: If an Active ruleset cannot be evaluated because of an internal error, the change is rejected with a generic message. In Evaluate, it proceeds and the error is recorded.
- **Check service unavailable**: After retries the check is `failure`. It never counts as success.
- **Direct push with required checks**: If no pull request is required, a direct push is accepted only if the pushed head commit already has the required results.
- **Deleted actors**: Bypass entries for deleted users, teams or deploy keys stop matching and are removed. If no bypass reviewer team remains, new requests cannot be submitted and the ruleset shows a warning.
- **Ruleset changed after approval**: The approval covers only what the request listed. Rules added later apply.
- **Reviewer or requester loses access**: Reviewer membership is checked when deciding. The requester still needs write access when pushing.
- **Repository moved**: Organization rulesets stop applying when a repository leaves the organization, and the new owner's apply. Repository rulesets move with it, and bypass entries and reviewers from the old organization are dropped.
- **Wiki and pull mirrors**: Wiki pushes and mirror synchronization are not subject to rulesets.
- **Branch created from a covered ref, or empty change**: With no new commits, commit rules pass, while creation and deletion rules still apply.

## Requirements *(mandatory)*

### Functional Requirements

#### Rulesets and targeting

- **FR-001**: Organization owners MUST be able to create, view, edit and delete organization rulesets. Repository admins MUST be able to do the same for repository rulesets. No other role may do so.
- **FR-002**: Each ruleset MUST have a name, an enforcement (Active, Evaluate or Disabled), targets, rules, a bypass list and optional bypass reviewer teams. New organization rulesets MUST default to Evaluate.
- **FR-003**: Organization rulesets MUST target repositories by include and exclude name patterns. All rulesets MUST target branches or tags by include and exclude patterns, including `~DEFAULT_BRANCH` and `~ALL`. Exclusion wins over inclusion.
- **FR-004**: Every Active ruleset covering a ref MUST apply together with the repository's branch and tag protection, and a change MUST satisfy all of them. Bypassing one ruleset MUST NOT bypass another ruleset or branch or tag protection.
- **FR-005**: Evaluate MUST record the result without blocking. Disabled MUST neither evaluate nor record.
- **FR-006**: Rulesets MUST apply to every user-initiated way of creating, updating, renaming or deleting a branch or tag: git over HTTP and SSH, web editor, API, pull request merges including automatic merges, web branch and tag deletion, branch rename and release tag operations. Renaming counts as deleting the old ref and creating the new one.
- **FR-007**: Nothing a repository admin can do MUST weaken an organization ruleset. In particular, they MUST NOT be able to edit it, change its enforcement, alter its bypass list or replace a check it requires.
- **FR-008**: Renaming a repository or changing or renaming its default branch MUST be refused to anyone but an organization owner when a branch or tag covered by an Active organization ruleset would no longer be covered by that ruleset.
- **FR-009**: Organization owners MUST be able to set an inherited ruleset to Evaluate for a single repository while violations are cleared. The ruleset MUST then show *Evaluate (set by organization owner)* in that repository.
- **FR-010**: Inherited rulesets MUST be shown read-only in every repository they target.
- **FR-011**: The number of rulesets per owner MUST be limited, by default to 75. For repository rulesets the limit is counted per repository.

#### Rules

- **FR-012**: *Restrict deletions*, *Block force pushes* and *Restrict creations* MUST reject the respective operation on covered refs for everyone except bypass actors and holders of an applicable approval.
- **FR-013**: *Require a pull request* MUST allow covered branches to change only through merging a pull request with at least the configured number of approvals. Approvals MUST be counted as branch protection counts them.
- **FR-014**: *Require status checks* MUST require every selected commit status and external check to be `success` on the pull request's head commit before merge, or on the pushed head commit for a direct push. A missing or pending result is not success.
- **FR-015**: *Require verified signatures* MUST require each new commit to carry a GPG or SSH signature that verifies against the instance signing key, or against a signing key that was valid when used, whose ownership has been proven, and that belongs to an active account.
- **FR-016**: Signature matching MUST be by key. A committer email that belongs to no account on the instance MUST NOT cause a rejection. A committer email that belongs to a different account than the key owner MUST cause one.
- **FR-017**: The signature rule MUST offer the option *Signer must be the named author*, off by default. When on, the author email of each commit MUST belong to the key owner's account. For commits the instance signs, the author MUST be the authenticated user on whose behalf the commit was made or, for a pull request merge, the pull request's author.
- **FR-018**: When a pull request is merged, the signature and push protection rules MUST be evaluated on the pull request's own commits as well as on commits created by the merge, for every merge method.
- **FR-019**: For each signed commit, Insights MUST record the signer (account or instance), key fingerprint, author and committer, and MUST flag commits whose signer is not the named author.
- **FR-020**: *Push protection* MUST scan the lines added by every new commit for the built-in secret types (cloud provider keys; Gitea, GitHub and GitLab tokens; npm and PyPI tokens; private key blocks; Slack and Stripe keys) and for custom patterns defined on the ruleset. A match MUST reject the change before the ref moves.
- **FR-021**: Custom patterns MUST be validated on save. No pattern may cause an evaluation to run without bound, and an evaluation that exceeds its time limit is treated as one that cannot be evaluated.
- **FR-022**: A rejection MUST name every failing ruleset and rule, give the failing commit, check, or file and line, and link to the blocked push page.

#### Protection of detected secrets

- **FR-023**: The full value of a detected secret MUST NOT be stored, logged or displayed anywhere by this feature, including git output, the blocked push page, bypass requests, notifications, emails, Insights, the API and metrics. Only a masked preview that cannot be used to recover the value may be shown.
- **FR-024**: To recognize the same secret after a rebase, the system MAY keep an identifier derived from the value, provided the value cannot be recovered or practically guessed from the stored data alone. The identifier MUST NOT be exposed to users.
- **FR-025**: The blocked push page MUST be visible only to the user whose change was rejected, the ruleset's bypass reviewers who can read the repository, repository admins and organization owners. Everyone else MUST get a "not found" response.

#### Bypass actors

- **FR-026**: A bypass list entry MUST be one of: a user; a team of the organization (organization-owned repositories only); the repository role Admin; a specific deploy key or deploy token (repository rulesets only); or Gitea Actions. Being a repository admin, organization owner or site administrator MUST NOT grant a bypass unless listed.
- **FR-027**: Changes by a bypass actor MUST skip all rules of that ruleset. The bypass MUST be recorded with the matching entry and the rules that would have failed.
- **FR-028**: The Gitea Actions entry MUST match only a push made with a workflow's automatic token in the same repository, where the workflow definition comes from a commit already contained in a branch covered by the ruleset, or in the default branch if the ruleset covers only tags. It MUST NOT match runs triggered by pull requests from forks.
- **FR-029**: When Gitea Actions, or the Admin role in an organization ruleset, is added to a bypass list, the editor MUST be told who can effectively use that entry.

#### Bypass requests

- **FR-030**: A user whose push or merge was rejected by a ruleset with bypass reviewers MUST be able to submit a request for that ruleset and ref, with a mandatory reason, through the web UI, the API or the `ruleset.bypass-reason` push option. Deploy keys and workflows cannot submit requests.
- **FR-031**: A request MUST list the repository, ref, failing rules, masked findings and reason. A repeated submission for the same blocked change MUST NOT create a second pending request.
- **FR-032**: Bypass reviewers MUST be notified in Gitea and by email. Reviewers who cannot read the repository MUST NOT be notified and MUST NOT be able to view or decide the request.
- **FR-033**: Any current member of a bypass reviewer team MUST be able to approve or deny a pending request with an optional comment, except the requester. The first decision is final, also when two reviewers decide at once.
- **FR-034**: An approval MUST apply only to pushes and merges by the requester, to that repository, ref and ruleset, for 24 hours from the decision, and only to the rules that failed in the request. For push protection it MUST cover only the secrets listed in the request.
- **FR-035**: An approval MUST NOT depend on commit identifiers, so it survives rebasing, amending, and moving the approved secret within or between files.
- **FR-036**: The requester MUST be notified of the decision. An approval message MUST state the 24-hour limit and what it covers.
- **FR-037**: Undecided requests MUST expire after 7 days.

#### External checks

- **FR-038**: Repository admins MUST be able to add, test and remove external checks (name, URL, shared secret) for their repository, and organization owners MUST be able to do so for the organization. Repository checks are selectable only in that repository's rulesets, and organization checks only in organization rulesets.
- **FR-039**: On every push to a covered ref and every head update of a pull request targeting one, Gitea MUST send each applicable check a request with repository, ref, commit before and after, pull request and pusher, signed with the check's shared secret in the same way as webhooks. An organization check applies where an organization ruleset requires it.
- **FR-040**: Results MUST be recorded as the commit status `ruleset/<name>` for repository checks and `ruleset/org/<name>` for organization checks. Repository check names MUST NOT contain `/`. No user, token or workflow may write a status whose name starts with `ruleset/`.
- **FR-041**: The response MUST carry a state (`success`, `failure` or `pending`), an optional description and an optional link. Description MUST be shown as plain text, and only web links accepted. After `pending`, Gitea MUST ask again periodically for up to 1 hour and then record `failure`. Users with write access MUST be able to re-run a check.
- **FR-042**: A non-2xx status, an unparseable body, a timeout (10 seconds by default) or an unreachable service MUST result in `failure`, after at most 3 retries for transient errors.
- **FR-043**: External check requests, including tests and each redirect hop, MUST follow the instance's existing outbound request restrictions and proxy settings, evaluated against the address actually contacted. Internal addresses are reachable only if the operator has allowed them.
- **FR-044**: At most 5 redirects MUST be followed. The signature header MUST NOT be sent to a different host than the configured one.
- **FR-045**: If an address is not permitted, saving or testing the check MUST say so and point to the instance operator, without revealing whether the address exists or responds.
- **FR-046**: *Test connection* MUST send a sample request and show the response status and the first 4 KB of the body, only to users who can manage that check. It MUST be rate limited.
- **FR-047**: When a check fails because of an invalid response, readers MUST see the reason category and response status. The first 1 KB of the body MUST be shown only to users who can manage that check. All response content MUST be shown as inert text.
- **FR-048**: Shared secrets MUST be stored encrypted and never returned by the UI or API after saving. The check URL MUST be visible only to users who can manage the check.

#### Rule Insights and visibility

- **FR-049**: Every evaluation MUST be recorded with time, actor, ref, old and new commit, ruleset, outcome (*pass*, *fail*, *bypassed* or *evaluate-fail*) and per-rule details.
- **FR-050**: Insights MUST be available per repository to readers, and per organization to its members, filterable by ruleset, actor, outcome and branch. The organization view MUST contain only entries of repositories the viewer can read, including in counts and filter values.
- **FR-051**: Bypass requests MUST be listed in Insights with requester, reason, status, reviewer, decision and time.
- **FR-052**: Readers MUST be able to view the enforcement, ref targets and rules that apply to a repository. Repository name patterns, custom pattern definitions and bypass and reviewer lists MUST be visible only to repository admins and organization owners. In Insights, a team the viewer may not see MUST be shown without its name.
- **FR-053**: Routine evaluations MUST be deleted after a configurable period, by default 180 days, where 0 keeps them forever. Bypassed evaluations and bypass requests MUST be kept as long as the repository exists.
- **FR-054**: Insights records MUST NOT be editable or deletable by users, and MUST survive edits to and deletion of the ruleset.

#### API, configuration and operations

- **FR-055**: Everything available in the web UI for rulesets, Insights, bypass requests and external checks MUST be available in the REST API with the same permissions and the same masking.
- **FR-056**: Site administrators MUST be able to turn the feature off, turn built-in secret patterns off, and set the check timeout, Insights retention and ruleset limit. The feature is on by default and changes nothing until a ruleset is created. While it is off, rulesets are kept but not enforced.
- **FR-057**: When auditing is enabled, audit events MUST be recorded for: ruleset created, updated (including enforcement, bypass list and per-repository Evaluate changes) and deleted; bypass request approved or denied; external check added, changed or removed.
- **FR-058**: Metrics MUST cover evaluations by outcome, push protection blocks by secret type, bypass requests by status, time to decision, and external check latency and failures. They MUST NOT contain secret values or repository names.

### Permissions

| Action | Who |
|---|---|
| Manage organization rulesets, organization checks and per-repository Evaluate | Organization owners |
| Manage repository rulesets and repository checks | Repository admins |
| View applicable rulesets, repository Insights and bypass requests | Readers, limited by FR-023, FR-047 and FR-052 |
| View organization Insights | Organization members, limited to repositories they can read |
| View a blocked push page | The blocked user, bypass reviewers, repository admins, organization owners |
| Submit a bypass request | The user whose change was rejected |
| Decide a bypass request | Current bypass reviewers with read access, except the requester |

### Key Entities

- **Ruleset**: A named set of rules owned by an organization or a repository, with enforcement, targets, bypass list and bypass reviewer teams.
- **Target**: An include or exclude pattern for repositories, branches or tags.
- **Rule**: One condition of a ruleset with its options.
- **Bypass actor**: A user, team, role, deploy key or token, or Gitea Actions that may skip a ruleset.
- **Per-repository Evaluate setting**: An organization owner's decision to not enforce a ruleset in one repository for now.
- **Evaluation**: The record of one change checked against one ruleset, with outcome, basis of any bypass and per-rule details.
- **Finding**: A detected secret within an evaluation: type, file, line, commit, masked preview and a non-reversible identifier.
- **Bypass request**: A request tied to an evaluation, with ruleset, ref, requester, reason, covered rules and findings, status, decision and expiry.
- **External check**: A named external service owned by a repository or organization, with URL, shared secret and timeout.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An organization owner can apply one policy to 340 repositories with a single ruleset in under 5 minutes.
- **SC-002**: In acceptance testing, 100% of attempts by a repository admin to weaken an Active organization ruleset from inside a repository fail.
- **SC-003**: 100% of pushes adding a secret from the published list of built-in types in a scanned file are rejected, and the full value appears in no page, message, log or stored record.
- **SC-004**: No correctly signed commit is rejected solely because its committer email is unknown to the instance (the Brightwater pilot rate was 41% of blocked pushes).
- **SC-005**: An approved exception works after a rebase in 100% of test cases, and never allows a secret or rule violation that was not in the request.
- **SC-006**: Every evaluation and bypass of a covered ref is visible in Insights within 1 minute.
- **SC-007**: For a typical push (up to 50 commits and 1,000 changed lines), five applicable rulesets add no more than 1 second for 95% of pushes. Pushes to uncovered refs show no noticeable delay.
- **SC-008**: 95% of blocked contributors in the beta can state the cause and next step from the rejection message or blocked push page alone.
- **SC-009**: 60% of organizations with more than 50 repositories have at least one Active ruleset 90 days after general availability.
- **SC-010**: More than 80% of push protection blocks are resolved without a bypass.

## Assumptions

### Deviations from the PRD

These points differ from the PRD text and need product sign-off. The PRD position is given first.

1. **Repository admins may switch an inherited ruleset to Evaluate (§11).** This contradicts G2 and Ostara's "must not be able to quietly opt out". The transition need is kept, but the switch belongs to organization owners (FR-009).
2. **An approved request skips all rules for 24 hours (FR-12).** One approved test fixture would then allow any other credential or unreviewed push. The approval still survives rebases, but covers only the listed rules and secrets (FR-034, FR-035).
3. **The detected value is shown on the blocked push page, in Insights and in the request (Flow B, FR-17, §7.4).** Insights is public for public repositories, so this would publish the credential the feature blocked. Only masked previews are kept (FR-023); file, line and commit are enough to identify it.
4. **Any push with the automatic token matches Gitea Actions (§7.2).** Any contributor could add a workflow on a branch and bypass everything. The workflow must already be on a covered branch (FR-028). Flow D works unchanged.
5. **Any registered key satisfies the signature rule (FR-7).** One engineer could then sign as another, which defeats Kestrel's requirement. Unknown emails are still accepted, but an email of another account is not (FR-016), and strict author matching is optional (FR-017).
6. **Check URLs reach internal addresses without instance configuration (§9.2).** Every repository admin could then reach the server's internal network and read responses through *Test connection*. The existing outbound restrictions apply (FR-043). The operator allows a network range once, after which teams add checks there without tickets. This only partly meets Ostara's request.
7. **Response excerpts are shown on the pull request and in Insights (FR-16).** Those pages can be public and the excerpts can contain internal data, so only check managers see them (FR-047).
8. **Repository checks can be required by organization rulesets (Flow E).** A repository admin could point the check to a service that always approves. Organization rulesets use organization checks instead (FR-038), which adds organization-level check management to the scope.
9. **All ref updates pass through the push hook (§7.2).** In the current code, web and API branch deletion and rename, and tag deletion through releases, do not. They are explicitly covered (FR-006).
10. **New refs are evaluated only for commits not on any other ref (§7.2).** Commits could then be staged on an uncovered branch first. Only commits already on refs covered by the same ruleset are skipped.
11. **All Insights data expires after 180 days (§11).** Kestrel needs a record of every exception, so bypasses and requests are kept (FR-053).

### Decisions on open questions

- CSV export of organization Insights waits for 1.28. The API covers exports until then.
- There is no "convert to ruleset" button in 1.27, in line with the non-goals. The API approach is documented.
- The 40 most common built-in patterns ship, covering at least every type in FR-020, to limit false blocks. Custom patterns fill gaps.
- Evaluate results appear only in Insights, not on pull requests.

### Other assumptions

- Organization owners are trusted to weaken their own rulesets. Doing so is audited, not prevented.
- Statuses other than external checks can be posted by anyone with write access, as with branch protection today. Organizations that need a tamper-resistant gate use an organization external check. This limitation is documented.
- Once a run qualifies for the Gitea Actions bypass, the content of that workflow is the repository's responsibility.
- When an outbound proxy is configured, restricting proxied targets is the proxy's responsibility, as for webhooks today.
- With *Require verified signatures*, merges that create commits need instance signing to be configured. The ruleset editor and merge error say so.
- Transferring or deleting a repository keeps its current permissions. Limiting this further is outside this feature.
- Existing commit status, notification, email, audit, signing key and Actions token features are reused.

### Out of scope for 1.27

- Replacing or migrating branch protection
- Scanning existing history or uncovered refs for secrets
- Custom server-side hook scripts
- Merge ordering
- Commit message and file-size rules

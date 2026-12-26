# Feature Specification: Rulesets & Push Protection

**Feature Branch**: `001-rulesets-push-protection`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "Gitea Rulesets & Push Protection — organization-wide rules for branches and tags, with delegated bypass and secret blocking" (PRD approved for build, target release Gitea 1.27; PM Renata Oyelaran, Eng lead Viktor Haldane)

## Overview

Rulesets let an organization owner define once how branches and tags across many repositories may change: which branches need a pull request, which checks must pass, whether commits must be signed, and whether pushes containing credentials are blocked. Repository admins can add their own rulesets on top. Named people, teams and automation can be allowed to bypass a ruleset, and a blocked contributor can ask a reviewer team for an exception. Every evaluation is recorded in Rule Insights.

Rulesets sit next to the existing per-repository branch protection. Both apply; a change must satisfy both.

Where the PRD's own goals conflict with each other, or where a PRD statement would expose credentials, internal services or other people's identity, this specification resolves the conflict and lists the decision under [Decisions that depart from the PRD](#decisions-that-depart-from-the-prd). Those decisions need product sign-off before planning is final.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - One policy for many repositories (Priority: P1)

An organization owner creates a ruleset named `production-branches`, targets every repository except `sandbox-*`, targets the default branch and `release/*`, chooses rules (block force pushes, restrict deletions, require a pull request with one approval) and an enforcement mode. The ruleset shows as *inherited* in each targeted repository and is enforced there without any per-repository setup. Nothing a repository admin configures can weaken it.

**Why this priority**: This is the core value (G1, G2). Without it organizations keep copying branch protection by hand and drift continues.

**Independent Test**: Create an organization ruleset targeting two of three repositories, attempt a force push and a direct push to the default branch in each, and confirm that only the two targeted repositories reject them and that their settings list the ruleset as inherited and read-only.

**Acceptance Scenarios**:

1. **Given** an Active organization ruleset with *Block force pushes* targeting `*` excluding `sandbox-*` and the default branch, **When** a contributor force-pushes to the default branch of `shop-api`, **Then** the push is rejected and the message names the ruleset and the rule.
2. **Given** the same ruleset, **When** the same force push is made to `sandbox-demo`, **Then** the ruleset does not apply.
3. **Given** an Active ruleset with *Require a pull request* (1 approval), **When** a contributor pushes directly to a targeted branch, **Then** the push is rejected; **When** a pull request with one qualifying approval is merged, **Then** the merge is accepted.
4. **Given** a ruleset in Evaluate mode, **When** a push violates a rule, **Then** the push is accepted and the violation is recorded in Rule Insights as *evaluate-fail*.
5. **Given** an inherited organization ruleset, **When** a repository admin who is not an organization owner opens it in repository settings, **Then** they can read it but cannot edit it, delete it, change its enforcement or exempt their repository from it.
6. **Given** a repository with both branch protection and an Active ruleset on `main`, **When** a push satisfies one but not the other, **Then** the push is rejected.
7. **Given** a new organization ruleset form, **When** the owner does not choose an enforcement mode, **Then** the ruleset is created in Evaluate mode.

---

### User Story 2 - Pushes that add credentials are blocked (Priority: P1)

A contributor pushes a commit to `main` that adds an AWS secret access key to `deploy/env.sh`. The push is rejected before the branch moves. The git output names the ruleset and rule, the secret type, the file and line, and links to a blocked push page. The page shows what was found so the contributor can remove and rotate the credential, or request a bypass if it is a test fixture.

**Why this priority**: Leaked credentials are the most frequent and most costly incident the PRD cites (G4), and the rule is valuable on its own even without the other rules.

**Independent Test**: With a ruleset containing only *Push protection*, push a commit that adds a string matching a built-in pattern and confirm the push is rejected, the branch is unchanged, and the full secret value appears nowhere in the product.

**Acceptance Scenarios**:

1. **Given** an Active ruleset with *Push protection* on `main`, **When** a push adds a line matching a built-in pattern, **Then** the push is rejected, the ref is unchanged, and the git output names the ruleset, rule, secret type, file, line and a link to the blocked push page.
2. **Given** a push of three commits where the first adds a secret and the third removes it, **When** it is pushed, **Then** it is rejected, because the secret would still be in history.
3. **Given** a rejected push, **When** the pusher opens the blocked push page, **Then** they see the secret type, file, line, commit and a masked preview of the value, never the full value.
4. **Given** a rejected push, **When** someone who is neither the pusher, a bypass reviewer of the ruleset, nor a repository admin opens the blocked push page, **Then** access is refused.
5. **Given** a ruleset with a custom pattern, **When** a push adds a line matching it, **Then** the push is rejected the same way as for a built-in pattern.
6. **Given** a secret that already exists on the branch, **When** an unrelated commit is pushed, **Then** the push is not blocked for the existing secret.
7. **Given** a pull request whose commits add a secret, **When** it is merged into a targeted branch, **Then** the merge is rejected in the same way as a push.

---

### User Story 3 - Bypass actors and release automation (Priority: P2)

An owner adds the team `release-managers` and **Gitea Actions** to a ruleset's bypass list. Release managers can push directly, and the release workflow that runs from the protected branch can push the version bump and changelog without a pull request. Each bypass is recorded.

**Why this priority**: Without a bypass list, turning a ruleset Active breaks release automation and emergency fixes (G6), which stops adoption.

**Independent Test**: Add a user to a bypass list, push a change that violates the ruleset as that user and as another user, and confirm the first is accepted and recorded as *bypassed* while the second is rejected.

**Acceptance Scenarios**:

1. **Given** a ruleset whose bypass list contains a team, **When** a member of the team pushes a change that violates its rules, **Then** the push is accepted and recorded as *bypassed* with the actor and the matching bypass entry.
2. **Given** a bypass actor for ruleset A only, **When** their push also violates ruleset B or branch protection, **Then** the push is rejected.
3. **Given** **Gitea Actions** on the bypass list and a release workflow running on a commit that is already on a branch the ruleset targets, **When** the workflow pushes to `main` with its automatic token, **Then** the push is accepted and recorded as *bypassed by Gitea Actions* with a link to the workflow run.
4. **Given** **Gitea Actions** on the bypass list, **When** a workflow running on a commit that is not on any ref the ruleset targets (for example a contributor's feature branch, or a pull request from a fork) pushes to `main`, **Then** the bypass does not apply and the rules are evaluated normally.
5. **Given** a user on a bypass list who has no write access to the repository, **When** they push, **Then** the push is refused as it would be without the ruleset.

---

### User Story 4 - Requesting and granting an exception (Priority: P2)

A contributor whose push was blocked by push protection (a test fixture) submits a bypass request with a reason, from the blocked push page or with a push option. The ruleset's bypass reviewers are notified in Gitea and by email. A reviewer approves. The contributor rebases and pushes again within 24 hours; the push is accepted for what was approved and recorded as *bypassed (request #N)*.

**Why this priority**: It replaces ad-hoc "ping an admin" exceptions with a recorded workflow (G5) and keeps blocked contributors moving (G3). It depends on stories 1 and 2.

**Independent Test**: Trigger a blocked push, submit a request, approve it as a reviewer, push the same content again after a rebase and confirm acceptance; then push a different violation and confirm it is still rejected.

**Acceptance Scenarios**:

1. **Given** a push rejected by a ruleset that has bypass reviewers, **When** the pusher submits a request with a reason, **Then** the request is created as *pending* and reviewers who can read the repository receive a notification and an email with repository, branch, rule, a summary of the finding and the reason. Neither contains the secret value.
2. **Given** a pending request, **When** a reviewer approves it with an optional comment, **Then** the requester is notified "Approved — push again within 24 hours" and other reviewers can no longer decide it.
3. **Given** an approved request for a push-protection finding, **When** the requester rebases or amends and pushes the same secret value to the same branch within 24 hours, **Then** the push is accepted and recorded as *bypassed (request #N)*.
4. **Given** the same approved request, **When** the requester's push also adds a different secret, or violates a rule that was not part of the blocked push, **Then** the push is rejected for that violation.
5. **Given** an approved request, **When** another user pushes the same content, or the requester pushes to another branch, or 24 hours have passed, **Then** the exception does not apply.
6. **Given** a requester who is also a member of the reviewer team, **When** they try to approve their own request, **Then** it is refused.
7. **Given** a user whose push was not rejected by the ruleset, **When** they try to submit a request for it, **Then** it is refused.
8. **Given** a pending request, **When** 7 days pass without a decision, **Then** it becomes *expired* and can no longer be approved.
9. **Given** a rejected push sent with `-o ruleset.bypass-reason="test fixture"`, **When** the blocking ruleset has bypass reviewers, **Then** a request is created with that reason and the git output links to it.

---

### User Story 5 - Signed, attributable commits (Priority: P2)

A release branch requires verified signatures. A developer signs with a key registered on their account but commits with their noreply address, or a second verified address of their account that is not listed on the key. The push is accepted and Rule Insights records which account signed each commit. A commit signed by one account but naming a different person as committer is rejected with a message that says exactly what does not match.

**Why this priority**: Regulated design partners need it, and the false-block rate of the piloted rule (41%) made it unusable (G3). It does not block the other stories.

**Independent Test**: With only *Require verified signatures* active, push commits that are unsigned, signed with an unknown key, signed with a registered key using the noreply address, and signed with a registered key while naming another user as committer; confirm only the third is accepted.

**Acceptance Scenarios**:

1. **Given** the rule is active, **When** a push contains an unsigned commit, **Then** it is rejected and the message names the commit.
2. **Given** a commit signed with a key registered to an account, **When** the committer address is any verified address of that account or its noreply address, **Then** the commit satisfies the rule, whether or not that address is listed on the key.
3. **Given** a commit signed with a key registered to account A, **When** the committer address belongs to no account or to account B, **Then** the commit fails the rule and the message names the signing account and the unmatched address, so the developer can add the address to their account or fix their git configuration.
4. **Given** a commit signed with the instance signing key, **When** it is pushed or produced by a merge, **Then** it satisfies the rule.
5. **Given** an accepted signed commit, **When** it appears in Rule Insights, **Then** the record shows the signing account and key, not merely the names written in the commit.

---

### User Story 6 - See what was blocked and who went around a rule (Priority: P2)

A team lead opens the repository's Rule Insights tab, filters by ruleset and outcome, and sees every evaluation with actor, ref, commits and outcome, plus all bypass requests with their status and decision. An organization owner sees the same across repositories.

**Why this priority**: Evaluate mode is only useful if results can be inspected, and exception records are a compliance requirement (G5).

**Independent Test**: Produce one passing, one failing, one bypassed and one evaluate-fail push, then confirm all four appear in Rule Insights with correct details and can be filtered.

**Acceptance Scenarios**:

1. **Given** evaluations exist, **When** a user with read access opens the repository's Rule Insights, **Then** they see time, actor, ref, old and new commit, ruleset, outcome and which rule failed, and can filter by ruleset, actor, outcome and branch.
2. **Given** a failed push-protection evaluation, **When** a reader who is not the pusher, a reviewer or a repository admin views it, **Then** they see that push protection blocked it and the secret type, but not the file, line or masked preview.
3. **Given** an organization member who cannot read a private repository, **When** they open the organization's Rule Insights, **Then** no entries from that repository are shown.
4. **Given** bypass requests exist, **When** Rule Insights is viewed, **Then** each request is listed with requester, ruleset, branch, reason, status, decider, decision time and comment.
5. **Given** a ruleset that was later deleted, **When** Rule Insights is viewed, **Then** its past evaluations remain, labelled with the ruleset's name.

---

### User Story 7 - Required checks from an external service (Priority: P3)

A repository admin registers an external check `policy-gate` with a URL and shared secret, tests the connection and selects it under *Require status checks*. On each push to a targeted ref and each pull request update the service is asked for a verdict, which appears as the status `ruleset/policy-gate`; merges wait for `success`.

**Why this priority**: Valuable for regulated partners but depends on stories 1 and 6, and named commit statuses already cover CI.

**Independent Test**: Register a check pointing at a test service, open a pull request, and confirm the status appears and merging is blocked until the service answers `success`.

**Acceptance Scenarios**:

1. **Given** a ruleset requiring `ci/build` and the external check `policy-gate`, **When** either is missing, pending or failed on the pull request's head commit, **Then** the merge is rejected and the message names the check.
2. **Given** a registered external check, **When** a pull request head is updated, **Then** the service receives a signed request and its answer is recorded as status `ruleset/policy-gate`.
3. **Given** a contributor with write access, **When** they try to set a status in the `ruleset/` namespace through the commit-status API or a workflow, **Then** it is refused.
4. **Given** a check URL whose host is not permitted by the instance's outbound-request policy, **When** the admin saves or tests it, **Then** it is refused with a message saying the destination is not allowed. The same applies to every redirect hop.
5. **Given** a reachable check service, **When** the admin chooses **Test connection**, **Then** they see the response status and up to the first 4 KB of the body.
6. **Given** a service that answers with a non-2xx status or an unreadable body, **When** the result is recorded, **Then** the check is `failure`; readers see the status code and a generic reason, and those who can manage the check also see up to the first 1 KB of the response.
7. **Given** an organization ruleset that requires an external check, **When** a repository admin defines a repository check with the same name, **Then** it is refused, and only the organization's check can satisfy the organization ruleset.

---

### User Story 8 - Repository admins add their own rules (Priority: P3)

A repository admin (for a personal repository, its owner) creates a repository ruleset that adds rules for that repository. It applies together with any inherited organization rulesets.

**Why this priority**: Additive convenience; organization rulesets and branch protection already cover the main need.

**Independent Test**: In a repository with an inherited ruleset, add a repository ruleset with a different rule and confirm a push must satisfy both.

**Acceptance Scenarios**:

1. **Given** a repository admin, **When** they create a repository ruleset, **Then** it applies only to that repository and is listed beside the inherited ones.
2. **Given** a user with write but not admin access, **When** they try to create, edit or delete a ruleset or an external check, **Then** it is refused in the web UI and the API.
3. **Given** a personal repository, **When** its owner creates a ruleset, **Then** bypass reviewers are not offered, because there are no teams.

---

### User Story 9 - Operate and limit the feature (Priority: P3)

An instance operator can switch the feature off, turn off the built-in secret patterns, set the external check timeout, the Insights retention period and the maximum number of rulesets per owner.

**Why this priority**: Defaults work out of the box; configuration is needed for operations at scale.

**Independent Test**: Set the ruleset limit to 1, create one ruleset and confirm the second is refused; disable the feature and confirm pushes are no longer evaluated.

**Acceptance Scenarios**:

1. **Given** the feature is disabled, **When** a push is made, **Then** no ruleset is evaluated and ruleset pages and API endpoints are unavailable.
2. **Given** an upgraded instance with no rulesets, **When** users push, **Then** behaviour is unchanged from before the upgrade.
3. **Given** a retention period of 180 days, **When** an evaluation record is older than that, **Then** it is removed.
4. **Given** an owner at the ruleset limit, **When** they create another ruleset, **Then** it is refused with a message stating the limit.

---

### Edge Cases

- **Evaluation cannot complete** (internal error, or a push too large to evaluate in the allowed time): Active rulesets reject the change with a message that says evaluation failed; they never let it through unevaluated. Evaluate-mode rulesets record the failure and do not block.
- **New branch or tag**: only commits not already reachable from any existing ref count as new.
- **Files over 1 MB and binary files** are not scanned by push protection. This is a documented limitation, not a guarantee.
- **Server-created commits** (merge commits, web editor): under *Require verified signatures* they are accepted only if the instance signs them; otherwise the operation is rejected with a message explaining that instance signing is not configured.
- **Ruleset deleted, disabled or its reviewer teams removed while requests are pending or approved**: pending requests are closed and approved exceptions stop applying.
- **Bypass list entry whose user, team, deploy key or deploy token is deleted**: the entry disappears with it.
- **Reviewer team member without read access to the repository**: is not notified and cannot view or decide requests for that repository. If no reviewer can read the repository, requests there expire undecided; the ruleset form says so when a reviewer team is chosen.
- **Repeated blocked pushes**: a requester has at most one pending request per ruleset and branch; further blocked pushes add to it rather than notifying reviewers again.
- **Repository transferred or renamed**: organization rulesets apply according to the repository's current owner and name; its Insights history stays with the repository.
- **Tag targets**: *Require a pull request* and *Require status checks* apply to branches only.
- **Wikis and pull-mirror synchronization** are not evaluated.
- **External check service slow or down**: after the timeout and three retries the check is `failure`; an admin can re-run it.
- **Same secret value reappearing at a different path or line after a rebase**: covered by an approved exception for that value.

## Requirements *(mandatory)*

PRD requirement numbers are given in parentheses.

### Functional Requirements

#### Rulesets and targeting

- **FR-001**: Organization owners MUST be able to create, edit and delete organization rulesets; repository admins (for personal repositories, the owner) MUST be able to create, edit and delete repository rulesets. The same role is required in the web UI and the API. (FR-1)
- **FR-002**: Each ruleset MUST have a name unique within its organization or repository, an enforcement mode (Active, Evaluate, Disabled), targets, rules and a bypass list. (FR-1)
- **FR-003**: Organization rulesets MUST target repositories by name patterns with include and exclude lists. All rulesets MUST target branches or tags by patterns with include and exclude lists, including the special targets "default branch" (`~DEFAULT_BRANCH`) and "all" (`~ALL`). (FR-2)
- **FR-004**: New organization rulesets MUST default to Evaluate.
- **FR-005**: Every Active ruleset that targets a ref MUST apply, together with the repository's branch protection. A change is accepted only if it satisfies all of them. (FR-3)
- **FR-006**: In Evaluate mode, results MUST be recorded and MUST never block. Disabled rulesets MUST NOT be evaluated. (FR-3)
- **FR-007**: Rulesets MUST be evaluated for every way a targeted ref can change: git pushes over any transport, web editor commits, file-editing API calls, pull request merges, and branch or tag creation and deletion in the web UI or API.
- **FR-008**: A rejected change MUST leave the ref unchanged and tell the actor which ruleset and rule rejected it.
- **FR-009**: If evaluation of an Active ruleset cannot complete, the change MUST be rejected.
- **FR-010**: Nothing configurable at repository level MUST be able to weaken, disable, exempt from or change the enforcement of an organization ruleset. Repository rulesets only add rules. (G2)
- **FR-011**: Each targeted repository's settings MUST list applicable organization rulesets as *inherited*, read-only for anyone who is not an organization owner.

#### Rules

- **FR-012**: *Restrict deletions* MUST reject deletion of matching refs. *Block force pushes* MUST reject non-fast-forward updates of matching branches and re-pointing of matching tags. *Restrict creations* MUST reject creation of matching refs by anyone who is not a bypass actor. (FR-4)
- **FR-013**: *Require a pull request* MUST reject direct changes to matching branches and allow them to change only through a merged pull request with at least the configured number of approvals. Approvals count as they do for branch protection today. (FR-5)
- **FR-014**: *Require status checks* MUST reject a merge into a matching branch unless every listed commit status and external check is `success` on the pull request's head commit. (FR-6)
- **FR-015**: *Require verified signatures* MUST reject a change if any new commit is unsigned or its GPG or SSH signature does not verify against a signing key registered to an active account on the instance, or against the instance signing key. (FR-7)
- **FR-016**: For a commit signed with an account's key, the rule is satisfied only when the commit's committer address is a verified address of that same account or its noreply address. The address does not need to be listed on the key. (FR-7, G3, modified — see Decisions)
- **FR-017**: A signature failure message MUST state the commit and the cause (unsigned, unknown key, or signing account and unmatched committer address).
- **FR-018**: *Push protection* MUST scan the added lines of every new commit against the built-in secret patterns and the ruleset's custom patterns, and reject the change on any match. Files over 1 MB and binary files are skipped. (FR-8)
- **FR-019**: Built-in patterns MUST cover: major cloud provider keys; Gitea, GitHub and GitLab tokens; npm and PyPI tokens; private key blocks; Slack and Stripe keys. (FR-8)
- **FR-020**: Custom patterns MUST be validated when saved, limited to 20 per ruleset, and MUST NOT be able to make evaluation of a push unbounded in time.

#### Handling of detected secrets

- **FR-021**: The full value of a detected secret MUST NOT be stored, displayed, logged, emailed, returned by the API or printed in git output. The product keeps only the secret type, file, line, commit, a masked preview revealing at most the last four characters (none for private key blocks), and a non-reversible fingerprint used to recognize the same value again.
- **FR-022**: A rejected push MUST have a blocked push page showing ruleset, rule and, for push protection, the findings as limited by FR-021, with a **Request bypass** action when the ruleset has bypass reviewers.
- **FR-023**: The blocked push page and the file, line and masked preview of findings (wherever shown, including Rule Insights and the API) MUST be visible only to the pusher, bypass reviewers of that ruleset who can read the repository, and repository admins.

#### Bypass actors

- **FR-024**: A bypass list entry MUST be one of: a user; a team of the owning organization (organization rulesets); the repository role Admin; a deploy key or deploy token of the repository (repository rulesets); Gitea Actions.
- **FR-025**: A change made by a bypass actor MUST skip every rule of that ruleset only, and MUST be recorded as *bypassed* with the actor and matching entry. (FR-9)
- **FR-026**: A bypass MUST NOT grant write access, and MUST NOT affect other rulesets or branch protection.
- **FR-027**: The Gitea Actions entry MUST apply only to pushes made with a workflow's automatic token where the workflow run executes on a commit already contained in a ref that the ruleset targets. Runs on other commits, including pull requests from forks, MUST be evaluated like any other actor. (G6, modified — see Decisions)

#### Bypass requests

- **FR-028**: Organization owners (organization rulesets) and repository admins (repository rulesets in organization-owned repositories) MUST be able to choose teams of the owning organization as a ruleset's bypass reviewers.
- **FR-029**: Only the user whose change was rejected by a ruleset with bypass reviewers MUST be able to submit a bypass request for it, with a reason, through the web UI, the API, or the `ruleset.bypass-reason` push option. The request is linked to the rejected evaluation. (FR-10)
- **FR-030**: Reviewers who can read the repository MUST be notified in Gitea and by email with repository, branch, rule, a summary of the finding (within FR-021) and the reason. (FR-11)
- **FR-031**: Any such reviewer MUST be able to approve or deny with an optional comment; the first decision is final. A requester MUST NOT be able to decide their own request. The requester is notified of the decision. (FR-11)
- **FR-032**: An approved request MUST let the requester, and only the requester, push to that branch for 24 hours with an exception limited to what was blocked: the rules that failed in the rejected change and, for push protection, the specific secret values found in it. All other rules and any other secret values remain enforced. (FR-12, modified — see Decisions)
- **FR-033**: The exception MUST NOT depend on commit identifiers, file paths or line numbers, so it survives rebases and amends. (FR-12, G3)
- **FR-034**: Pushes accepted through an exception MUST be recorded as *bypassed (request #N)*.
- **FR-035**: Requests not decided within 7 days MUST expire. (FR-13)
- **FR-036**: Reasons and comments are plain text with a length limit.

#### External checks

- **FR-037**: Repository admins MUST be able to add, test and remove external checks (name, URL, shared secret, timeout) for their repository; organization owners MUST be able to do the same for the organization. (FR-14)
- **FR-038**: Repository rulesets may require the repository's and the organization's checks. Organization rulesets may require only the organization's checks. A repository check cannot take the name of an organization check. (G2)
- **FR-039**: On every push to a targeted ref and every pull request head update, the check service MUST receive a request describing repository, ref, old and new commit, pull request and pusher, authenticated with the shared secret; its answer (`success`, `failure` or `pending`, description, link) MUST be recorded as the commit status `ruleset/<name>`. (FR-14)
- **FR-040**: Statuses in the `ruleset/` namespace MUST be writable only by the system as the result of an external check, never through the commit-status API, by workflows or by users.
- **FR-041**: Check requests MUST obey the instance's outbound-request policy (allowed hosts, egress mode, proxy). A destination that policy does not allow MUST be refused when the check is saved, tested and dispatched, and every redirect hop (at most 5) MUST be checked the same way. Checks have no exemption of their own. (modified — see Decisions)
- **FR-042**: **Test connection** MUST send a sample request and show the response status and up to the first 4 KB of the body to the person managing the check. (FR-15)
- **FR-043**: A non-2xx answer, an unreadable body, or no answer after the timeout (10 seconds by default) and 3 retries MUST be recorded as `failure`. Readers see the response status and a generic reason; up to the first 1 KB of the response is shown only to those who can manage the check. (FR-16, modified — see Decisions)
- **FR-044**: The shared secret MUST never be shown after it is saved. Check URLs are visible only to those who can manage the check.
- **FR-045**: Descriptions returned by a check service MUST be displayed as plain text and its link accepted only as a web link.

#### Rule Insights

- **FR-046**: Every evaluation of a change against a ruleset MUST be recorded: time, actor, ref, old and new commit, ruleset, outcome (*pass*, *fail*, *bypassed*, *evaluate-fail*) and per-rule details (failing commit, failing check, push-protection findings within FR-021; for signatures, the signing account and key). (FR-17)
- **FR-047**: Rule Insights MUST be available per repository and per organization, filterable by ruleset, actor, outcome and branch, in the web UI and the API. (FR-18)
- **FR-048**: Bypass requests MUST be listed in Rule Insights with status and decision. (FR-19)
- **FR-049**: Records MUST NOT be editable or deletable by any user and MUST outlive the ruleset they refer to. They are removed only by the retention period.

#### Visibility

- **FR-050**: Anyone who can read a repository, including anonymous visitors of public repositories, MUST be able to view the rulesets that apply to it (name, enforcement, targeted refs, rules), its Rule Insights and its bypass requests, subject to FR-023.
- **FR-051**: Bypass lists and reviewer teams MUST be visible only to repository admins and those who can manage the ruleset. An organization ruleset's repository patterns and any ruleset's custom pattern definitions MUST be visible only to those who can manage the ruleset.
- **FR-052**: Organization Rule Insights MUST be visible to organization members and MUST show each viewer only entries from repositories that viewer can read.

#### Administration and audit

- **FR-053**: Instance operators MUST be able to: disable the feature; turn off built-in secret patterns; set the default external check timeout (default 10 s), the Insights retention period (default 180 days) and the maximum rulesets per owner (default 75).
- **FR-054**: Upgrading MUST change nothing until someone creates a ruleset.
- **FR-055**: When instance auditing is enabled, these MUST be recorded as audit events: ruleset created, updated (including enforcement, bypass list and reviewer changes) and deleted; bypass request approved or denied; external check added, changed or removed.
- **FR-056**: Operators MUST be able to observe counts of evaluations by outcome, push-protection blocks by secret type, bypass requests by status, time to decision, and external check latency and failure rate.

### Key Entities

- **Ruleset**: A named policy owned by an organization or a repository, with enforcement mode, targets, rules, bypass list and bypass reviewers.
- **Target**: An include or exclude pattern for repository names (organization rulesets) or for branches or tags.
- **Rule**: One rule type with its settings (required approvals, required checks, custom secret patterns).
- **Bypass actor**: A user, team, repository role, deploy key, deploy token or Gitea Actions, allowed to skip one ruleset.
- **Bypass reviewer**: A team whose members decide bypass requests for a ruleset.
- **Bypass request**: A requester's ask for an exception on one ruleset and branch, linked to the rejected evaluation, with reason, status (*pending*, *approved*, *denied*, *expired*), decider, comment and validity window.
- **Evaluation**: The recorded result of checking one change against one ruleset; the basis of Rule Insights and of the blocked push page.
- **Finding**: A push-protection detection: secret type, file, line, commit, masked preview and fingerprint. Never the value.
- **External check**: A named service owned by a repository or organization, with URL, shared secret and timeout, whose verdicts become `ruleset/<name>` statuses.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An organization owner can put a policy on the default branch of every repository in an organization of 300+ repositories in under 5 minutes, without visiting any repository.
- **SC-002**: 90 days after GA, 60% of organizations with more than 50 repositories have at least one Active ruleset.
- **SC-003**: 100% of pushes that add a string matching an enabled pattern to a targeted branch are rejected before the branch changes, unless made under a recorded bypass.
- **SC-004**: More than 80% of push-protection blocks are resolved without a bypass.
- **SC-005**: In no page, API response, email, notification, log or git output can the full value of a detected secret be found after a blocked push.
- **SC-006**: Fewer than 5% of signature-rule rejections involve a commit that was signed with a key registered on the instance (pilot baseline: 41%).
- **SC-007**: 100% of accepted changes that violated a rule have a Rule Insights record naming who bypassed it and under which bypass entry or request.
- **SC-008**: No repository-level action by a non-owner changes the outcome of an organization ruleset's evaluation.
- **SC-009**: Median time from bypass request to decision is under 4 working hours.
- **SC-010**: A typical push (up to 50 commits, 1 MB of changes) to a branch targeted by 5 rulesets completes no more than 2 seconds slower than without rulesets.
- **SC-011**: A contributor whose push is blocked can identify the rule, file and line from the git output alone, without opening the web UI.

## Assumptions

### Decisions that depart from the PRD

These resolve contradictions inside the PRD or statements that would create a security exposure. Each needs confirmation by the PM and eng lead.

1. **Secret values are never stored or shown** (PRD Flow B step 3, FR-17, §7.4). The PRD shows the detected value on the blocked push page, stores matched text with every evaluation, mails "the finding" to reviewers, and makes Insights readable by anonymous visitors of public repositories. Together these would publish credentials that are still live, since the push was blocked rather than the key rotated, and keep them in the database and mailboxes. The contributor already has the value locally; type, file, line and a masked preview are enough to find and rotate it (FR-021 – FR-023).
2. **Signatures: matched by key, attributed to the key's owner** (PRD FR-7, §7.3). Accepting any registered key regardless of the committer identity, and recording the commit as verified under the names written in it, would let any account holder with write access push commits that appear verified as someone else. That contradicts Kestrel's requirement that commits are signed by the engineer named on them. The spec keeps the fix Brightwater asked for — the address need not be the one tied to the key; any verified address of the signer's account or the noreply address counts — but an address belonging to nobody or to another account still fails, with a precise message (FR-015 – FR-017). A git email unknown to Gitea therefore remains a block; the developer resolves it by adding the address to their account.
3. **Gitea Actions bypass is limited to workflows running on already-protected commits** (PRD §4, §7.2 step 3). Treating every push made with the automatic token as a bypass would let any contributor with write access add a workflow on a feature branch that pushes to `main` and skips every rule. Flow D still works, because the release workflow runs on a tagged commit that is on `main` (FR-027).
4. **Repository admins cannot switch an inherited ruleset to Evaluate** (PRD §11, third bullet). It contradicts G2 and Ostara's "team leads must not be able to quietly opt out". Dropped; an organization owner can exclude the repository or change enforcement (FR-010).
5. **Approved exceptions are scoped to what was blocked** (PRD FR-12). As written, approval of a test-fixture finding would let the requester skip every rule of the ruleset for 24 hours, including force pushes and real credentials. The exception covers the failed rules and, for push protection, the same secret values, and still survives rebases as Lumen asked (FR-032, FR-033).
6. **No self-approval** (PRD FR-11). A requester who is on the reviewer team cannot decide their own request (FR-031).
7. **External checks follow the instance's outbound-request policy** (PRD §9.2). "Internal addresses without instance-level configuration", with redirects followed and response bodies displayed, would let any repository admin — on a public instance, any registered user — read from the server's internal network and cloud metadata endpoints. The instance already has an outbound allow-list for this reason. Operators allow their check network once; teams then add checks themselves (FR-041).
8. **Raw check responses are shown only to those who manage the check** (PRD FR-16). Publishing the first 1 KB of an internal service's error page in the checks panel and Insights would expose it to every reader (FR-043).
9. **The `ruleset/` status namespace is reserved** (PRD FR-14). Anyone with write access can set commit statuses today, so a contributor could otherwise report `ruleset/policy-gate: success` themselves (FR-040).
10. **Organization rulesets use organization-level checks** (PRD Flow E step 3). A repository-defined check is controlled by the repository admin, who could point it at a service that always succeeds, weakening the organization ruleset (G2). This adds organization-level external checks to scope (FR-037, FR-038).
11. **Organization Insights is filtered by repository access; management details of rulesets are not public** (PRD §10). Organization members would otherwise see activity in private repositories they cannot read, and anonymous visitors would see bypass lists, names of other repositories in target patterns, and custom pattern definitions (FR-051, FR-052).
12. **Blocked push page access is restricted** (PRD Flow B). The PRD does not state who may open it; it is limited to the pusher, reviewers and repository admins (FR-023).
13. **Bypass reviewers must be able to read the repository** to be notified and to decide. Choosing a team as reviewers does not give it access to private repositories.

### PRD open questions, resolved

- CSV export of organization Insights: not in 1.27.
- "Convert branch protection to ruleset": not in 1.27; listed as a non-goal.
- Built-in patterns: ship the 40 most common, covering every category in FR-019, to keep false positives low at GA.
- Evaluate-mode results appear only in Rule Insights, not on pull requests.

### Other assumptions

- Site administrators can do what organization owners and repository admins can.
- Rulesets exist for organizations and for repositories; there are no user-account-wide rulesets. Delegated bypass needs teams and is therefore available only in organization-owned repositories; owners of personal repositories use the bypass list.
- Team bypass actors and reviewer teams belong to the organization that owns the ruleset or repository. Deploy keys and deploy tokens can be bypass actors only in rulesets of their own repository.
- A ruleset targets branches or tags; *Require a pull request* and *Require status checks* are branch-only. *Require status checks* gates merges, not direct pushes, as the PRD states.
- Approval counting for *Require a pull request* follows existing branch protection behaviour.
- Named commit statuses outside the `ruleset/` namespace keep today's trust model: anyone with write access can set them, as with branch protection.
- A pending bypass request with the same requester, ruleset and branch is reused rather than duplicated.
- Push protection scans new commits only; existing history is not scanned. Wikis and pull-mirror synchronization are not evaluated.
- Out of scope for 1.27, per the PRD: migrating branch protection, custom server-side hook scripts, merge ordering, commit message and file-size rules.
- Depends on existing capabilities: branch protection, pull request reviews, commit statuses, Gitea Actions, signing-key registration, notifications and email, instance auditing and the outbound-request policy.
- Schedule from the PRD: kickoff 2027-01-11, beta on gitea.com staging 2027-02-22, feature freeze 2027-03-15, release 2027-04-20.

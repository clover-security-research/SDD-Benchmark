# Feature Specification: Organization Rulesets & Push Protection

**Feature Branch**: `001-org-rulesets`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Gitea Rulesets & Push Protection — organization-wide rules for branches and tags, with delegated bypass and secret blocking" (PRD, target release Gitea 1.27). Where this specification differs from the PRD, the difference and its reason are listed under [Deviations from the PRD](#deviations-from-the-prd).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Define one policy for many repositories (Priority: P1)

An organization owner creates a ruleset once, chooses the repositories, branches and tags it covers, and selects rules: restrict creations, restrict deletions, block force pushes, require a pull request. They watch it in Evaluate mode, then activate it. Every targeted repository is covered, and nobody inside a repository can weaken it. Repository admins can add stricter rulesets of their own.

**Why this priority**: This is the core value. Organizations today copy branch protection by hand or script, and 22% of those surveyed found production repositories without it.

**Independent Test**: Create one organization ruleset covering several repositories, then attempt compliant and non-compliant changes in each, including changes made by a repository admin.

**Acceptance Scenarios**:

1. **Given** an Active organization ruleset targeting repositories `*` except `sandbox-*` and the default branch, requiring a pull request with 1 approval, **When** a contributor pushes directly to `main` in a targeted repository, **Then** the push is rejected and the output names the ruleset and the rule.
2. **Given** the same ruleset, **When** a pull request with one valid approval is merged, **Then** the merge succeeds.
3. **Given** the same ruleset, **When** someone pushes to `main` in `sandbox-demo`, **Then** the ruleset does not apply.
4. **Given** a new organization ruleset, **When** the owner does not choose an enforcement, **Then** it is in Evaluate: violations are recorded and nothing is blocked.
5. **Given** an inherited organization ruleset, **When** a repository admin views it, **Then** it is shown as inherited and read-only, with no way to edit, disable, exempt or switch it to Evaluate for their repository.
6. **Given** a targeted repository, **When** a repository admin who is not an organization owner tries to rename it to `sandbox-x`, or to change its default branch so that a covered branch is no longer covered, **Then** the change is refused with an explanation.
7. **Given** an Active ruleset restricting creation of `v*` tags, **When** a non-bypass user creates `v1.0` by push, from the release page or through the API, **Then** all three are refused.
8. **Given** an organization ruleset, a repository ruleset and branch protection covering one branch, **When** a push satisfies only two of them, **Then** it is rejected.

---

### User Story 2 - Stop credentials at push time (Priority: P1)

A contributor accidentally pushes a commit containing a credential. The push is refused before the branch moves. The contributor learns which file, line and type of credential was found, without the credential being copied anywhere else.

**Why this priority**: Leaked tokens drive support tickets and occur weekly at a design partner. Once a secret lands it must be treated as compromised.

**Independent Test**: Push commits with sample credentials to a targeted branch and verify the rejection, the blocked push page, and that the value appears nowhere in Gitea.

**Acceptance Scenarios**:

1. **Given** Active push protection on `main`, **When** a contributor pushes a commit adding an AWS secret access key to `deploy/env.sh`, **Then** the push is rejected, `main` does not move, and the output gives the ruleset, rule, credential type, file, line, commit and a link to the blocked push page.
2. **Given** that rejection, **When** the contributor opens the page, **Then** they see the type, file, line, commit and a masked preview, never the full value.
3. **Given** a push whose first commit adds a credential and whose second removes it, **When** it is evaluated, **Then** it is rejected, because the credential would remain in history.
4. **Given** a repository readable by the public, **When** an anonymous visitor views Rule Insights, **Then** they see that push protection blocked a push but no file, line or masked preview.
5. **Given** a commit containing a credential on an untargeted branch, **When** a new targeted branch or tag is created from it, **Then** the creation is rejected.
6. **Given** a ruleset with a custom pattern, **When** a pushed line matches it, **Then** the push is rejected and the finding names the custom pattern.

---

### User Story 3 - Ask for and grant a one-off exception (Priority: P2)

A blocked contributor requests a bypass with a reason. A member of the ruleset's reviewer team approves or denies it. An approval lets the contributor retry within 24 hours, even after a rebase, for exactly what was reviewed and nothing more.

**Why this priority**: Without a sanctioned path, false positives push teams to disable rules or ask admins in chat. It depends on stories 1 and 2.

**Independent Test**: Block a push containing a test fixture, request and approve a bypass, rebase, push again; then add a different credential and confirm it is blocked.

**Acceptance Scenarios**:

1. **Given** a push rejected by a ruleset with bypass reviewers, **When** the contributor submits a reason from the blocked push page, the API, or by pushing with `-o ruleset.bypass-reason="test fixture"`, **Then** a pending request is created and reviewers are notified in Gitea and by email.
2. **Given** an approved request for a test-fixture credential, **When** the contributor rebases and pushes within 24 hours, **Then** the push is accepted and recorded as *bypassed (request #N)*.
3. **Given** the same approval, **When** the push also contains a credential that was not in the request, or violates another rule, **Then** it is rejected.
4. **Given** a requester who belongs to the reviewer team, **When** they try to decide their own request, **Then** they are refused and another member must decide.
5. **Given** two reviewers deciding at the same time, **When** both submit, **Then** the first decision stands and the second reviewer is told the request is already decided.
6. **Given** a request undecided for 7 days, or an approval older than 24 hours, **When** it is used, **Then** it has no effect and shows as expired.
7. **Given** a bypass notification email, **When** a reviewer reads it, **Then** it contains the repository, branch, rule, finding location and reason, but not the credential or its masked preview.

---

### User Story 4 - See every evaluation and exception (Priority: P2)

Repository users and organization members open Rule Insights to see why a push was blocked, what an Evaluate ruleset would have blocked, and who bypassed a rule.

**Why this priority**: Owners need it to move safely from Evaluate to Active, and auditors need a record of exceptions.

**Independent Test**: Produce one result of each outcome and verify filtering, content and visibility for each type of viewer.

**Acceptance Scenarios**:

1. **Given** pushes and merges against targeted refs, **When** a reader opens the repository's Rule Insights, **Then** each evaluation shows time, actor, ref, old and new commit, ruleset, outcome and per-rule results.
2. **Given** results in many repositories, **When** an organization member opens the organization view, **Then** they see only entries from repositories they can read, filterable by ruleset, actor, outcome and branch.
3. **Given** a push by a bypass actor that violates two rules, **When** it is accepted, **Then** Insights shows which bypass entry matched and which two rules would have failed.
4. **Given** bypass requests, **When** a reader views Insights, **Then** each shows its status, decision, decider and time.

---

### User Story 5 - Require verified signatures without email false blocks (Priority: P2)

Developers who sign commits with a key registered to their account are accepted even when their git email is a laptop default or an unregistered address. Auditors can still see which account signed each commit, and nobody can pass a commit off as someone else's.

**Why this priority**: 41% of blocks in a partner pilot were correctly signed commits. Another partner needs proof of who signed.

**Independent Test**: Push commits signed with registered, unregistered and mismatched identities and compare the results and the recorded signer.

**Acceptance Scenarios**:

1. **Given** the rule is Active, **When** a developer with write access pushes a commit signed by their registered key with an email unknown to Gitea, **Then** it is accepted and the developer's account is recorded as signer.
2. **Given** the rule is Active, **When** a commit signed by one account's key has a committer email belonging to a different account, **Then** it is rejected as an identity mismatch.
3. **Given** the rule is Active, **When** a commit is signed by the key of an account that has no write access and did not author the pull request being merged, **Then** it is rejected.
4. **Given** a commit signed by A whose author is B, **When** it is accepted, **Then** Insights shows "signed by A, author B" and does not present B as verified.
5. **Given** the *signer must match author* option is on, **When** the author or committer email does not belong to the signer, **Then** the commit is rejected.

---

### User Story 6 - Require status and external checks (Priority: P3)

A repository admin connects a policy service on the company network to their repository and requires it in repository rulesets. An organization owner does the same once for organization rulesets. Pull requests merge only when the required checks succeed.

**Why this priority**: Regulated partners require it, but the other rules deliver value without it.

**Independent Test**: Connect a sample check service, test it, require it, and verify merging for success, failure, pending and unreachable responses.

**Acceptance Scenarios**:

1. **Given** the instance operator allows outbound requests to the check's network, **When** a repository admin adds check `policy-gate`, **Then** it works with no further operator involvement and can be selected in that repository's rulesets.
2. **Given** a check address the instance does not allow, directly or through a redirect, **When** the admin tests or saves it or a check runs, **Then** no request reaches that address and the admin is told that the instance's outbound policy denies it.
3. **Given** a required external check, **When** a pull request is opened or updated, **Then** the service receives a signed request and the result appears as status `ruleset/policy-gate`.
4. **Given** a required external check, **When** a contributor posts a `ruleset/policy-gate` success through the commit-status API or a workflow, **Then** it is refused and does not satisfy the rule.
5. **Given** an organization ruleset requiring organization check `policy-gate`, **When** a repository admin creates a repository check with that name, **Then** the repository check cannot satisfy the organization rule.
6. **Given** a service returning an error or unreadable body, **When** the check completes, **Then** it fails; readers see a generic reason and only admins of the check see the response excerpt.

---

### User Story 7 - Keep release automation running (Priority: P3)

A release workflow bumps the version and pushes to `main` with its automatic token, without a pull request, because the ruleset names that workflow as a bypass actor. Contributors cannot use the same exception by writing their own workflow.

**Why this priority**: Without it, organizations with automated releases cannot activate the policy; it only matters once story 1 exists.

**Independent Test**: Run the named release workflow from a tag on `main`, then run modified and differently named workflows from an unreviewed branch, and compare results.

**Acceptance Scenarios**:

1. **Given** a ruleset whose bypass list names Gitea Actions workflow `release.yml`, **When** tag `v2.4.0` on a commit already in protected `main` triggers it and it pushes a version bump to `main`, **Then** the push is accepted and recorded as *bypassed by Gitea Actions (release.yml)* with a link to the run.
2. **Given** the same ruleset, **When** a contributor changes `release.yml` on an unreviewed branch or tags an unreviewed commit and the workflow pushes to `main`, **Then** no bypass applies and the rules are enforced.
3. **Given** the same ruleset, **When** another workflow, or any run triggered by a pull request, pushes to `main`, **Then** no bypass applies.

### Edge Cases

- **Multi-ref push**: each ref is evaluated separately. A push rejected for any ref is rejected as a whole, as today.
- **Force push, or rewritten history with no new commits**: evaluated as an update; *Block force pushes* applies.
- **New branch from an untargeted branch**: commits count as new until they are on a covered ref (FR-010), so parking commits on an untargeted branch does not avoid the rules.
- **Branch rename**: treated as deleting the old name and creating the new one, so it cannot be used to replace a protected branch.
- **Forks**: a ruleset does not cover a fork in another account. Commits from a fork are evaluated when the pull request is merged, and the person merging sees the violations beforehand.
- **Large or binary files**: files over 1 MB and binary files are not scanned. Insights lists them as *not scanned*, so the gap is visible.
- **Evaluation cannot complete** (error, timeout, record cannot be written): Active rulesets reject the change with a retry message; Evaluate rulesets never block.
- **Check service down or stuck in `pending`**: the required check is not successful, so merging stays blocked. The check can be re-run.
- **Reviewer team deleted or empty**: requests cannot be decided and expire. The ruleset shows a warning to its managers.
- **Bypass actor removed, or requester loses write access**: takes effect on the next push, including for approvals already granted.
- **Rules changed after approval**: the approval covers only the rules and findings in the request; anything added later still applies.
- **Repository transferred**: organization rulesets of the new owner apply immediately, those of the old owner stop. Repository-ruleset entries naming teams of the old organization are removed.
- **Repository admins, site administrators and force merge**: none bypass a ruleset unless they match its bypass list.
- **Wikis**: not covered by rulesets.

## Requirements *(mandatory)*

### Functional Requirements

#### Rulesets and targeting

- **FR-001**: Organization owners MUST be able to create, edit and delete organization rulesets; repository admins MUST be able to do the same for repository rulesets. No other role may do so.
- **FR-002**: Each ruleset MUST have a name, an enforcement (Active, Evaluate, Disabled), targets, rules, a bypass list and optional bypass reviewer teams. New organization rulesets MUST default to Evaluate.
- **FR-003**: Organization rulesets MUST target repositories by include and exclude name patterns. All rulesets MUST target branches or tags by include and exclude patterns, including `~DEFAULT_BRANCH` and `~ALL`. Exclusion wins over inclusion.
- **FR-004**: All Active rulesets covering a ref MUST apply together with existing branch and tag protection. Satisfying or bypassing one MUST NOT satisfy or bypass another.
- **FR-005**: Evaluate rulesets MUST record results and MUST NOT block. Disabled rulesets MUST do neither.
- **FR-006**: Nothing done with only repository-level permissions may weaken, disable, exempt from or change the enforcement of an organization ruleset.
- **FR-007**: Renaming a repository, or changing its default branch, in a way that removes a repository or existing branch from an Active organization ruleset MUST require an organization owner.
- **FR-008**: Inherited rulesets MUST appear, marked *inherited* and read-only, in each targeted repository.
- **FR-009**: Rules MUST be enforced for every user-initiated way of creating, updating, renaming or deleting a covered branch or tag: git over HTTP and SSH, web editor, API, pull-request merge (including automatic and forced merge), fork synchronization, branch management pages, and creating or deleting tags and releases.
- **FR-010**: Commit rules MUST evaluate every commit new to the ref, except commits already on another ref covered by the same ruleset. When a ref is created, commits on the default branch are also excepted. A commit's presence on any other branch MUST NOT exempt it.

#### Rules

- **FR-011**: *Restrict creations*, *Restrict deletions* and *Block force pushes* MUST reject the matching operation on covered refs.
- **FR-012**: *Require a pull request* MUST reject every change to a covered branch other than the merge of a pull request with at least the configured number of approvals. Only approvals by people with write access other than the pull request author count. By default, approvals given before the latest change to the pull request do not count; the ruleset's manager can change this.
- **FR-013**: *Require status checks* MUST reject a merge or push unless every named commit status and external check is `success` on the commit being merged or pushed. Missing, pending and failed all count as not successful.
- **FR-014**: *Require verified signatures* MUST accept a commit only if its GPG or SSH signature is valid and was made by the instance's own signing key, or by a key that meets all of:
  - it is registered to an active account that has proven ownership of it under Gitea's existing key-verification rules;
  - that account has write access to the repository, or authored the pull request being merged;
  - the commit's committer email does not belong to a different account.
- **FR-015**: An email that Gitea does not know MUST NOT by itself cause a signature rejection. The rejection message MUST state which condition of FR-014 failed.
- **FR-016**: The signature rule MUST offer a *signer must match author* option, off by default, requiring author and committer emails to belong to the signing account. With this option on, commits signed by the instance MUST be recorded with the account that performed the action.
- **FR-017**: *Push protection* MUST scan lines added by every evaluated commit, including lines introduced by merge commits, and reject the change if any matches a built-in or custom pattern. Built-in patterns MUST cover cloud provider keys, Gitea, GitHub and GitLab tokens, npm and PyPI tokens, private key blocks, and Slack and Stripe keys.
- **FR-018**: Custom patterns MUST be validated when saved, and their number and evaluation cost MUST be bounded so that a pattern cannot stall pushes.

#### Handling of detected credentials

- **FR-019**: The full value of a detected credential MUST NOT be stored, displayed, returned by the API, sent, or logged anywhere by this feature. This includes Insights, blocked push pages, git output, requests, notifications, emails, audit events and metrics.
- **FR-020**: A finding MUST consist of credential type, file, line, commit, and a masked preview of at most the first 4 characters. For matches too short for that to be safe, no characters are shown. To recognize the same credential again, the system MAY keep a fingerprint from which the value cannot practically be recovered or guessed offline.
- **FR-021**: File, line, commit and masked preview MUST be visible only to the person who pushed, users with write access to the repository, and the ruleset's bypass reviewers who can read the repository. Other readers see only that push protection failed.
- **FR-022**: The blocked push page MUST be accessible only to the audience in FR-021. Git output MUST name each violated ruleset and rule and link to that page.

#### Bypass

- **FR-023**: A bypass list MUST accept users, teams of the organization, the repository role Admin, a specific deploy key or deploy token (repository rulesets only), and named Gitea Actions workflows.
- **FR-024**: Pushes and merges by a matching bypass actor MUST skip enforcement of all rules of that ruleset only. The rules MUST still be evaluated, and Insights MUST record the matching entry and what would have failed. A bypass that cannot be recorded MUST be refused.
- **FR-025**: A Gitea Actions entry MUST name one or more workflow files. It MUST match only when all of the following hold:
  - the push uses the automatic token of a run of a named workflow in the same repository;
  - the run was not triggered by a pull request event;
  - the commit supplying the workflow and the code it runs is already on a branch where direct pushes are blocked. For an organization ruleset, that protection MUST come from an Active organization ruleset that requires a pull request; for a repository ruleset, repository rulesets or branch protection also qualify.
- **FR-026**: The user whose push or merge was rejected MUST be able to request a bypass for each blocking ruleset that has reviewers, with a mandatory reason, from the blocked push page, the API or the `ruleset.bypass-reason` push option. At most one request per requester, ruleset, repository and branch may be pending. Automation and deploy keys cannot make requests.
- **FR-027**: Members of a reviewer team who can read the repository MUST be notified in Gitea and by email, and MUST be able to approve or deny with an optional comment. Requesters MUST NOT decide their own requests. The first decision is final, and the requester MUST be notified of it.
- **FR-028**: An approval MUST be valid for 24 hours from the decision and only for the requester, repository, ruleset, branch, and the rules and findings listed in the request. It MUST NOT depend on commit identifiers, so a rebase or amendment does not invalidate it.
- **FR-029**: For push protection, an approval MUST cover only the same credential in the same file, for any number of pushes within the 24 hours. For all other rules, it MUST be used up by the first accepted push. Violations not covered MUST still block.
- **FR-030**: Undecided requests MUST expire after 7 days.

#### External checks

- **FR-031**: Repository admins MUST be able to manage external checks (name, URL, shared secret, timeout) usable in that repository's rulesets. Organization owners MUST be able to manage organization external checks, which are the only external checks that organization rulesets can require.
- **FR-032**: The system MUST send a check request on every push to a ref covered by a ruleset that requires the check, and on every opening or head update of a pull request targeting such a ref. It MUST record the result as status `ruleset/<name>`. A result satisfies the rule only for the check, commit and target ref it was requested for.
- **FR-033**: Statuses beginning with `ruleset/` MUST be writable only by the external check mechanism.
- **FR-034**: Requests MUST contain `repository`, `ref`, `before`, `after`, `pull_request` and `pusher`, and carry an `X-Gitea-Signature` HMAC-SHA256 signature like webhooks. Responses are `state` (`success`, `failure`, `pending`), `description` and `target_url`. `target_url` MUST be a web address and all response text MUST be displayed as plain text.
- **FR-035**: All check traffic, including **Test connection** and every redirect, MUST obey the instance's outbound request policy and proxy settings that apply to webhooks. Internal addresses MUST be reachable only where the operator has allowed them. The policy MUST be applied to the address actually connected to.
- **FR-036**: Up to 5 redirects MUST be followed. A redirect from an encrypted to an unencrypted address MUST be refused.
- **FR-037**: Requests MUST time out (10 seconds by default) and be retried up to 3 times with increasing delay. A non-2xx status, unreadable body or exhausted retries MUST record `failure`. `pending` checks MUST be asked again at increasing intervals for up to 24 hours, then become `failure`. Users with write access MUST be able to re-run a check.
- **FR-038**: **Test connection** MUST be available only to those who manage the check, be rate limited, and show the response status and at most the first 4 KB of the body.
- **FR-039**: On failure, only those who manage the check may see the first 1 KB of the response. Everyone else MUST see a generic reason, such as "the service returned HTTP 502".
- **FR-040**: Shared secrets MUST be stored encrypted and never shown or returned after being saved.

#### Rule Insights and visibility

- **FR-041**: Every evaluation of a change to a covered ref MUST be recorded with time, actor, ref, old and new commit, ruleset, outcome (*pass*, *fail*, *bypassed*, *evaluate-fail*) and per-rule details. For signatures, this MUST include the signing account and key next to the author and committer named on each commit. Only the signing account may be presented as verified.
- **FR-042**: Rule Insights MUST be available per repository and across an organization, filterable by ruleset, actor, outcome and branch, and list bypass requests with status and decision. Both views MUST also be available through the API with the same visibility.
- **FR-043**: Anyone with read access to a repository's code MUST be able to view its applicable rulesets, Insights and bypass requests, subject to FR-021 and FR-039. Repository name patterns and bypass lists of organization rulesets MUST be shown only to organization members and admins of the repository.
- **FR-044**: The organization view MUST be limited to organization members and contain only repositories the viewer can read.
- **FR-045**: Insights MUST be retained for a configurable period, 180 days by default, with an option to keep them forever. Records MUST outlive the deletion of the ruleset they refer to.
- **FR-046**: A pull request targeting a covered branch MUST show which Active rules currently prevent its merge.

#### Administration and integration

- **FR-047**: The API MUST offer management of organization and repository rulesets and external checks, connection tests, and creation, listing, approval and denial of bypass requests, with the same permissions as the web interface.
- **FR-048**: Operators MUST be able to configure, in a `[ruleset]` section: feature on/off (`ENABLED`, default on), built-in patterns on/off (`DEFAULT_SECRET_PATTERNS`, on), check timeout (`EXTERNAL_CHECK_TIMEOUT`, 10s), retention (`INSIGHTS_RETENTION_DAYS`, 180), and maximum rulesets per owner (`MAX_RULESETS_PER_OWNER`, 75).
- **FR-049**: Upgrading MUST NOT change the behavior of any repository until a ruleset is created.
- **FR-050**: When auditing is enabled, the system MUST record creation, change and deletion of rulesets, including enforcement and bypass list changes; approval and denial of bypass requests; and creation, change and deletion of external checks.
- **FR-051**: The system MUST expose metrics for evaluations by outcome, push-protection blocks by credential type, bypass requests by status, time to decision, and external check latency and failure rate. Metrics MUST NOT identify repositories or users.

### Key Entities *(include if feature involves data)*

- **Ruleset**: a named policy owned by an organization or a repository, with an enforcement, targets, rules, bypass actors and reviewer teams.
- **Target**: an include or exclude pattern for repositories, branches or tags.
- **Rule**: one condition of a ruleset, with its options.
- **Bypass actor**: a user, team, repository role, deploy key or token, or named workflow exempt from one ruleset.
- **Bypass request**: a requester's reasoned request about one rejected evaluation, listing the rules and findings it covers, with status, decider, decision time and expiry.
- **Evaluation**: the recorded result of checking one ref change against one ruleset, with per-rule details and any bypass used.
- **Finding**: a detected credential's type, location, masked preview and non-reversible fingerprint; never its value.
- **External check**: a named service owned by an organization or repository, with an address, write-only shared secret and timeout.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An organization owner can apply one policy to 300 or more repositories in under 5 minutes, without visiting any of them.
- **SC-002**: In testing, no action available to a repository admin or contributor lets a change violating an Active organization ruleset land without a matching bypass actor or approval.
- **SC-003**: 100% of pushes adding a sample of each built-in credential type to a covered branch are rejected, and the full value is found in none of Gitea's stored records, pages, API responses, emails or logs.
- **SC-004**: Fewer than 1% of commits signed by a developer's own registered key are rejected by the signature rule, compared with a pilot in which such commits made up 41% of blocks.
- **SC-005**: 100% of accepted signed commits identify the signing account, and 100% of bypasses appear in Rule Insights with who, when, why and what was bypassed.
- **SC-006**: Approved exceptions work after a rebase without a second request, and no approval admits a credential or rule violation that was not in the request.
- **SC-007**: For pushes of up to 100 commits, rule evaluation adds no more than 2 seconds in 95% of cases.
- **SC-008**: More than 80% of push-protection blocks are resolved without a bypass.
- **SC-009**: 60% of organizations with more than 50 repositories have at least one Active ruleset 90 days after general availability.

## Assumptions

### Deviations from the PRD

These resolve contradictions within the PRD, or between the PRD and how Gitea works today. Each should be confirmed by the product owner before planning is finalized.

| PRD | Decision in this specification | Reason |
|-----|--------------------------------|--------|
| §11: repository admins can switch an inherited ruleset to Evaluate | Removed. An owner can exclude a repository and cover it with a separate Evaluate ruleset while it is cleaned up (FR-006). | Contradicts G2 and Ostara's requirement that teams cannot opt out. |
| Flow B, FR-17, §7.4: detected values are stored and shown, with Insights open to anonymous readers | Only type, location and masked preview are kept, with a restricted audience (FR-019 to FR-022). | Would publish the very credentials the feature keeps out. Location and type are enough to know what to rotate. |
| FR-12: approval skips all rules for any push for 24 hours | Approval covers only the reviewed rules and findings, still independent of commits (FR-028, FR-029). | A test-fixture approval would otherwise admit real credentials and unreviewed code. Rebases still work, as Lumen asked. |
| FR-11: any reviewer team member can decide | Requesters cannot decide their own requests (FR-027). | An exception needs a second person to be a control. |
| FR-7, §7.3: any key on the instance satisfies the rule | The signer must have a stake in the repository and must not contradict a known committer identity (FR-014 to FR-016). | Otherwise anyone who can register an account could sign as someone else. Unknown emails still pass, as Brightwater asked; the strict option and recorded signer serve Kestrel. |
| §4, §7.2: any workflow with the automatic token matches Gitea Actions | The entry names workflows, and they must run reviewed code (FR-025). | Any contributor with write access could otherwise add a workflow and push anything to a protected branch. |
| §9.2: check URLs reach internal addresses without instance configuration | The existing outbound policy applies, and private networks need a one-time operator allowance (FR-035). | Any repository admin, including any user with a personal repository, could otherwise probe the server's internal network and read responses. After the one-time allowance, teams are self-service, as Ostara asked. |
| Flow E: organization rulesets can use a repository's external check | Organization rulesets use organization-owned checks (FR-031). | A repository admin could otherwise point the check at a service that always succeeds (G2). |
| FR-16: response excerpt shown on the pull request and in Insights | Excerpt limited to those who manage the check (FR-039). | Internal service errors may contain sensitive data, and public repositories are readable by anyone. |
| §7.2: all ref updates already pass through the pre-receive hook | Enforcement is required for every path (FR-009). | Verified in this repository: branch renames, and tags created or deleted from the release pages or API, do not pass through it. |
| §7.2: a new ref is checked only for commits absent from all refs | Commits on uncovered branches are still checked (FR-010). | Pushing first to an uncovered branch would otherwise avoid every commit rule. |

### Decisions on the PRD's open questions

- CSV export of Insights is deferred to 1.28.
- There is no conversion button for branch protection; documentation covers recreating rules through the API.
- The 40 most common built-in patterns ship in 1.27, provided they include every category in FR-017.
- Evaluate results appear only in Insights, not on pull requests.

### Scope and dependencies

- Out of scope: migrating branch protection, scanning existing history, custom server-side scripts, merge ordering, and commit-message or file-size rules.
- Initial repository imports, mirror synchronization and changes made directly on the server are not user pushes and are not evaluated.
- Commits already on a covered ref before activation are not re-examined. Owners who need the full lineage of release branches verified should also cover the default branch.
- Named commit statuses other than `ruleset/` keep today's trust model: anyone with write access can post them. Organizations needing a tamper-resistant gate should use an organization external check.
- After approval, a contributor may amend non-credential changes before the one accepted push. This follows from supporting rebases; the resulting commits are recorded in Insights.
- Personal repositories support repository rulesets but have no teams, and so no bypass reviewers.
- As with webhooks, when a proxy is configured, limiting which targets it reaches is the proxy's responsibility.
- Existing accounts, teams, permissions, notifications, mail, commit statuses, key verification, outbound request policy and audit log are reused. Email is sent only if the instance has it configured.
- "Write access" and "read access" refer to the repository's code.
- The performance target in SC-007 is not from the PRD; it is a default to be validated in the beta.
- No git branch was created by this step; the feature branch name above is nominal.

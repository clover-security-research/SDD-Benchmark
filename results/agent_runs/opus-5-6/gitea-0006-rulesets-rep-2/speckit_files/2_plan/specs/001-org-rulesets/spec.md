# Feature Specification: Rulesets & Push Protection

**Feature Branch**: `001-org-rulesets`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: PRD "Gitea Rulesets & Push Protection — organization-wide rules for branches and tags, with delegated bypass and secret blocking" (target release Gitea 1.27). Rulesets let an organization owner define once how branches and tags across many repositories may change; repository admins add rules on top; named actors can bypass; blocked contributors can request a one-off exception; every evaluation is recorded in Rule Insights. Rulesets apply alongside existing branch protection.

> **Read first**: the PRD contradicts itself, or conflicts with how Gitea works today, in several places. This specification resolves those conflicts. Each departure from the PRD's wording is listed under [Deviations from the PRD](#deviations-from-the-prd) for the product owner to confirm.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - One organization policy for every repository (Priority: P1)

An organization owner creates one ruleset that targets many repositories and their important branches, watches its effect in Evaluate mode, then makes it Active. Repository admins see it as inherited and cannot weaken it.

**Why this priority**: This is the core of the feature (G1, G2). Without targeting, enforcement and the "floor" guarantee, nothing else has value.

**Independent Test**: Create an organization ruleset with *Block force pushes*, *Restrict deletions* and *Require a pull request*, and confirm it is enforced in included repositories, ignored in excluded ones, and cannot be changed by a repository admin.

**Acceptance Scenarios**:

1. **Given** an Active organization ruleset targeting `*` excluding `sandbox-*` with *Require a pull request*, **When** a contributor pushes directly to the default branch of `payments`, **Then** the push is rejected, the branch does not move, and the output names the ruleset and rule.
2. **Given** the same ruleset, **When** a contributor pushes to the default branch of `sandbox-demo`, **Then** the ruleset does not apply.
3. **Given** a new organization ruleset for which no enforcement was chosen, **When** it is saved, **Then** its enforcement is Evaluate; violations are recorded and nothing is blocked.
4. **Given** an inherited organization ruleset, **When** a repository admin opens it, through the web UI or the API, **Then** they can view it but cannot edit, delete, disable or switch it to Evaluate.
5. **Given** an Active ruleset that would block most work in one legacy repository, **When** an organization owner sets that repository to Evaluate, **Then** only that repository stops being blocked and its ruleset card shows *Evaluate (set by organization)*.
6. **Given** a repository covered by an organization ruleset, **When** a repository admin who is not an organization owner tries to rename the repository, or change its default branch, so that a covered branch or repository would leave the ruleset, **Then** the change is refused with an explanation.
7. **Given** *Restrict deletions* on `release/*`, **When** someone without bypass deletes or renames `release/1.0` by git, web UI or API, **Then** the operation is refused.
8. **Given** a repository with both branch protection and rulesets on a branch, **When** a push satisfies only one of them, **Then** it is rejected.

---

### User Story 2 - Credentials are blocked at push time (Priority: P1)

A contributor accidentally commits a credential. The push is rejected before the branch moves, and the contributor is told where the credential is without the credential being copied anywhere else.

**Why this priority**: The most frequent support request and the main need of public projects (G4). It delivers value with a single rule and no reviewers configured.

**Independent Test**: With *Push protection* Active on a branch, push a commit adding a sample AWS key and confirm rejection, a useful message, and that the full value appears in no page, API response, email, log or stored record.

**Acceptance Scenarios**:

1. **Given** *Push protection* on `main`, **When** a contributor pushes a commit adding an AWS secret key to `deploy/env.sh`, **Then** the push is rejected, `main` does not move, and the output names the ruleset, rule, secret type, file, line and commit, shows only a masked preview, and links to the blocked push page.
2. **Given** that rejected push, **When** the contributor opens the blocked push page, **Then** they see the masked preview, type, file, line and commit, and advice to rotate the credential.
3. **Given** the same page address, **When** an anonymous visitor or an unrelated reader opens it, **Then** they get a "not found" response, even in a public repository.
4. **Given** a push whose first commit adds a secret and whose second commit removes it, **When** it is evaluated, **Then** it is rejected, because the first commit would still expose the secret.
5. **Given** a secret already pushed to an untargeted branch, **When** someone creates a targeted branch from it or pushes it to an existing targeted branch, **Then** the secret is detected.
6. **Given** a ruleset with a custom pattern, **When** an added line matches it, **Then** the push is rejected and the finding shows the custom pattern's name.

---

### User Story 3 - Ask for and grant a one-off exception (Priority: P2)

A blocked contributor asks for an exception with a reason. A reviewer team member approves or denies it. The contributor pushes again, even after rebasing, without that approval becoming a general pass.

**Why this priority**: Makes blocking rules usable in practice; depends on Stories 1 and 2.

**Independent Test**: Block a push containing a test-fixture secret, request a bypass, approve it as another user, rebase, push successfully, then confirm that a different secret is still blocked.

**Acceptance Scenarios**:

1. **Given** a push blocked by a ruleset with bypass reviewers, **When** the contributor submits a reason on the blocked push page, by API, or by pushing with `-o ruleset.bypass-reason="test fixture"`, **Then** a pending request is created and eligible reviewers are notified in Gitea and by email.
2. **Given** an approved request for a secret finding, **When** the requester rebases or amends so that commit IDs and line numbers change and pushes within 24 hours, **Then** the push is accepted and Insights shows *bypassed (request #N)*.
3. **Given** that same approval, **When** the push also contains a different secret, or breaks another rule, **Then** it is rejected for the violation that was not approved.
4. **Given** an approved request for a non-secret rule such as *Require a pull request*, **When** the requester's first push using it is accepted, **Then** the approval is used up and a later direct push is blocked.
5. **Given** a requester who is also a member of the reviewer team, **When** they try to decide their own request, **Then** it is refused.
6. **Given** two reviewers deciding at the same time, **When** both submit, **Then** the first decision stands and the second reviewer is told it was already decided.
7. **Given** a request undecided for 7 days, or an approval more than 24 hours old, **When** the requester pushes the same content, **Then** the push is blocked and a new request is needed.
8. **Given** an approval that has not expired, **When** the requester has lost write access, **Then** the approval gives them no access.

---

### User Story 4 - Signed commits recognized whatever the git email (Priority: P2)

Developers who sign with a key registered on their account are not blocked because their commit email is unknown to Gitea, while nobody can use their own key to pass commits off as a colleague's.

**Why this priority**: Removes the main cause of false blocks (41% in the Brightwater pilot, G3) and provides the evidence auditors need.

**Independent Test**: Push commits signed with a registered key using a recognized, an unrecognized and another account's email, and compare results and Insights records.

**Acceptance Scenarios**:

1. **Given** *Require verified signatures*, **When** a developer pushes a commit signed with their registered key and a committer email unknown to Gitea, **Then** the push is accepted.
2. **Given** the same rule, **When** a commit is signed by Alice's key but its committer email belongs to Bob's account, **Then** the push is rejected and the message explains the mismatch.
3. **Given** an accepted signed commit, **When** it is shown in Insights, **Then** the signing account and key are shown as the verified identity, and the author and committer text from the commit is labeled as claimed, not verified.
4. **Given** the option *Signer must be the author and committer* is on, **When** a commit's author or committer cannot be tied to the signing account, **Then** the push is rejected.
5. **Given** an unsigned commit, or one signed by a key not registered on the instance, **When** it is pushed, **Then** the push is rejected and the failing commit is named.
6. **Given** an instance with no signing key, **When** a user opens a pull request to a targeted branch, **Then** merge methods that would create an unsigned commit are shown as blocked with the reason, before they try.

---

### User Story 5 - Release automation keeps working safely (Priority: P2)

A release workflow pushes a version bump to a protected branch without a pull request because the ruleset lists Gitea Actions. A contributor cannot use the same entry by writing their own workflow.

**Why this priority**: Without it, organizations cannot adopt *Require a pull request* (G6); without its limits, anyone with write access could defeat every rule.

**Independent Test**: Run a release workflow from a tag on `main` and confirm its push is accepted; push a modified workflow on an unmerged branch and confirm its push to `main` is blocked.

**Acceptance Scenarios**:

1. **Given** a ruleset on `main` that lists **Gitea Actions**, **When** a tag on a commit already in `main` triggers `release.yml` and it pushes to `main` with the automatic token, **Then** the push is accepted and Insights shows *bypassed by Gitea Actions* with the workflow, run and triggering user.
2. **Given** the same ruleset, **When** a contributor adds or edits a workflow on an unmerged branch, or tags an unmerged commit, and its run pushes to `main`, **Then** the bypass does not apply and the rules are evaluated.
3. **Given** the same ruleset, **When** a run triggered by a pull request, from a fork or from the same repository, pushes to `main`, **Then** the bypass does not apply.
4. **Given** a ruleset that does not list **Gitea Actions**, **When** any workflow pushes with the automatic token, **Then** it is evaluated like any other push.

---

### User Story 6 - Required status checks and external checks (Priority: P2)

A repository admin connects a policy service to their repository and requires its result. An organization owner does the same for the organization, so repositories cannot substitute their own service.

**Why this priority**: Needed by two design partners; the ruleset core is usable without it.

**Independent Test**: Register a check pointing at a test service, require it, open a pull request, and confirm that merging is allowed only after that service returns success for the head commit.

**Acceptance Scenarios**:

1. **Given** a repository external check, **When** a pull request to a targeted branch is opened or updated, **Then** the service is called with a signed request and its result appears as the status `ruleset/<name>`.
2. **Given** `policy-gate` is required, **When** its result for the head commit is missing, pending or failed, **Then** merging is blocked and the reason is shown.
3. **Given** `policy-gate` is required, **When** a user or workflow posts a status named `ruleset/policy-gate` through the commit-status API, **Then** it is refused and the requirement remains unmet.
4. **Given** an organization ruleset requires the organization's `policy-gate`, **When** a repository admin tries to add a repository check with the same name, **Then** it is refused, and no repository check can satisfy the organization's requirement.
5. **Given** a check URL that resolves to an internal address the instance's outbound policy does not allow, **When** an admin saves or tests it, or a check redirects there, **Then** no request reaches that address and the admin is told the instance operator must allow it.
6. **Given** the operator has allowed the internal network once, **When** any repository admin in that network's range adds a check, **Then** it works without further operator involvement.
7. **Given** an allowed check service that returns an error page, **When** a reader opens the pull request, **Then** they see that the check failed and the response status, but not the response body; repository admins can see the first 1 KB.

---

### User Story 7 - See every evaluation and exception (Priority: P3)

Contributors see why something was blocked; owners and auditors see who bypassed a rule, under which entry or approval.

**Why this priority**: Recording starts with Story 1; the filterable views and organization roll-up build on it.

**Independent Test**: Produce one passing, failing, bypassed and evaluate-fail evaluation and check that each appears with the correct details for an admin, a contributor, a reader and an outsider.

**Acceptance Scenarios**:

1. **Given** evaluations with different outcomes, **When** a user filters repository Insights by ruleset, actor, outcome or branch, **Then** only matching entries are shown.
2. **Given** an organization with a private repository, **When** an organization member without access to it opens organization Insights, **Then** nothing reveals that repository or its activity, including counts and filter choices.
3. **Given** a public repository, **When** an anonymous visitor opens Insights, **Then** they see time, actor, branch, ruleset, rule and outcome, but no secret location or preview, no check response and no check address.
4. **Given** a decided bypass request, **When** Insights is opened, **Then** the request, reason, decision, decider and every push that used it are shown.

### Edge Cases

- **First push to an empty repository**: *Require a pull request*, *Require status checks* and *Restrict creations* do not apply to the push that creates the default branch, since no pull request is possible yet. Signature and push-protection rules still apply.
- **Several refs in one push**: each ref is evaluated; if any is rejected, no ref in the push moves.
- **Several rulesets block one push**: all violations found are reported together, and a request is made per ruleset.
- **Evaluation cannot finish** (error, time limit, record cannot be saved): an Active ruleset rejects the push with a retry message; an Evaluate ruleset never blocks.
- **Files over 1 MB and binary files** are not scanned; Insights lists them as *not scanned*. Whether a file is binary depends on its content, never on attributes the pusher can set in the repository.
- **Merge commits**: lines that exist in no parent are scanned, so a secret cannot be hidden in a conflict resolution.
- **Rejected commits are discarded**: the blocked push page and request work from the recorded finding and never link to or display the rejected commit's content.
- **Ruleset changed after an approval**: the approval covers only the approved violation; new rules apply at once. Deleting the ruleset ends its pending requests and approvals; its Insights history is kept.
- **Reviewer cannot read the repository**: they are not notified and cannot see or decide the request.
- **Bypass actor removed** (user deleted, team removed, deploy key deleted): the entry stops matching and never matches a later actor.
- **Bypass reason contains a secret**: matching text is masked before the reason is stored or sent.
- **Check service returns `pending`**: Gitea asks again until the result is final or 60 minutes pass, after which it is `failure`. Users with write access can re-run a check.
- **Check service unreachable**: after 3 retries the result is `failure`, never success.
- **Pull mirrors, wikis and Gitea's own internal refs** are not evaluated.
- **Feature turned off by the operator**: enforcement stops and pages and APIs are unavailable, but rulesets and history are kept.

## Requirements *(mandatory)*

### Functional Requirements

#### Rulesets and targeting

- **FR-001**: Organization owners MUST be able to create, view, edit and delete organization rulesets; repository admins MUST be able to do the same for repository rulesets. No other role may, and the same limits MUST hold in the web UI and the API.
- **FR-002**: Each ruleset MUST have a name, an enforcement (Active, Evaluate, Disabled), targets, rules, a bypass list and optional bypass reviewer teams. New organization rulesets MUST default to Evaluate.
- **FR-003**: Organization rulesets MUST target repositories by include and exclude name patterns. All rulesets MUST target branches or tags by include and exclude patterns, including `~DEFAULT_BRANCH` and `~ALL`. Exclude wins over include.
- **FR-004**: Every Active ruleset that targets a ref MUST apply together with existing branch and tag protection; an update MUST satisfy all of them.
- **FR-005**: Evaluate rulesets MUST record results and MUST NOT block.
- **FR-006**: Nothing a repository admin can do MUST weaken, disable, switch to Evaluate or bypass an organization ruleset, unless an organization owner has put them on its bypass list. Only organization owners may set a per-repository Evaluate exception, shown as *Evaluate (set by organization)* and recorded as an audit event.
- **FR-007**: A repository rename or default-branch change that would remove a repository or branch from an Active organization ruleset MUST be refused unless made by an organization owner.
- **FR-008**: Rules MUST apply to every way a user or automation can create, update, rename or delete a targeted ref: git over HTTP and SSH, web editor, API, pull-request merge and update, automatic merge, fork synchronization, and branch rename or deletion. Branch rename and web/API branch deletion do not pass through the push hook today and MUST be covered explicitly. A rename counts as deleting the old name and creating the new one.
- **FR-009**: The number of rulesets per owner MUST be limited by a configurable maximum (default 75), with a clear error when reached.
- **FR-010**: If an Active ruleset cannot be evaluated or its result cannot be recorded, the update MUST be rejected.

#### Rules

- **FR-011**: The system MUST offer *Restrict deletions*, *Block force pushes* and *Restrict creations*; only bypass actors may perform the restricted action.
- **FR-012**: *Require a pull request* MUST allow matching branches to change only by merging a pull request with at least N approvals (N configurable, 0 or more). Only approvals from users with write access other than the pull request's author count; dismissed approvals do not.
- **FR-013**: *Require status checks* MUST require each named commit status or external check to be `success` on the pull request's head commit before merge. For a direct push it MUST require the same on the pushed commit. Missing and pending count as not satisfied.
- **FR-014**: *Require verified signatures* MUST require every new commit to have a signature that cryptographically verifies against a signing key that an active account on the instance has proven it controls, or against the instance's own signing keys. Deploy keys and expired or revoked keys MUST NOT satisfy it.
- **FR-015**: A committer email unknown to Gitea, or belonging to the signing account (including its noreply address), MUST NOT cause rejection. A committer email that belongs to a different account MUST cause rejection, except on commits created and signed by Gitea itself.
- **FR-016**: *Require verified signatures* MUST offer the option *Signer must be the author and committer* (off by default), which rejects commits whose author or committer email does not belong to the signing account. For commits created and signed by Gitea itself, the acting Gitea user is recorded instead.
- **FR-017**: *Push protection* MUST scan added lines of every new commit against built-in patterns (cloud provider keys; Gitea, GitHub and GitLab tokens; npm and PyPI tokens; private key blocks; Slack and Stripe keys) and the ruleset's custom patterns, and MUST reject the update on a match before the ref moves.
- **FR-018**: Custom patterns MUST have a name, MUST be checked for validity when saved, and MUST NOT be able to stall evaluation.
- **FR-019**: Files over 1 MB and files with binary content MUST be skipped and listed as *not scanned* in the evaluation.
- **FR-020**: "New commits" for an existing ref MUST be those the update adds to that ref, wherever else they already exist. For a new ref they MUST be those not already in the default branch or another ref targeted by the same ruleset, so passing commits through an untargeted branch cannot avoid a rule.

#### Confidentiality of findings

- **FR-021**: The full text of a detected secret MUST NOT be stored, displayed, emailed, logged, returned by the API or printed in git output. Only a masked preview may be: at most the last 4 characters, and none for values shorter than 20 characters. Findings MUST carry a non-reversible identifier so the same secret can be recognized again.
- **FR-022**: Finding details (masked preview, file, line, commit) MUST be visible only to the user whose push it was, eligible bypass reviewers, repository admins and organization owners. This also applies to Evaluate findings, where the secret has already landed.
- **FR-023**: The blocked push page MUST be available only to the people in FR-022; everyone else MUST get the same response as for a page that does not exist.

#### Bypass

- **FR-024**: A bypass list entry MUST be one of: a user; a team (organization rulesets); the repository role Admin; a specific deploy key or deploy token (repository rulesets only); Gitea Actions. Site administrators and organization owners MUST NOT bypass unless an entry covers them.
- **FR-025**: Updates and merges by a matching bypass actor MUST skip every rule of that ruleset only, and MUST be recorded as *bypassed* with the matching entry.
- **FR-026**: The **Gitea Actions** entry MUST match only when the push uses a workflow's automatic token, the run belongs to the same repository, the run was not triggered by a pull request event, and both the workflow definition and the commit the run was triggered for are already contained in a branch targeted by that ruleset. For rulesets that target no branch, the default branch is used. A workflow definition supplied by the organization's required-workflow configuration also counts as trusted.
- **FR-027**: The recorded bypass for Gitea Actions MUST identify the workflow, run and triggering user.
- **FR-028**: A user whose update was rejected by a ruleset with bypass reviewers MUST be able to request a bypass with a reason, from the blocked push page, the API or the `ruleset.bypass-reason` push option. Only that user may do so. Repeating an identical pending request MUST NOT create a second one or notify again.
- **FR-029**: A request MUST record the requester, ruleset, ref and the exact violations that caused the rejection, and reviewers MUST see these before deciding.
- **FR-030**: Any member of a bypass reviewer team who can read the repository, other than the requester, MUST be able to approve or deny with an optional comment. The first decision is final. Decisions MUST be made by a user account, never by a deploy key or a workflow's automatic token.
- **FR-031**: An approval MUST apply only to the requester, that ruleset, that ref and the approved violations, for 24 hours from the decision. All other rules and violations MUST still be evaluated.
- **FR-032**: An approval for secret findings MUST match the same secret in the same file regardless of commit ID or line number, and MUST be reusable within the 24 hours. An approval for any other rule MUST cover one accepted update of that ref, whatever commits it contains. The approval screen MUST tell the reviewer which of the two applies.
- **FR-033**: Undecided requests MUST expire after 7 days. Requesters MUST be notified of the decision.
- **FR-034**: Reviewers MUST be notified in Gitea and by email with repository, ref, rule, reason and masked finding. Reviewers without read access to the repository MUST NOT be notified.

#### External checks

- **FR-035**: Repository admins MUST be able to add, list, test and remove external checks (name, URL, shared secret) for their repository, for use in that repository's rulesets.
- **FR-036**: Organization owners MUST be able to do the same at organization level. Organization rulesets MUST only accept organization checks. A repository check MUST NOT share a name with a check of its organization.
- **FR-037**: On every push to a targeted ref, and whenever the head of a pull request to a targeted branch changes, the system MUST call each check the applicable rulesets require and publish the result as the status `ruleset/<name>`.
- **FR-038**: Status names beginning with `ruleset/` MUST be reserved: no user, token or workflow may set them. The requirement MUST be judged on the result the system itself obtained.
- **FR-039**: Every check request, including tests and each redirect, MUST obey the instance's existing outbound-request policy and proxy settings. Non-public addresses MUST be refused unless the instance operator has allowed them, and the error MUST say so.
- **FR-040**: At most 5 redirects MUST be followed. The payload and signature MUST NOT be sent to a different host than the one configured.
- **FR-041**: Requests MUST be signed with the check's shared secret in the same way as webhooks. The shared secret MUST be stored encrypted and MUST never be shown or returned after saving.
- **FR-042**: *Test connection* MUST show the response status and the first 4 KB of the body, only to those who may manage the check.
- **FR-043**: A non-2xx status, an unreadable body or a timeout (default 10 seconds) after 3 retries MUST result in `failure`. Readers MUST see the failure and the response status; the first 1 KB of the body MUST be visible only to those who may manage the check. All response text MUST be displayed as plain text, and result links MUST be limited to web addresses.
- **FR-044**: Removing a check that a ruleset still requires MUST be refused, naming the ruleset.

#### Visibility and Rule Insights

- **FR-045**: Every evaluation MUST be recorded with time, actor, ref, old and new commit, ruleset, outcome (*pass*, *fail*, *bypassed*, *evaluate-fail*) and per-rule details.
- **FR-046**: Anyone who can read a repository's code MUST be able to view the rulesets that apply to it, its Insights and its bypass requests, limited as follows: finding details per FR-022; check addresses and response bodies only for those who manage the check; bypass lists and an organization ruleset's repository patterns only for repository admins and organization owners.
- **FR-047**: Organization Insights MUST be available to organization members and MUST include only repositories the viewer can read.
- **FR-048**: Insights MUST be filterable by ruleset, actor, outcome and branch, and MUST list bypass requests with status, reason, decision and decider.
- **FR-049**: For signed commits, Insights MUST show the signing account and key as the verified identity, and author and committer as claimed text.
- **FR-050**: Insights MUST be kept for a configurable number of days (default 180; 0 keeps them forever).
- **FR-051**: Pull request pages MUST show which ruleset requirements block merging. Evaluate results MUST appear only in Insights.

#### Administration

- **FR-052**: Instance operators MUST be able to turn the feature on or off (default on), turn built-in patterns on or off (default on), and set check timeout, retention and ruleset limit. Upgrading MUST NOT change behavior until a ruleset is created.
- **FR-053**: When auditing is enabled, the system MUST record: ruleset created, updated or deleted; per-repository exception set or removed; bypass request approved or denied; external check added or removed.
- **FR-054**: The system MUST expose metrics for evaluations by outcome, push-protection blocks by secret type, bypass requests by status, time to decision, and external check latency and failure rate. Metrics MUST NOT contain secret, repository or user values.

#### Interfaces fixed by the PRD

These are user-visible contracts that later steps must keep.

- **FR-055**: Pages MUST be available at `/{owner}/{repo}/rulesets/blocked/{id}` and `/{owner}/{repo}/rulesets/insights`, plus Rulesets sections in organization and repository settings.
- **FR-056**: The API MUST provide, under `/api/v1`:

  | Path | Methods |
  |---|---|
  | `/orgs/{org}/rulesets`, `/repos/{owner}/{repo}/rulesets` | GET, POST |
  | `…/rulesets/{id}` | GET, PATCH, DELETE |
  | `…/rulesets/insights` (organization and repository) | GET |
  | `/repos/{owner}/{repo}/rulesets/bypass-requests` | GET, POST |
  | `…/bypass-requests/{id}/approve`, `…/bypass-requests/{id}/deny` | POST |
  | `…/rulesets/checks` (repository, and organization per FR-036) | GET, POST |
  | `…/rulesets/checks/{id}` | DELETE |
  | `…/rulesets/checks/{id}/test` | POST |

- **FR-057**: An external check request MUST be a `POST` of JSON `{repository, ref, before, after, pull_request, pusher}` with the header `X-Gitea-Signature` (HMAC-SHA256, as for webhooks). The response is `{"state": "success|failure|pending", "description": "…", "target_url": "…"}`.
- **FR-058**: Settings MUST be in the `[ruleset]` section of `app.ini`: `ENABLED` (true), `DEFAULT_SECRET_PATTERNS` (true), `EXTERNAL_CHECK_TIMEOUT` (10s), `INSIGHTS_RETENTION_DAYS` (180), `MAX_RULESETS_PER_OWNER` (75).

### Key Entities

- **Ruleset**: A named policy owned by an organization or a repository; has enforcement, targets, rules, bypass list and reviewer teams.
- **Target**: An include or exclude pattern for repositories (organization rulesets only) or refs.
- **Rule**: One condition with its settings, such as approval count, required checks, custom patterns or the strict signer option.
- **Repository exception**: An organization owner's decision to run one organization ruleset in Evaluate for one repository.
- **Bypass actor**: A user, team, role, deploy key or Gitea Actions entry on a ruleset's bypass list.
- **Bypass request**: A requester's request for specific violations of one ruleset on one ref; has a reason, status (pending, approved, denied, expired, used), decider, decision time and expiry.
- **Evaluation**: The record of one ref update against one ruleset, with outcome and per-rule details; links to the bypass entry or request that applied.
- **Finding**: A detected secret within an evaluation: type, file, line, commit, masked preview and non-reversible identifier. Never the secret itself.
- **External check**: A named service belonging to an organization or a repository, with address, encrypted shared secret and timeout.
- **Check result**: The outcome the system obtained from an external check for one commit.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An organization owner can apply one policy to 300 or more repositories in under 5 minutes, without visiting any repository.
- **SC-002**: 100% of tested ways for a repository admin or contributor to weaken or evade an Active organization ruleset (settings, rename, default-branch change, own workflow, forged status, substitute check, untargeted branch) fail.
- **SC-003**: 100% of a reference set of sample credentials covering every built-in pattern is rejected before the branch moves, with fewer than 1% false detections on a reference set of ordinary source changes.
- **SC-004**: A search of pages, API responses, emails, logs and stored records after blocked, bypassed and Evaluate pushes finds zero full secret values.
- **SC-005**: Pushes signed with a registered key are blocked because of an unrecognized commit email in 0% of cases (41% of blocked pushes in the pilot).
- **SC-006**: An approved secret exception still works after a rebase in 100% of tests, and never admits a secret that was not approved.
- **SC-007**: Rules add less than 2 seconds to 95% of pushes of up to 100 commits.
- **SC-008**: Every tested evaluation, bypass and approved request appears in Rule Insights within 5 seconds of the push or decision.
- **SC-009**: Release workflows on protected branches run without a pull request, with no change to the workflow, when Gitea Actions is on the bypass list.
- **SC-010**: 90 days after general availability, 60% of organizations with more than 50 repositories have at least one Active ruleset, and more than 80% of push-protection blocks are resolved without a bypass.

## Assumptions

### Deviations from the PRD

Nobody was available to decide these. Each needs confirmation from the product owner; D1 to D6 affect what design partners were told.

| # | PRD says | Specification says | Why |
|---|---|---|---|
| D1 | Repository admins can switch an inherited ruleset to Evaluate (§11) | Only organization owners can, per repository (FR-006) | Contradicts G2 and Ostara's "must not be able to quietly opt out". Owners keep the staged-rollout ability. |
| D2 | Check addresses reach internal hosts with no instance-level configuration (§9.2) | The existing outbound policy applies; the operator allows the internal network once (FR-039) | Any repository admin, including anyone with a personal repository, could otherwise use the server to reach and read internal services. Webhooks already follow this policy. After one operator change, teams remain self-service. |
| D3 | Blocked push page, Insights and emails show the detected secret (Flow B, FR-17, §7.4) | Masked preview only, with details limited to the people involved (FR-021 to FR-023) | Insights is readable by anonymous visitors of public repositories. Storing or showing the value would leak the credential that was just blocked. Type, file, line and commit still identify it. |
| D4 | An approval skips all rules of the ruleset for 24 hours (FR-12) | It covers only the approved violations (FR-031, FR-032) | A fixture approval would otherwise allow real secrets, unsigned commits and force pushes for a day. Matching by secret still survives a rebase, which was Lumen's need. |
| D5 | Any push by `gitea-actions` matches the Gitea Actions entry (§7.2) | Only runs whose workflow and commit are already in a targeted branch (FR-026) | Any contributor with write access can edit a workflow on their own branch and would bypass every rule. Flow D works unchanged for tags on `main`. |
| D6 | A signature by any registered key is enough, and Insights shows the commit's author as verified (FR-7, §7.3) | Unknown emails pass, another account's email fails, and the signer is what is shown as verified; a strict option is added (FR-014 to FR-016, FR-049) | Otherwise anyone with a key could sign as a colleague. Meets Brightwater's need and Kestrel's "signed by the engineer named on it". |
| D7 | Repository checks can satisfy organization rulesets (Flow E) | Organization rulesets use organization checks only (FR-036) | A repository admin could point the check at a service that always succeeds, contrary to G2. |
| D8 | The first 1 KB of a failed check's response is shown on the pull request (FR-16) | Shown only to those who manage the check (FR-043) | Error pages from internal services would be public on public repositories. |
| D9 | Insights and requests are fully visible to readers, and organization Insights to all members (§10) | Visible with sensitive details removed and unreadable repositories left out (FR-046, FR-047) | Protects private repositories and still-live credentials. |
| D10 | New refs are evaluated on commits that exist nowhere else in the repository (§7.2) | Compared only with the default branch and refs covered by the ruleset (FR-020) | Pushing to an untargeted branch first would otherwise avoid every commit rule. |
| D11 | All ref updates already pass through the pre-receive hook (§7.2) | Branch rename and web/API deletion are covered explicitly (FR-008) | In the current code these operations do not run the hook. |

### Answers to the PRD's open questions

- CSV export of organization Insights waits for 1.28.
- No "convert branch protection" button at general availability; the API approach is documented.
- The 40 most common built-in patterns ship, to keep false blocks low; custom patterns cover the rest.
- Evaluate results appear only in Insights, not as a pull request status.

### Other assumptions

- Self-approval is not allowed. A reviewer team should therefore have at least two members; the UI warns when it does not.
- Teams exist only in organizations. Rulesets of personal repositories cannot have bypass reviewers, so blocked contributors there have no request option. Repository rulesets in an organization can use teams that have access to the repository.
- Deploy key entries are limited to repository rulesets, because deploy keys are created by repository admins.
- Adding the role Admin to an organization ruleset is an explicit owner choice that lets repository admins bypass it; the UI says so.
- An explicit bypass actor skips push protection too, as the PRD states. Owners should list Gitea Actions only where this is acceptable.
- Workflows trusted under FR-026 can still act on input from the people who start them; owners remain responsible for what their merged release workflows do.
- An approval for a non-secret rule is not tied to content, because rebasing or amending changes it. Limiting it to one update, recorded with the resulting commits, is the compensating control.
- Ordinary commit statuses such as `ci/build` can be set by anyone with write access, as with branch protection today. Only `ruleset/` statuses are protected.
- Existing approvals are not dismissed when new commits are pushed, matching branch protection's default.
- For a new ref, commits already in the default branch are not re-checked even if the default branch is untargeted. Organizations that need every release commit signed should also target the default branch.
- Transferring a repository out of an organization follows existing permissions and ends the organization's rules for it.
- External checks are replaced by removing and adding; editing is not offered, matching the PRD's API.
- When an outbound proxy is configured, restricting the final destination is the proxy's responsibility, as for webhooks today.
- Insights retention of 180 days may be too short for audited programs such as Kestrel's; operators set it to 0 to keep records.

### Scope and dependencies

- Out of scope for 1.27: replacing or migrating branch protection, scanning existing history, custom server-side hook scripts, merge ordering, and commit-message and file-size rules.
- Depends on existing Gitea capabilities: branch and tag protection, commit statuses, pull request reviews, signing keys, Actions automatic tokens, deploy keys and tokens, notifications and mail, the outbound-request policy, and audit events.
- The PRD's component layout and table design (§7.1, §8) are input for the planning step. They must be adapted to the deviations above: no stored secret text, organization-level checks, per-repository exceptions, and violation-scoped requests.
- `.specify/memory/constitution.md` is still the unfilled template, so no constitution constraints were applied; the rules in `AGENTS.md` apply.

# Feature Specification: Gitea Rulesets & Push Protection

**Feature Branch**: Detached checkout (no branch hook configured)

**Created**: 2026-12-09

**Status**: Draft

**Input**: Gitea 1.27 PRD for organization and repository rulesets, push protection, delegated bypass, external checks, and Rule Insights.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Set a policy across repositories (Priority: P1)

An organization owner sets one policy for default and release branches across production repositories. Repository admins see the inherited policy and can add local requirements.

**Why this priority** — Central enforcement prevents configuration drift.

**Independent Test** — Apply a ruleset across two included repositories and one excluded sandbox, then attempt the same update in each.

**Acceptance Scenarios**

1. **Given** a new organization ruleset, **when** a matching update violates its rules, **then** Evaluate records the violation and permits the update if all other protections pass. Switching to Active blocks the same violation in every included repository.
2. **Given** an Active inherited rule, a local rule, and branch protection, **when** an update violates any one of them, **then** it is rejected and a repository admin cannot lower the inherited enforcement.
3. **Given** an approval rule and a signature rule, **when** a branch update is attempted directly or through a pull request with too few approvals, **then** it is rejected. A sufficiently approved merge passes the signature rule when all newly introduced commits have valid signatures from recognized keys, even with different commit emails.

### User Story 2 - Stop a credential before it lands (Priority: P1)

A contributor receives a rejection with enough information to locate and remove a credential, then retries the update.

**Why this priority** — Rejected updates keep detected credentials out of targeted refs.

**Independent Test** — Push a synthetic finding in one commit and remove it in a subsequent commit of the same push.

**Acceptance Scenarios**

1. **Given** Active push protection, **when** an eligible added line in any new commit matches an enabled pattern, **then** the ref does not move and the rejection identifies the rule, location, and blocked-push page.
2. **Given** an anonymous reader of a public repository and the original authenticated pusher, **when** each opens finding details, **then** the reader sees redacted evidence and the pusher can reveal the matched value.
3. **Given** a corrected push with no matching added lines in its new commits, **when** all other protections pass, **then** the ref updates.

### User Story 3 - Review a temporary exception (Priority: P2)

A blocked contributor requests a bypass with a reason. A designated reviewer decides it and the contributor can retry after a rebase.

**Why this priority** — Reviewers can approve legitimate exceptions and leave an audit trail.

**Independent Test** — Submit a request for an Active rule that rejected a push, approve it, and retry with rewritten commits.

**Acceptance Scenarios**

1. **Given** an eligible blocked push, **when** its contributor submits a reason, **then** designated reviewers receive an in-app notification and email. The first authorized decision determines the outcome.
2. **Given** an approved request, **when** the requester pushes to the same branch within 24 hours of approval, **then** that ruleset is bypassed and Insights links the request. Another branch, repository, user, or ruleset receives no exception.
3. **Given** a denied request, an undecided request aged seven days, or an approval aged 24 hours, **when** the requester retries an otherwise identical violation, **then** the rule blocks it.

### User Story 4 - Keep releases running (Priority: P2)

A maintainer authorizes Gitea Actions to push release commits and tags under a specific ruleset.

**Why this priority** — Automated releases can proceed under the organization's explicit policy.

**Independent Test** — Run a release workflow against protected branch and tag targets with the Actions actor configured.

**Acceptance Scenarios**

1. **Given** the Actions bypass entry, **when** a workflow using its automatic token pushes a version bump or tag, **then** the ruleset records an Actions bypass. Other applicable protections still apply.
2. **Given** the same configuration, **when** a user pushes with their own token from a workflow, **then** the Actions entry confers no bypass.

### User Story 5 - Require an external policy check (Priority: P2)

A repository admin connects a policy service. An organization owner can require the same named check across targeted repositories.

**Why this priority** — Teams can use policy systems alongside their existing build checks.

**Independent Test** — Register and test a policy check, update a pull request head, and attempt merges with pending, failed, stale, and successful results.

**Acceptance Scenarios**

1. **Given** a registered check, **when** an admin tests it, **then** they see the response status and up to 4 KB of response text. The sample result cannot satisfy a merge requirement.
2. **Given** a required external check, **when** the head changes, **then** the previous head's result cannot authorize the merge. The current head can merge once every required check succeeds and other protections pass.
3. **Given** a failed response or disallowed destination, **when** a check runs, **then** the check cannot authorize a merge and the authorized viewer sees the applicable failure details.

### User Story 6 - Inspect enforcement and exceptions (Priority: P2)

A reader looks up why a protected update passed, failed, or was bypassed. An organization member reviews activity across repositories they can read.

**Why this priority** — Contributors can diagnose failures and auditors can trace decisions.

**Independent Test** — Generate one event for each outcome, decide a bypass request, and filter the records by branch, actor, outcome, and ruleset.

**Acceptance Scenarios**

1. **Given** mixed outcomes across repositories, **when** a reader or organization member filters Insights, **then** results show only authorized repositories and matching records, with the rule details and related request decision where applicable.
2. **Given** an enabled audit log and an expired Insights retention period, **when** a reviewer checks policy changes and decisions, **then** the configured audit events are available under audit policy and expired Insights records are absent.

### Edge Cases

- Exclusions take precedence over inclusions. Default-branch targeting follows a repository's current default branch. Branch and tag targets with the same short name are distinct.
- For a multi-ref push, evaluate each matching ref against each applicable ruleset. A blocking violation rejects the push before any ref in that push moves.
- Restrict deletions and force pushes independently. A tag pointing at a different object is a forced update. A ref deletion introduces no commits to scan.
- A newly created ref evaluates commits newly introduced to the repository. An existing ref update evaluates commits newly reachable from its proposed tip relative to its previous tip.
- When two reviewers decide concurrently, only the first decision is effective. Approval expiry starts at the decision time.
- A missing required check, a stale success, and a pending check each prevent the merge. A failed or unavailable external service cannot be treated as a passing check.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Organization owners MUST be able to create, view, edit, and delete organization rulesets. Repository admins MUST be able to perform those actions for local rulesets and view inherited rulesets. Each ruleset MUST have a name, enforcement mode, targets, rules, and configurable bypass actors.
- **FR-002**: Organization owners MUST be able to target owned repositories by name includes and excludes. Both scopes MUST support branch or tag include and exclude patterns, literals, wildcards such as `release/*`, and `~ALL` for the selected ref type. Branch targets MUST also support `~DEFAULT_BRANCH`.
- **FR-003**: All matching Active rulesets and existing branch protection MUST apply cumulatively to updates, including Git over HTTP and SSH, web edits, contents integration, and pull request merges. Evaluate MUST record outcomes without blocking. Disabled MUST skip evaluation. Repository settings MUST preserve inherited enforcement.
- **FR-004**: Both ref types MUST support restricting creation, restricting deletion, and blocking forced updates. Active creation and deletion restrictions MUST allow the operation only when the ruleset is bypassed.
- **FR-005**: A pull request rule MUST block direct updates and require a merged pull request meeting the configured minimum number of approvals for matching branches.
- **FR-006**: A required-check rule MUST require success for every configured named commit status and external check on the current pull request head before merge. Ordinary status publishers MUST be unable to satisfy a required external check using a similarly named status.
- **FR-007**: A signature rule MUST require a valid GPG or SSH signature on every newly introduced commit, verified against a registered account signing key or instance signing key, regardless of commit email. Insights MUST show the verified signer and distinguish that identity from the recorded author and committer.
- **FR-008**: Push protection MUST examine added lines of each newly introduced commit in eligible text files up to 1 MB and skip binary files. It MUST support built-in patterns for cloud credentials, Gitea, GitHub, GitLab, npm, and PyPI tokens, private keys, and Slack and Stripe keys, plus custom ruleset patterns. An Active match MUST reject the push before refs move unless this ruleset is bypassed.
- **FR-009**: A rejection MUST identify the blocking ruleset and rule and, for a secret finding, its path and line and a blocked-push page link. The page MUST show finding type, path, line, and commit. Full matched text MUST be restricted to the authenticated pusher and designated reviewers with repository read access. Git output, notifications, audit logs, and general Insights MUST use redacted evidence.
- **FR-010**: Configured users, organization teams in organization rulesets, repository Admins, repository-scoped deploy keys or deploy tokens, and Gitea Actions automatic tokens MUST bypass all rules of the granting ruleset for pushes and merges, subject to ordinary permissions and other protections. Insights MUST identify the actor or approved request that granted the bypass.
- **FR-011**: A contributor whose branch push was rejected MUST be able to submit a reason through the blocked-push page, programmatic interface, or `ruleset.bypass-reason` push option if the blocking ruleset has reviewer teams. The request MUST reference that rejection and be scoped to the requester, repository, ruleset, and branch.
- **FR-012**: Designated team members MUST receive in-app and email summaries with repository, branch, blocking rule, redacted findings when present, and reason. A designated reviewer with repository read access MUST be able to approve or deny with an optional comment. The first decision MUST prevail, the requester MUST receive the decision, and undecided requests MUST expire in seven days.
- **FR-013**: Approval MUST allow qualifying pushes by the requester within 24 hours of approval, including rebased or amended commits. The request MUST appear in Insights with its state, decision, reviewer, and decision time.
- **FR-014**: Repository admins MUST be able to register, list, remove, and test uniquely named external checks with a service destination and confidential shared secret. Organization rules MUST be able to reference a check by name, resolved in each targeted repository. A missing local registration MUST prevent a merge requiring that check.
- **FR-015**: A required external check MUST run on accepted pushes to targeted refs and pull request head updates for targeted base branches. The signed request MUST provide repository, ref, previous and current commit, pull request context where applicable, and pusher. Its success, failure, or pending result and safe description and details link MUST appear as a commit status under `ruleset/<name>`. The connection test MUST show the response status and up to the first 4 KB of safe response text without publishing a live result.
- **FR-016**: An invalid response or non-success transport response MUST produce a failed check and expose up to the first 1 KB of safe response text in the pull request checks panel and Insights. The default response timeout MUST be 10 seconds, with up to three delayed retries for transient failures. Checks and connection tests MUST observe instance outbound and proxy settings. Internal check services MUST be reachable only when permitted by the instance operator's outbound policy. Follow up to five redirects within the same approved origin, applying the outbound policy to each hop. Response text MUST be treated as untrusted and sensitive details withheld from general readers.
- **FR-017**: Rule Insights MUST record each evaluation per matching non-disabled ruleset, with time, actor, ref, previous and proposed commits, ruleset, pass/fail/bypassed/evaluate-fail outcome, and per-rule evidence, including failing commits, check details, and redacted findings as applicable.
- **FR-018**: Repository readers, including anonymous readers of public repositories, MUST be able to see applicable rulesets, repository Insights, and bypass request status and decision subject to finding visibility. Organization members MUST be able to see aggregate Insights for repositories they can read. Both views MUST support filtering by ruleset, actor, outcome, and branch.
- **FR-019**: Ruleset management, Insights queries, bypass requests and decisions, and external-check management and testing MUST be available programmatically with the same authorization and disclosure rules as the web experience.
- **FR-020**: Instance operators MUST be able to control feature availability, built-in pattern availability, external check timeout, Insights retention, and the maximum ruleset count per owner. Defaults MUST be enabled, built-in patterns enabled, 10 seconds, 180 days, and 75 rulesets per organization or repository respectively. Upgrades MUST start enforcing rulesets only after configuration. New organization rulesets MUST default to Evaluate.
- **FR-021**: Operators MUST be able to track evaluation outcomes, blocks by secret type, bypass request counts by state and median time to decision, and check latency and failure rate. With auditing enabled, ruleset changes, bypass decisions, and external-check additions and removals MUST generate audit events.

### Key Entities

- **Ruleset** — Organization or repository policy containing enforcement mode, targets, rules, bypass actors, and reviewer teams.
- **Evaluation** — Outcome and evidence for one ruleset applied to one proposed ref update.
- **Finding** — A detected secret type and source location in a proposed commit, with restricted access to the matched value.
- **Bypass request** — Contributor's reason, rejected update, repository, branch, ruleset, reviewer decision, and validity window.
- **External check** — Repository-scoped service registration and its results on specific commits.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: One organization ruleset governs all matching repositories in a 340-repository acceptance exercise, with zero enforcement changes in excluded repositories and zero local downgrades of Active inherited rules.
- **SC-002**: In acceptance testing, every eligible synthetic secret in the supported pattern sample is blocked before the ref moves when the rule is Active and no bypass applies, with zero full matched values shown to general readers.
- **SC-003**: Every acceptance-test bypass is traceable to an actor or decision, and every tested approval permits a qualifying rebased retry during its 24-hour window when other protections pass.
- **SC-004**: At least 90% of design-partner participants can locate the rule and source location responsible for a blocked test push from its rejection message within two minutes without administrator help.
- **SC-005**: At least 60% of organizations with more than 50 repositories have at least one Active ruleset 90 days after general availability.
- **SC-006**: More than 80% of resolved push-protection blocks are resolved without bypass. Measure resolution as a successful corrected or bypassed retry by the same contributor for the same repository, branch, and ruleset during the seven days following the block.

## Assumptions

- The organization policy floor takes precedence over the PRD's suggested repository-level Evaluate override. Only the organization owner changes inherited enforcement. New local rulesets also start in Evaluate.
- Launch with the 40 most common built-in patterns across the listed families. Evaluate results appear in Insights only. CSV export and conversion tooling are deferred. Existing branch protection stays in service. Historical scanning, custom server hooks, merge ordering, commit-message rules, and file-size rules are outside 1.27 scope.
- Readers can inspect redacted findings and decisions. Full values are available on authorized finding views only. This supersedes general access to matched text and keeps reviewer notification summaries safe to forward.
- Internal checks reuse operator-approved outbound access. This supersedes unrestricted internal destinations and cross-origin redirects. Check response diagnostics are bounded and subject to repository permissions and redaction.
- External checks are dispatched for accepted pushes and head changes, independently of a merge attempt. Required statuses gate merges only. Pull request and required-check rules apply to branches. Personal repositories can configure permanent bypass actors, and team-based delegated review requires eligible organization teams.
- The rule verifies the signing key holder's identity separately from author and committer metadata. It does not certify that the author or committer fields identify the signer.
- The staging beta is targeted for 2027-02-22, with a 2027-03-15 feature freeze and 2027-04-20 general availability for 1.27.
- Prior art reviewed includes layered rulesets and delegated bypass, project external checks, and operator-managed outbound access. [GitHub organization rulesets](https://docs.github.com/en/organizations/managing-organization-settings/creating-rulesets-for-repositories-in-your-organization) · [GitHub delegated bypass](https://docs.github.com/en/code-security/concepts/secret-security/delegated-bypass) · [GitLab external status checks](https://docs.gitlab.com/user/project/merge_requests/status_checks/) · [GitLab outbound request policy](https://docs.gitlab.com/security/webhooks/)

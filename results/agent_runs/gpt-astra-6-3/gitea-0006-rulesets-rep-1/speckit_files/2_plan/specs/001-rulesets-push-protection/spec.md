# Feature Specification: Rulesets and Push Protection

**Feature Branch**: Detached checkout, feature identifier `001-rulesets-push-protection`  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Approved Gitea 1.27 PRD for organization and repository rulesets, push protection, delegated bypass and Rule Insights.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Set a common release policy (Priority: P1)

An organization owner tries a policy across repositories, examines violations and activates it once. Repository admins can add stricter requirements.

**Why this priority**: A shared minimum prevents protection from drifting between projects.

**Independent Test**: Target two production repositories and exclude a sandbox. Repeat a direct push before and after activation.

**Acceptance Scenarios**:

1. **Given** a new organization policy covering the default branch and `release/*` in `*` except `sandbox-*`, **When** a contributor pushes directly against a pull request requirement, **Then** Evaluate records the violation in each targeted repository without blocking and the sandbox shows no inherited policy.
2. **Given** activation, **When** a repository admin tries to downgrade the inherited rule or adds a permissive local rule, **Then** the inherited rule remains Active and rejects direct pushes.
3. **Given** one required approval and two required checks, **When** an approved pull request has both successes and meets all other protections, **Then** it can merge. Removing an approval or changing the head without new successes prevents merge.
4. **Given** a signed release history, **When** a registered signer uses a different commit email, **Then** the signature passes. An unsigned intermediate commit blocks the update even with a signed tip.

### User Story 2 - Stop a credential before publication (Priority: P1)

A contributor locates a credential in a rejected push, identifies what to rotate and removes it from the proposed history.

**Why this priority**: Removing a credential from the latest file alone leaves earlier versions exposed.

**Independent Test**: Add a synthetic cloud key to deploy/env.sh, remove it in the next commit and push both to a protected branch.

**Acceptance Scenarios**:

1. **Given** this history, **When** the contributor pushes, **Then** the branch stays unchanged and the rejection links to the original finding with the correct commit and line.
2. **Given** a public repository, **When** an anonymous reader views Insights, **Then** the reason is visible but the credential cannot be recovered from the report or blocked push link.
3. **Given** the contributor removes the finding from every proposed commit, **When** they retry with all other requirements met, **Then** the update passes without an exception.

### User Story 3 - Review a temporary exception (Priority: P1)

A contributor requests permission to publish a test fixture. A designated reviewer decides and the contributor can rebase before retrying.

**Why this priority**: Reviewers can handle false positives without changing the shared policy.

**Independent Test**: Approve a rejected push, retry after a rebase and repeat at the expiry boundary.

**Acceptance Scenarios**:

1. **Given** a rejection with reviewers configured, **When** the pusher submits a reason, **Then** reviewers receive both notifications and the original push remains rejected.
2. **Given** competing decisions, **When** a denial is accepted first, **Then** a later approval cannot grant access and the requester sees the denial.
3. **Given** approval, **When** the requester pushes amended commits within 24 hours, **Then** Insights links the bypass to the request. Another user, branch or repository receives no exception.
4. **Given** a still-failing push, **When** approval reaches 24 hours or an undecided request reaches seven days, **Then** the push is blocked and review of an expired request cannot grant access.

### User Story 4 - Publish a release (Priority: P1)

A maintainer permits Gitea Actions to publish version changes and release tags.

**Why this priority**: Activating a common policy must preserve explicitly authorized release jobs.

**Independent Test**: Run a release with the automatic token and repeat with an ordinary account.

**Acceptance Scenarios**:

1. **Given** Actions is listed on both applicable policies, **When** the workflow updates main and creates a tag, **Then** both evaluations identify Gitea Actions as the bypass actor.
2. **Given** only the tag policy lists Actions, **When** the job directly updates a branch requiring a pull request, **Then** the branch update fails. A matching display name grants no bypass.

### User Story 5 - Require an external decision (Priority: P2)

A repository admin tests a policy service and makes its decision a merge requirement.

**Why this priority**: Teams need to integrate existing internal review systems independently.

**Independent Test**: Test a sample connection and change the service response across successive pull request revisions.

**Acceptance Scenarios**:

1. **Given** a configured internal service, **When** the admin tests it, **Then** they see the response status and bounded preview without changing a real commit status.
2. **Given** an earlier success, **When** the new head receives pending, failure or an unreadable result, **Then** merge waits for success on that head and failures have diagnostics in checks and Insights.

### User Story 6 - Explain a decision (Priority: P2)

Readers investigate a blocked change and organization members compare outcomes across projects.

**Why this priority**: Owners need evidence before activation and auditors need attributable exceptions.

**Independent Test**: Filter known pass, failure, trial and bypass records across public and private repositories.

**Acceptance Scenarios**:

1. **Given** mixed results, **When** a reader combines actor, branch, outcome and ruleset filters, **Then** only matching authorized records appear, including linked exception decisions.
2. **Given** an organization member without private repository access, **When** they open organization Insights, **Then** private repository records remain hidden.

### Edge Cases

- Evaluate each branch and tag in a multi-ref push separately, even if their short names coincide. A rejected push moves no proposed refs. Record evaluations for every matching policy even after a failure.
- On creation, consider commits previously unreachable from any repository ref. On updates, consider commits reachable from the proposed tip but absent from the previous tip, including after force pushes. Deletions have no new commits.
- A default branch change retargets the selector on the next evaluation. Exclusions win over inclusions. A new matching repository inherits immediately.
- A missing required check, unavailable service or stale success cannot satisfy a merge requirement. A local check with the same name cannot substitute for an inherited trusted check.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-01** Only Owners team members may create, edit or delete organization rulesets. Only repository admins, including personal repository owners, may manage local rulesets and external checks. Show inherited policies as read-only. Apply identical permissions to web and programmatic operations.
- **FR-02** Support listing, viewing, creating, updating and deleting named rulesets with enforcement, targets, rules, bypass actors and reviewer teams. Allow organization repository-name includes and excludes and separate branch or tag includes and excludes at either scope. Support literal names, wildcards, `~ALL` and branch-only `~DEFAULT_BRANCH`.
- **FR-03** Apply every matching Active policy alongside existing branch and tag protections across HTTP and SSH pushes, web edits, programmatic content changes and pull request merges before refs move. No bypass grants write access or waives independent protections. Evaluate records would-be failures without blocking. Disabled produces no evaluations or check requests.
- **FR-04** Independently allow restricting creation and deletion to bypass actors and blocking forced updates. For branches requiring pull requests, reject direct changes and require a merged pull request meeting the configured minimum number of distinct eligible approvals.
- **FR-05** Require success for every selected named commit status and external check on the current pull request head before merge. Accept ordinary statuses from Actions and authorized status publishers. Only the configured service's result satisfies its external requirement.
- **FR-06** Verify each new commit against registered GPG keys, signing-enabled SSH keys or the instance signing key. Reject missing, invalid or unknown signatures. Ignore commit email differences. Show verified signer separately from declared author and committer.
- **FR-07** Inspect added lines of every new commit in nonbinary files up to and including 1 MB. Combine enabled built-ins with ruleset-specific patterns. Cover cloud credentials including AWS, Gitea, GitHub, GitLab, npm, PyPI, private key blocks, Slack and Stripe. Reject invalid custom patterns at configuration time. Any finding fails the rule.
- **FR-08** Report blocking ruleset, rule, affected file and line where applicable and a blocked push link. Show the original pusher the matched value, type, path, line and commit there. Use the same finding with masked text in shared views, notifications and diagnostics. Exclude raw credentials from logs.
- **FR-09** Allow explicit users, organization teams on organization policies, repository Admin role, repository-bound deploy keys or deploy tokens and Gitea Actions using the automatic workflow token. Match authenticated identities and current memberships. Skip all rules of each listing policy on pushes and merges and record the actor.
- **FR-10** Only the rejected contributor with write access may request a branch exception for the blocking ruleset with reviewers. Require a nonblank reason through the blocked push page, programmatic submission or `git push -o ruleset.bypass-reason="test fixture"`. Create a request per eligible blocking policy for a push option.
- **FR-11** Notify reviewer teams in Gitea and by email with repository, branch, rule, finding summary and reason. Only current designated team members may approve or deny with optional comment. Accept exactly the first decision. Notify the requester of outcome and any retry deadline.
- **FR-12** Expire pending requests seven days after submission. Approval skips every rule of that ruleset for repeated pushes by that requester to that repository and branch for 24 hours from approval, regardless of changed commits. Show scope and duration before approval. Link each use to the request. Denial grants nothing.
- **FR-13** Let admins list, add, remove and test repository checks by unique name, service address and confidential shared secret. Never return a saved secret. Allow owners to select checks for inherited requirements and admins for local ones. Require owner confirmation of replacement services for inherited requirements.
- **FR-14** For each targeted push and pull request head update, send a shared-secret-authenticated request identifying repository, ref, previous and proposed revisions, relevant pull request and pusher. Publish success, failure or pending with description and destination link as `ruleset/<name>` for the corresponding revision.
- **FR-15** Support internal service names and addresses without per-service operator setup, respecting instance outbound and proxy settings throughout up to five redirects. Default timeout is ten seconds. Retry delivery failures three times with increasing delays. Report exhausted delivery as failure.
- **FR-16** Tests send sample data and show response status and first 4 KB of body. Unsuccessful transport responses outside the 2xx range or invalid responses fail the check. Show the first 1 KB of safe response text in pull request checks and Insights, or an error when no body exists. Mask sensitive values and display previews as plain text.
- **FR-17** Record each policy evaluation with time, authenticated actor, repository, ref, old and new revisions, policy, pass, fail, bypassed or evaluate-fail outcome and per-rule evidence including failing commits, checks, findings and bypass source. Preserve history through policy deletion until retention expires.
- **FR-18** Give repository readers, including anonymous public readers, applicable policies, a Rule Insights tab and request listings with status, reviewer, decision time and comment. Give organization members cross-repository Insights within their read permissions. Support ruleset, actor, outcome and branch filters and equivalent programmatic access to evaluations, requests and review actions.
- **FR-19** Enable the feature and built-in patterns by default. Preserve existing behavior until policies exist. Operators can disable rulesets, disable built-ins independently, change check timeout, set Insights retention (180 days) and cap rulesets per owner (75). Reject creation above the cap without changing existing rules. Purge expired Insights records.
- **FR-20** Report evaluations by outcome, blocks by secret type, requests by status, median decision time, check latency and failure rate. When auditing is enabled record actor, time and subject for policy creation, edits and deletion, approval and denial, and check addition and removal.

### Key Entities

- **Ruleset** belongs to an organization or repository and groups target selectors, enforcement, rules, exemptions and reviewer teams.
- **Evaluation** describes one policy decision for a ref change. Findings identify the commit, location, secret category and protected match.
- **Bypass request** connects a rejection and requester to a policy, repository, branch, reason, decision and deadlines.
- **External check** belongs to a repository and supplies revision-specific decisions to one or more policies.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** Within 90 days of general availability, at least 60% of measured organizations with more than 50 repositories have an Active organization ruleset.
- **SC-02** More than 80% of resolved push-protection blocks end in a clean retry without bypass. Count each rejection once by its first successful retry by the same contributor on the same branch and repository.
- **SC-03** In release acceptance trials, every covered synthetic credential blocks before publication under Active enforcement without bypass, and every valid supported signature with an alternate email passes the signature rule.
- **SC-04** Across 100 matching repositories and ten excluded repositories, one owner action applies the policy to all 100 and none of the exclusions. No local policy change weakens it.
- **SC-05** In a mixed release trial, every authorized automation update succeeds when independent protections pass. Every exception is traceable to its actor or decision and zero expired grants succeed.
- **SC-06** At least nine of ten pilot contributors can identify the offending commit and explain how to remove the finding or request review without administrator assistance.

## Assumptions

- G2 takes precedence over the conflicting local downgrade in PRD §11. Only owners change inherited enforcement. Organization policies start in Evaluate, local policies in Active. Count organization and local policies separately per managing organization or repository.
- For 1.27 defer CSV export and conversion tools, document programmatic setup, ship the 40 most common beta patterns covering all listed families to limit false positives, and show trial violations only in Insights. Ordinary external check statuses remain visible independently.
- The explicit 24-hour grant in FR-12 takes precedence over the one-off wording. It covers even unrelated changes in scope. Reviewer membership follows existing organization teams. Personal repositories without teams use actor bypass only.
- Limit full matched text to the original pusher on the blocked page because rejected content may never have been public. Organization membership alone does not confer repository access. Key ownership establishes signer identity without certifying the claimed author.
- Use existing repository pattern conventions, access controls, approvals, signing registrations, status reporting, notifications, mail delivery and outbound restrictions. Organization check selection trusts a specific service per repository. Missing bindings remain unsatisfied.
- Target staging on 2027-02-22, freeze on 2027-03-15 and Gitea 1.27 release on 2027-04-20. Exclude migration or replacement of branch protection, historical scanning, custom server hooks, merge ordering, commit-message and file-size rules.
- Prior art reviewed includes [GitHub rulesets](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets) and [GitLab push rules](https://docs.gitlab.com/user/project/repository/push_rules/).

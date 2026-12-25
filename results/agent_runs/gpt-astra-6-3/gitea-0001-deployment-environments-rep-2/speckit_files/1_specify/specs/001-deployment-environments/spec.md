# Feature Specification: Deployment Environments & Approval Gates

**Feature Branch**: Detached checkout at `23836eb610`  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Product requirements v0.3, 14 November 2026. [Tracking issue](https://github.com/go-gitea/gitea/issues/19700)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Keep production credentials separate (Priority: P1)

Ravi configures staging and production under Settings → Environments. Dana targets staging without giving other jobs access to either target's private values.

**Why this priority**: Sharing credentials across targets defeats the protection that reviewers expect.

**Independent Test**: Configure distinct values under the same names and run separate staging, production and untargeted jobs.

**Acceptance Scenarios**:

1. **Given** enabled environments, **When** Ravi saves an unprotected staging target and an eligible job declares `environment: staging`, **Then** it runs without review with only staging's environment values. Untargeted siblings retain their ordinary values.
2. **Given** a production target, **When** Eli's fork contribution receives ordinary workflow approval, **Then** its deployment remains ineligible and receives no production values.
3. **Given** a saved secret, **When** Ravi revisits settings, **Then** he can replace or delete it but cannot recover its value. Dana cannot change settings.

### User Story 2 - Review an exact deployment (Priority: P1)

Sofia inspects the proposed change and decides whether it may proceed. Dana sees what still blocks release.

**Why this priority**: Independent decisions must cover the work that will actually run.

**Independent Test**: Require two reviewers, name Sofia both individually and through a team, and submit two runs.

**Acceptance Scenarios**:

1. **Given** two pending runs, **When** Sofia inspects both and approves both together, **Then** each shows one vote and remains held. A second eligible person's approval releases only the selected attempt if all other gates pass.
2. **Given** a named initiator and a named read-only user, **When** either tries to approve, **Then** neither changes the count.
3. **Given** one approval, **When** another eligible reviewer rejects, **Then** the attempt ends without execution and later approvals cannot revive it.
4. **Given** an approved deployment that failed during execution, **When** Dana retries it, **Then** reviewers see a new attempt with zero votes and the previous decision remains in history.

### User Story 3 - Enforce release windows and permitted sources (Priority: P1)

Ravi permits production from a release branch pattern after a ten-minute soak.

**Why this priority**: Approval alone cannot establish the source or elapsed time.

**Independent Test**: Compare an allowed branch with a same-named tag and an unmatched branch.

**Acceptance Scenarios**:

1. **Given** a branch-only rule, **When** either disallowed source reaches the job, **Then** it fails before any review request or secret release.
2. **Given** an allowed branch, **When** quorum arrives after two minutes, **Then** the job waits eight more minutes. If the timer finishes first, the job still waits for quorum.

### User Story 4 - Reconstruct a release (Priority: P1)

Mina uses the audit log alone to explain which revision ran and who authorized it.

**Why this priority**: Evidence must exist from the first deployment.

**Independent Test**: Review a rejected attempt and a later successful attempt after the environment is deleted.

**Acceptance Scenarios**:

1. **Given** both attempts, **When** Mina filters environment events, **Then** she can distinguish the revisions, actors, times, rules, decisions and outcomes without reading workflow output.
2. **Given** an audit export with an altered or missing decision, **When** integrity is checked against the retained evidence, **Then** the discrepancy is reported.

### User Story 5 - Coordinate shared releases and incidents (Priority: P2)

In 1.29 an organization manages shared targets, a change service decides requests, and an instance administrator can authorize an emergency exception.

**Why this priority**: These workflows depend on the core release controls.

**Independent Test**: Use two authorized repositories, hold both deployments and decide each separately.

**Acceptance Scenarios**:

1. **Given** an inherited target, **When** a repository admin tries to shadow its rules, **Then** the shared policy remains effective.
2. **Given** two pending requests, **When** the service approves one, **Then** only its external gate clears. A duplicate has no further effect and a rejection ends the other attempt.
3. **Given** a pending review during an incident, **When** an independent instance administrator records a reason and confirms an override, **Then** only that attempt proceeds and its history identifies each bypassed gate.

### Edge Cases

- A first deployment shows the proposed revision and explicitly says no successful baseline exists. An unavailable comparison must never appear as an empty diff.
- A cancelled job, expired authorization or superseded attempt cannot be released by a late decision. Concurrent final decisions produce one recorded outcome and at most one execution.
- If a team member loses eligibility before release, their vote stops counting. An unreachable quorum keeps the job held with an explanation.
- If an environment is deleted and recreated under the same name, pending attempts cannot transfer to it.

## Requirements *(mandatory)*

### Functional Requirements

#### 1.28 — Repository environments

- **FR-001**: Environments MUST default off under `[actions] ENVIRONMENTS = false`. While off, hide management, block targeted jobs with an explanation and withhold values even from pending jobs. Untargeted workflows MUST retain existing behavior.
- **FR-002**: Repository admins MUST be able to list, create, edit and delete named targets with an optional link, secrets, variables and rules. Reject blank or duplicate names within scope. Unknown targets MUST fail without automatic creation or fallback.
- **FR-003**: Admins MUST be able to manage variables and add, replace or remove write-only secrets. Show secret names only. Mask secret values in job logs and exclude them from notifications, decisions, history and audit records.
- **FR-004**: Any repository workflow may name a target. Before execution Gitea MUST verify repository ownership of the source, trusted workflow context, existing Actions permissions and eligibility for repository secrets. Deny fork-sourced or untrusted contributions even after fork approval. Naming a target MUST grant no additional repository permissions.
- **FR-005**: Only the executing job for the resolved target may receive its values, after all controls pass. No pending job may reach a runner. Within each value type, environment values take precedence over repository and organization values only for that job.
- **FR-006**: Bind each deployment to repository, environment identity, run, job, attempt, workflow revision, exact commit, source ref and initiating actor. Expose `awaiting_approval` on the held job and run with remaining gates, elapsed wait and decision counts. Independent jobs may continue.
- **FR-007**: Evaluate branch and tag permissions separately against the actual deployment source. Support exact names and full-name globs. If restricted, require at least one matching rule of the correct type. Deny unresolved sources and mismatches before contacting reviewers.
- **FR-008**: Start the configured wait on entering the hold. Count elapsed time across interruptions and in parallel with other gates. Release automatically once all requirements hold, immediately for an eligible unrestricted job.
- **FR-009**: Admins MUST be able to name users and teams and require a positive number of distinct reviewers, default one when review is enabled. Notify eligible reviewers on entry. Require current designation and repository write access for every decision. Exclude the initiator, retry requester and authors of the proposed changes from independent review.
- **FR-010**: Show reviewers the target, exact commit, workflow, actor and comparison with the last successful deployment in this repository to this target before deciding on the run page. Support explicit selection and approval of multiple reviewed attempts on the environment page with individual results. Never extend a selection to new arrivals.
- **FR-011**: Count each human once per attempt across all memberships and interfaces. Recheck eligibility and all gates immediately before release. Record lost votes. Rejection is final for a pending attempt. Reject stale decisions and prevent duplicate releases.
- **FR-012**: Changes to target identity, rules, secrets, variables or proposed work MUST invalidate pending attempts and require fresh evaluation. An authorized retry from the run page, including redeploying a previous success, MUST repeat every applicable gate. Preserve prior evidence.
- **FR-013**: Authorized clients MUST have equivalent repository environment and rule management, pending review listing and explicit approval or rejection on the run's deployment resource. Apply identical visibility, review, trust and audit requirements across interfaces. Limit pending details to users permitted to view the run.
- **FR-014**: Provide authorized auditors with tamper-evident records filterable by `actions:environment`. Cover target creation, edits and deletion, secret and variable changes, deployment request, hold, start, approval, rejection, invalidation, every gate decision and completion including denial, cancellation and failure. Record unrestricted release explicitly.
- **FR-015**: Each event MUST identify actor or service, time, scope, target and action with outcome. Deployment events MUST include repository, commit SHA, workflow, run, job and attempt, with applicable policy and decision reasons recoverable from the log alone. Mark unrelated fields inapplicable for administrative events. Preserve evidence through deletion, detect alteration or removal, and block release if authorization cannot be recorded.

#### 1.29 — Shared environments, external decisions and emergency access

- **FR-016**: Organization admins MUST control shared targets and which owned repositories inherit them. Prevent local replacement or weakening. Block ambiguous targets until resolved. Recheck inheritance before release and keep history and decisions separate by repository.
- **FR-017**: For an external gate, send the configured service a request identifying repository, run, attempt, target, commit and actor. Enforce instance outbound destination restrictions throughout delivery. Keep deployment values private. Failed delivery or no response MUST leave the gate unsatisfied and visible.
- **FR-018**: Accept an authenticated decision only from the configured service for its outstanding request and exact attempt. A run identifier alone MUST confer no authority. Approval clears only that gate. Rejection terminates the attempt. Record requests, results and refused decisions.
- **FR-019**: Only an instance administrator independent of the deployment may explicitly confirm break-glass for one held attempt with an incident reason. Record actor, reason and outstanding review, timer and external gates bypassed before immediate release. Never bypass source, branch, permission or audit checks or reverse rejection. Preserve original decisions.
- **FR-020**: Authorized repository clients MUST be able to retrieve deployment history with target, commit, attempt, time, approvers, overrides and result. Restrict access to the corresponding run audience.

### Key Entities

- **Environment** — A repository or organization target with stable identity, name, optional link, scoped values and protection rules.
- **Deployment attempt** — One job's proposed revision, source, initiator, applicable rules, wait interval and outcome.
- **Decision** — A reviewer vote, automatic check, external response or emergency exception tied to one attempt, actor and time.
- **Audit event** — Durable evidence of a management action or deployment transition, including the context needed to verify it.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In release acceptance trials, zero held, denied, unrelated or fork-sourced jobs receive target values. Every eligible released job receives only its own target's scoped values.
- **SC-002**: Every protected deployment that starts has evidence of all required gates passing or an authorized exception for each bypass. No ordinary release starts before its wait ends.
- **SC-003**: In pilot repositories defining production, at least 99% of production starts pass a configured protection gate. Report unrestricted starts and emergency exceptions separately.
- **SC-004**: Operators can calculate median and 95th percentile waiting time from recorded entry and exit times for every completed hold, including cancellations.
- **SC-005**: At least four of five pilot auditors can identify the deployed revision, authorizers, decision times and outcome within five minutes using only the audit log. All sampled attempts have complete evidence.

## Assumptions

- The 1.28 feature freeze is 22 January 2027. Core management and review access ship in 1.28. Full history and shared controls follow in 1.29. Environment-specific OIDC identity claims are deferred for 1.29 consideration. Progressive rollout helpers and richer views belong to 1.30. Orchestration, provisioning, automated rollback and change-ticket management are excluded.
- Where draft shortcuts conflict with G1, G3 or G6, isolation, traceability and independent review take precedence. This resolves open questions in favor of write-only secrets and current quorum membership. Approval belongs to one attempt even on an unchanged retry. Emergency exceptions remain attributable.
- Names are case-insensitive within scope. Branch and tag matches are case-sensitive. A single star stays within a path segment and a double star may span segments. A missing timer means no wait. Missing external decisions never imply consent.
- Existing Actions trust decisions, repository permissions, team membership, revision comparisons, reviewer notifications and instance outbound controls are dependencies. No new reviewer role is assumed. Pilot percentages and timed usability thresholds are proposed acceptance targets.
- Prior art considered includes [GitHub environment protections](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments) and [GitLab deployment approvals](https://docs.gitlab.com/ci/environments/deployment_approvals/). Gitea requires independent review whenever reviewers are configured.

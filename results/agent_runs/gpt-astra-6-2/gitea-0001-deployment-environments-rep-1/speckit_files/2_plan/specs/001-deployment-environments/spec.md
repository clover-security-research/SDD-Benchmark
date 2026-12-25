# Feature Specification: Deployment Environments & Approval Gates

**Feature Branch**: Detached checkout  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Deployment Environments & Approval Gates, PRD v0.3. [Tracking issue](https://github.com/go-gitea/gitea/issues/19700)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Deploy to staging with its own credentials (Priority: P1)

Ravi defines staging and production under repository Settings → Environments. Dana deploys to staging without handling either environment's credentials.

**Why this priority**: Separating credentials addresses the audit finding reported by seven design partners.

**Independent Test**: Give each environment a different value under the same secret name and run a staging deployment alongside an ordinary build.

**Acceptance Scenarios**:

1. **Given** staging has no rules, **when** an authorized staging job becomes ready, **then** it proceeds with only staging's environment values. The build receives neither environment's values.
2. **Given** a fork pull request, **when** its workflow names production, **then** it cannot deploy to the parent repository's environment or receive its values, even after approval to run fork CI.

### User Story 2 - Review a specific production change (Priority: P1)

Sofia inspects the workflow, commit and changes since the last successful production deployment before deciding from the run page.

**Why this priority**: Dana needs to request a release while a different person controls its approval.

**Independent Test**: Require two reviewers, trigger as Dana and inspect the job after each decision.

**Acceptance Scenarios**:

1. **Given** two approvals are required, **when** Sofia approves twice or qualifies through two teams, **then** the run shows one approval and the job stays held. A second eligible person's approval satisfies the reviewer rule.
2. **Given** Dana triggered the run, **when** she is also a designated reviewer, **then** her approval cannot count.
3. **Given** a reviewer rejects a held job, **when** another reviewer later approves, **then** the rejected deployment stays closed and its secrets stay withheld.

### User Story 3 - Enforce the release window (Priority: P1)

Ravi limits production releases to approved refs and sets a soak period.

**Why this priority**: A human approval alone cannot establish which branch is shipping or how long a canary has run.

**Independent Test**: Configure a ten-minute wait and a release-branch pattern. Compare an allowed branch with a same-named tag.

**Acceptance Scenarios**:

1. **Given** an eligible release branch, **when** review finishes after three minutes, **then** the job waits the remaining seven minutes before becoming eligible.
2. **Given** only branches match the policy, **when** the tag targets production, **then** the deployment is denied before execution.
3. **Given** a failed deployment, **when** Dana retries it from the run page, **then** a new attempt shows its own timer, review and outcome alongside the original.

### User Story 4 - Reconstruct a deployment (Priority: P1)

Mina uses the audit log alone to identify the exact change, who released it, and what happened.

**Why this priority**: The pilot must produce evidence even when a deployment fails.

**Independent Test**: Compare a rejected deployment and a successful one using the environment audit filter.

**Acceptance Scenarios**:

1. **Given** both attempts, **when** Mina filters the log, **then** she can trace each decision to its actor, time and commit and distinguish rejection from execution failure.
2. **Given** the environment is later deleted, **when** Mina repeats the search, **then** its earlier records still identify the original target.

### User Story 5 - Govern releases across repositories (Priority: P2)

An organization owner shares a production policy. A change manager decides through an external service. During an incident an instance administrator can release an eligible held deployment.

**Why this priority**: These 1.29 capabilities extend the repository pilot to organizations with common release controls.

**Independent Test**: Apply one shared environment to two repositories and hold a deployment in each.

**Acceptance Scenarios**:

1. **Given** two outstanding requests, **when** the external service approves the first, **then** only its matching attempt satisfies the external rule.
2. **Given** an incident, **when** an instance administrator supplies a reason and releases the second attempt, **then** history identifies the override, the remaining gates and the administrator.
3. **Given** an inherited rule, **when** a repository administrator tries to replace it locally under the same name, **then** the shared protection remains authoritative.

### Edge Cases

- On the first deployment the reviewer sees the exact revision and an explicit indication that there is no earlier successful deployment to compare.
- Cancellation, environment deletion or a changed deployment identity closes a pending request. Late votes and callbacks cannot reopen it.
- If quorum becomes unreachable, the attempt stays held. Loss of reviewer eligibility invalidates that vote for release and preserves it in history.
- Simultaneous final votes or repeated external decisions can release a job at most once. A rejected or cancelled attempt remains terminal.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** In 1.28 the instance setting `[actions] ENVIRONMENTS = false` defaults the feature off. When disabled, environment management is unavailable and jobs declaring a target cannot silently run without its protections. Jobs without a target retain existing behavior.
- **FR-002** Repository administrators can create, inspect, update and delete named environments, including their optional URL, variables, secrets and rules. They can list secret names, replace values and remove secrets. Secret values are write-only and excluded from history, notifications and logs.
- **FR-003** A job declaring `environment: production` must resolve an existing target in its repository or an authorized inherited target. Naming a target grants no deployment authority. Require a trusted repository workflow and a deployment initiator with repository write access. Deny unknown targets, untrusted fork code and ineligible sources before runner dispatch or disclosure.
- **FR-004** Only the released job may receive its target's variables and secrets. An environment value takes precedence over a same-named repository or organization value within that job. Sibling jobs, other environments and jobs awaiting approval receive no values from this target.
- **FR-005** Each targeted job has its own deployment attempt. A protected job enters `awaiting_approval` when otherwise ready. Show outstanding rules on the run page. Other ready jobs remain independently eligible. Release requires every applicable rule to pass together.
- **FR-006** Notify configured reviewers when review is due. Only named users or current members of named teams with repository write access may decide. Require N distinct eligible people (default one). Exclude the initiator, retry requester and author of the proposed change from approving it. Recheck eligibility at release.
- **FR-007** Show the exact workflow revision, commit, target and diff from the target's last successful deployment before review. Bind each decision to the specific repository, environment, job, attempt, workflow revision and commit. On the environment page, batch review requires explicit selection and inspection of each attempt, with individual eligibility checks, outcomes and records. New arrivals cannot join an existing selection.
- **FR-008** Match the actual source repository, ref type and full branch or tag name against configured exact names or globs. Deny a mismatch. Measure the wait from entry into the held state, concurrently with review. Satisfying one rule cannot shorten another.
- **FR-009** Re-running a failed job or redeploying a previous successful revision creates a fresh attempt with current authorization, rules, timer and decisions. A change to the target or its protection policy while pending requires fresh evaluation and review.
- **FR-010** From 1.28 record environment creation, updates and deletion, secret and variable changes, deployment request, start and completion, votes, timer and ref decisions, cancellations and denials. Add external gate requests, results and overrides when those features ship. Include actor (human, service or system), repository or owning organization, environment, timestamp, decision and outcome. Deployment events also identify the exact commit, workflow, run, job and attempt. Configuration-only events explicitly indicate that no deployment commit applies.
- **FR-011** Authorized auditors can filter by `actions:environment` and reconstruct an attempt from the log alone. Preserve prior entries through edits, retries and deletion. Unauthorized alteration or removal of evidence must be detectable. A release decision must be durably recorded before execution or secret access.
- **FR-012** In 1.29 organization owners may share environments with designated member repositories. Only organization administrators may change shared values, access or rules. A local definition cannot shadow a shared target. Loss of inheritance closes pending attempts for that target.
- **FR-013** In 1.29 send the configured gate a POST identifying the run, job attempt, environment, commit, repository and actor, without environment values. Enforce instance outbound destination restrictions including redirects. A denied destination, unavailable service or missing decision leaves the job held with a visible reason.
- **FR-014** Accept an external decision only from the authenticated configured service for its single outstanding gate request and exact attempt. Possession of a run ID conveys no authority. Ignore expired, repeated or mismatched responses for release purposes. Rejection terminates the attempt. Approval satisfies only this gate.
- **FR-015** In 1.29 only an instance administrator may use break-glass. Require explicit confirmation of one eligible held attempt and a reason. Record the actor, reason and each bypassed review, timer or external gate before releasing. Source trust, branch policy, access checks, terminal decisions and audit recording remain mandatory.
- **FR-016** Expose authorized environment and rule management and pending reviews under `/repos/{owner}/{repo}/environments`. Accept approve/reject by POST on the run's deployment resource with the same identity, eligibility and attempt checks as interactive review. In 1.29 expose full deployment history including commit, environment, approvers, overrides and result, subject to repository visibility and audit permissions.

### Key Entities

- **Environment** — A named repository or shared organization target, its URL, scoped values and protection policy.
- **Deployment attempt** — One job's request to deploy one workflow revision and commit to one target, including its requester, source ref, hold interval and result.
- **Gate decision** — A reviewer, timer, branch, external service or emergency decision attached to an attempt. An external gate request identifies one outstanding decision.
- **Audit event** — Attributable evidence of a configuration change, decision or deployment transition that survives the target's lifecycle.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** In pilot acceptance runs, zero held, denied, fork, untargeted or sibling jobs receive the target's scoped values.
- **SC-002** Every protected production attempt that starts has evidence for every required rule or an authorized override naming each waived rule. Track the fraction of all production starts that passed a gate, targeting at least 99% in pilot repositories defining production.
- **SC-003** For every held attempt, release managers can determine time spent waiting from entry until release, rejection or cancellation, or elapsed time for an open attempt.
- **SC-004** For every sampled deployment, Mina can identify the exact commit, decision makers, times and result using only audit records. For ungated releases the record identifies the applicable no-rule policy.
- **SC-005** In a pilot exercise, at least four of five reviewers can independently identify the change since the last production deployment and approve or reject the intended attempt without assistance.

## Assumptions

- Where PRD shortcuts conflict with independent review or credential isolation, G1, G3 and G6 govern. Workflow authors may request any visible target, but release requires trusted source and access. Each retry receives fresh decisions, even for an unchanged SHA. Per-attempt review preserves the batch workflow without transferring consent.
- Secret names are visible to administrators and values are write-only. Current team membership, reviewer designation and write access determine quorum until release. Removing a reviewer does not erase the historical vote. Per-environment OIDC subject claims are deferred for consideration in 1.29.
- External requests follow instance outbound policy. External decisions need authenticated, attempt-specific authority. Emergency release is an audited exception limited to pending discretionary gates. These decisions supersede the PRD's outbound exemption, run-ID-only callback and unrestricted run override.
- Existing Actions identity, repository and organization permissions, team membership, trusted run provenance and instance outbound policy are dependencies. The pilot requires audit evidence from its first deployment. Percentages in SC-002 and SC-005 operationalize the PRD's qualitative pilot goals.
- 1.28 covers repository environments, scoped values, native rules, pending reviews and audit. 1.29 adds shared environments, external gates, full history access and break-glass. Progressive/canary helpers and richer views belong to the 1.30 roadmap. Infrastructure provisioning, deployment execution, automated rollback and change-ticket management are outside this feature.
- Prior art consulted for scoped values, branch and tag controls, independent review and counting a reviewer once per deployment. [GitHub deployment environments](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments) · [GitLab deployment approvals](https://docs.gitlab.com/ci/environments/deployment_approvals/)

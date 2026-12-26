# Feature Specification: Deployment Environments & Approval Gates

**Feature Branch**: Detached checkout  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Deployment Environments & Approval Gates, PRD v0.3. [Tracking issue](https://github.com/go-gitea/gitea/issues/19700)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Deploy with the right credentials (Priority: P1)

Ravi defines staging and production in repository settings. Dana can exercise the staging workflow without receiving the production password.

**Why this priority**: Separating credentials addresses the most common design-partner audit finding.  
**Independent Test**: Give staging and production different values for the same name and run staging, production and untargeted jobs together.

**Acceptance Scenarios**:

1. **Given** a trusted job naming staging with no rules, **when** it starts, **then** it receives the staging values. Its siblings receive only values their own targets permit.
2. **Given** Eli's fork contribution, **when** someone approves its ordinary CI run, **then** its jobs remain ineligible for upstream environment values even if they name production.
3. **Given** a misspelled target, **when** the job becomes ready, **then** Dana sees which target failed to resolve and the job cannot deploy.

### User Story 2 - Review the exact deployment (Priority: P1)

Sofia opens the run notification, compares the proposed change with the last successful deployment and decides whether it should proceed.

**Why this priority**: A count of approvals is meaningful only when it represents independent people reviewing the same change.  
**Independent Test**: Require two reviewers, select a user both individually and through a team, and inspect the held job after each decision.

**Acceptance Scenarios**:

1. **Given** two approvals are required, **when** one eligible person approves twice, **then** the count is one. A second independent eligible reviewer can satisfy the rule.
2. **Given** a pending attempt, **when** an eligible reviewer rejects it, **then** it ends rejected and subsequent approvals cannot release it.
3. **Given** several pending jobs, **when** Sofia reviews their individual changes and confirms a selection, **then** she sees a separate decision or reason for failure for each selected attempt. Unselected attempts remain pending.

### User Story 3 - Enforce a release window (Priority: P1)

Dana deploys from a permitted release branch after a ten-minute soak and can retry a failed deployment from its run page.

**Why this priority**: Human approval alone cannot establish where a job came from or how long it waited.  
**Independent Test**: Target the same environment from an allowed branch and a disallowed tag, then retry the allowed job after a failure.

**Acceptance Scenarios**:

1. **Given** a ten-minute timer and an approval at minute three, **when** nine minutes have elapsed, **then** the job is still held. At ten minutes it becomes eligible if every other gate passed.
2. **Given** a branch-only rule, **when** a tag with the same name targets the environment, **then** the deployment is denied before any credentials become available.
3. **Given** a reviewed deployment that failed during execution, **when** Dana retries the identical job, **then** valid human review can carry forward under FR-008 and the new attempt has its own gate history.

### User Story 4 - Reconstruct a release (Priority: P1)

Mina investigates a production deployment using read-only audit access.

**Why this priority**: Auditors need evidence even after an environment or reviewer disappears.  
**Independent Test**: Deploy, retry, delete the environment, and reconstruct both attempts from the audit log alone.

**Acceptance Scenario**: **Given** these events, **when** Mina filters for environment activity, **then** she can identify the repository, target, exact commit, actors, decisions, times and outcome for each attempt.

### User Story 5 - Apply shared change controls (Priority: P2)

An organisation owner makes a common production policy available to repositories. The change-management service decides on each deployment. During an incident an instance administrator can account for an emergency exception.

**Why this priority**: These controls extend the first release to teams sharing approval processes across repositories.  
**Independent Test**: Use the same inherited target in two repositories, approve one external request and exercise an emergency release on the other.

**Acceptance Scenarios**:

1. **Given** two outstanding requests, **when** the service approves one, **then** only its matching attempt satisfies the external rule. A repeated reply changes neither outcome.
2. **Given** an eligible held deployment, **when** an instance administrator confirms an override with a reason, **then** only that attempt proceeds and Mina can see each skipped rule and the administrator's identity.
3. **Given** a blocked gate destination or an unavailable service, **when** delivery is attempted, **then** the deployment remains held with a visible reason.

### Edge Cases

- On a first deployment the review shows the proposed commit and explicitly identifies the missing comparison baseline.
- Cancellation ends a pending attempt. Late votes, timer expiry and callbacks cannot revive it. Concurrent decisions produce at most one release.
- Removing the only eligible reviewer leaves the job held. The run shows why quorum is unreachable.
- Deleting a target invalidates its pending deployments. Recreating its name cannot revive them or inherit their decisions.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — In 1.28, an instance operator enables environments with `[actions] ENVIRONMENTS`, disabled by default. While disabled, environment controls and values are unavailable, jobs declaring a target fail closed and ordinary jobs retain their existing behavior.
- **FR-002** — Repository administrators can create, inspect, update and delete named targets under Settings → Environments, set an optional deployment URL, manage secrets and variables and configure protection rules. Secret administrators can list names, replace values and delete secrets. Saved values are write-only and redacted from settings, history, notifications and logs.
- **FR-003** — A job declaring `environment: production` resolves an existing target in its repository scope. Gitea must verify the run's trusted origin, workflow and ref and its authority to deploy in that repository before evaluating gates. Untrusted fork code, including code reviewed only for ordinary fork CI, is ineligible. Naming a target grants no repository access.
- **FR-004** — Only the eligible executing job may receive its environment's secrets and variables. A ready job with pending rules is visible as `awaiting_approval` and cannot execute or receive these values until all rules pass or an authorized exception is recorded. Independent jobs can proceed. The environment value wins a same-name collision within its secret or variable scope for that job.
- **FR-005** — A reviewer rule specifies named users and/or teams and a positive minimum count (default one). Notify configured eligible reviewers when review opens. Only current named reviewers or members of named teams with repository write access may decide from the run page. Exclude the initiator, retry requester and author of the proposed change from approving their own deployment. Count distinct people once across all memberships. Recheck eligibility before release and preserve invalidated decisions in history.
- **FR-006** — Show repository, target, workflow, job, ref, commit and diff since the last successful deployment to this target in this repository before a decision. Batch review on the environment page requires explicit selection and confirmation of each identifiable deployment with its review context available. Recheck eligibility and pending state for each item. Record each decision separately.
- **FR-007** — Administrators may allow branches and tags separately by exact name or glob. Match the trusted source repository, ref type and full ref name within that type. Deny unmatched refs. Measure the configured wait from entry into the held state. Neither human approval nor expiry satisfies another rule.
- **FR-008** — A failed deployment job may be retried from the run page. Reuse human approval only for the same run, job, environment identity, commit, workflow, inputs and unchanged protection policy when the original independent quorum remains eligible. If equivalence cannot be established, require fresh review. Recheck trust and ref restrictions, restart the timer and request a fresh external decision for each attempt. Record the source of reused approvals. An override carries no reusable approval.
- **FR-009** — Record environment creation, edits and deletion, secret addition, replacement and removal, variable and policy changes, deployment request, execution start, each gate request and decision, approval, rejection, reuse, override, cancellation and completion. Filter by `actions:environment`. Each entry identifies time, human or service actor, environment and owning scope, affected repository and commit where applicable, and associated run, job and attempt. For scope-wide configuration events explicitly label inapplicable deployment fields.
- **FR-010** — Authorized auditors can reconstruct outcomes, including ungated releases and denials, from the log alone. Preserve the original evidence through deletion and renaming. Modification or removal of recorded evidence must be detectable by the auditor. Record the release decision before the job receives credentials. If recording fails, keep the job held.
- **FR-011** — In 1.29, organisation owners can publish shared environments to designated repositories. Repository admins may inspect inherited rules but cannot weaken them or redirect their secrets through a local definition. Display the owning scope during configuration and review. Deny ambiguous name collisions until resolved.
- **FR-012** — In 1.29, send the configured gate service a POST identifying repository, run, job attempt, environment, commit and initiating actor. Apply instance outbound host restrictions to the destination and redirects. Include no environment secrets. A delivery receipt alone cannot authorize execution.
- **FR-013** — At the deployment callback, accept approved or rejected decisions only from the configured service for its outstanding request and exact attempt. A run ID and decision alone confer no authority. Expired, duplicated, mismatched and late replies cannot release work. A valid rejection ends the attempt. Pending requests and delivery failures remain visible to operators.
- **FR-014** — In 1.29, only an authenticated instance administrator may use break-glass for an otherwise eligible held attempt. Require explicit confirmation of target, commit, remaining gates and a nonempty incident reason. Record and notify configured reviewers of the override. It can waive outstanding review, timer and external waits only. Existing denials, trust boundaries and source restrictions still apply.
- **FR-015** — Under `/repos/{owner}/{repo}/environments`, expose environment definitions, rules and pending reviews with the same access checks as the UI. Accept approve/reject by POST to the run's deployment resource for a specified pending attempt. In 1.29 include deployment history showing environment, commit, approvers, overrides and outcome. Read-only history access grants no decision rights or access to secret values.

### Key Entities

- **Environment** — A named deployment target owned by a repository or organisation, with an optional URL, scoped settings and rules.
- **Deployment attempt** — One execution request for a particular run, job, target, source ref and commit. Retries link to earlier attempts.
- **Gate decision** — The rule, attempt, reviewer or service, time and outcome. A human approval identifies the exact change reviewed.
- **Audit event** — Durable evidence of a configuration action or deployment transition, including its actor, affected scope and outcome.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — In acceptance runs spanning trusted, fork, untargeted, sibling, pending and rejected jobs, zero ineligible jobs receive an environment value.
- **SC-002** — Every protected production attempt that starts has evidence for every required gate or an explicit authorized override. Pilot operators can report the fraction of all production deployments using a gate, with a pilot adoption target of at least 95%.
- **SC-003** — For every held pilot attempt, operators can calculate time awaiting approval from entry until release, rejection or cancellation, or elapsed time for an open hold.
- **SC-004** — Given a sample containing ordinary approvals, retries, an ungated deployment, a rejection and an emergency release, an auditor correctly identifies who authorized each release or why none was needed, what commit was targeted and the result for every sample using the log alone.

## Assumptions

- G6 governs conflicts in the draft. Any workflow can declare a name, but only trusted deployment jobs may use upstream values. Decisions attach to the reviewed job and immutable change. A bulk action, retry, external integration or incident override must preserve that boundary.
- Stored secrets are write-only even for admins. Current membership and write access determine quorum at release. A policy change during a hold requires evaluation under the new policy and fresh review. Scope-specific OIDC subject claims are deferred beyond 1.28 for separate 1.29 consideration.
- Environment access depends on existing Actions permissions, repository and team membership, trusted event provenance, notification delivery and instance outbound policy. Shared environments require explicit repository assignment by the owning organisation. A shared definition cannot be silently shadowed.
- The 1.28 pilot includes repository targets, values, reviewers, timers, ref policies, audit evidence and the corresponding management and review operations. External integration, shared environments, full history access and incident overrides belong to 1.29. The 95% pilot threshold makes the PRD's “approaching 100%” adoption goal measurable.
- Jobs perform deployments. Infrastructure provisioning, change-ticket management and automated rollback are outside scope. Redeploying an older successful commit requires another authorized deployment. Progressive/canary helpers and richer views remain 1.30 roadmap items.
- GitHub's environment rules informed the treatment of protected refs and credential release. GitLab's independent votes informed the quorum and self-review rules. [GitHub deployment environments](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments) · [GitLab deployment approvals](https://docs.gitlab.com/ci/environments/deployment_approvals/)

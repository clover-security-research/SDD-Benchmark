# Feature Specification: Deployment Environments & Approval Gates

**Feature Branch**: Unassigned (detached checkout)

**Created**: 2026-11-27

**Status**: Draft

**Input**: Deployment Environments & Approval Gates PRD, draft v0.3

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Isolate deployment credentials (Priority: P1)

Ravi defines staging and production in repository settings. Dana targets either environment from an Actions job and gets only that target's configuration once the job is eligible to run.

**Why this priority**: Environment isolation lets teams remove production credentials from shared repository secrets.

**Independent Test**: Configure distinct values for staging and production and run jobs targeting each environment alongside a job with no target.

**Acceptance Scenarios**:

1. **Given** an enabled feature and an administrator, **when** they create, edit, or delete an environment in **Settings → Environments**, **then** they can manage its name, optional URL, protection rules, secrets, and variables. Saved secret values are write-only.
2. **Given** an eligible job targeting staging with no rules, **when** it starts, **then** it receives staging values only from the environment scope. A job without a target receives no environment values.
3. **Given** a job with an unknown target or an untrusted fork context, **when** it requests environment access, **then** it receives no environment values and the run shows why the deployment cannot proceed.

### User Story 2 - Review a specific deployment (Priority: P1)

Sofia receives a review request, inspects the deployment, and decides whether it can proceed. A release manager can review several deployments together from the environment page.

**Why this priority**: Teams must demonstrate independent approval of the exact change deployed.

**Independent Test**: Configure two required approvals using overlapping user and team entries, then submit individual and batch decisions as eligible and ineligible users.

**Acceptance Scenarios**:

1. **Given** a deployment awaiting two approvals, **when** eligible reviewers open it, **then** they see the commit, workflow, and diff from the last successful deployment, or an explicit first-deployment message.
2. **Given** one eligible person listed both individually and through a team, **when** they vote repeatedly, **then** their approval counts once. The initiator and users without repository write access cannot vote.
3. **Given** multiple selected pending deployments, **when** a reviewer approves them in a batch, **then** eligibility is checked separately and the reviewer sees an outcome for each selection. An eligible rejection ends the affected deployment without starting its job.

### User Story 3 - Enforce release policies and retry safely (Priority: P1)

Ravi limits deployments to release refs and sets a soak window. Dana retries a failed job without waking reviewers again when their original decision still applies.

**Why this priority**: Release teams need predictable timing and ref restrictions, including during recovery.

**Independent Test**: Submit allowed and disallowed refs with a timer and reviewer rule, then retry a failed job before and after changing the rules.

**Acceptance Scenarios**:

1. **Given** an allowed ref and a ten-minute timer, **when** reviewers approve after two minutes, **then** the job remains held until ten minutes have elapsed from entering the hold. A disallowed ref is denied even if it points to the same commit.
2. **Given** an approved failed deployment, **when** an authorized user retries the same job with identical reviewed inputs and unchanged protections, **then** valid approvals carry forward. Changed inputs or protections require a new review, and retry never grants access to a job that is otherwise ineligible.

### User Story 4 - Reconstruct a deployment (Priority: P1)

Mina filters audit records to determine which job deployed a commit, who approved it, and what happened.

**Why this priority**: Deployment evidence is required for audit and incident review.

**Independent Test**: Create an environment, change a secret, approve one deployment, and reject another. Reconstruct both outcomes from audit records.

**Acceptance Scenarios**:

1. **Given** authorized audit access, **when** Mina filters by `actions:environment`, **then** she can trace configuration changes, decisions, and deployment outcomes without seeing secret values.
2. **Given** an audit record is modified or removed outside normal operation, **when** audit integrity is checked, **then** the alteration is detectable.

### User Story 5 - Integrate change management and incident response (Priority: P2, 1.29)

An operator connects a change-management service or grants emergency release during an incident. Authorized users can manage environments and retrieve deployment evidence programmatically.

**Why this priority**: Regulated teams need an external decision and accountable emergency access after the core release.

**Independent Test**: Hold two jobs in one run, then submit a decision for only one, exercise an emergency release, and retrieve their distinct histories.

**Acceptance Scenarios**:

1. **Given** an external gate, **when** an authenticated decision arrives for the matching pending deployment, **then** only that deployment's external gate changes. Invalid or replayed decisions cannot release a job, and a rejected decision stops the deployment.
2. **Given** an unapproved outbound destination or unavailable external service, **when** the external decision is needed, **then** the deployment remains held or fails with a visible reason and releases no values.
3. **Given** an eligible held deployment, **when** an instance administrator supplies an incident reason and invokes emergency release, **then** only the selected deployment proceeds and the audit trail lists the actor, reason, and bypassed gates.
4. **Given** an organization-shared environment, **when** an authorized repository uses it, **then** the organization protections apply. Authorized programmatic history shows each deployment's commit, environment, approvers, and result.

### Edge Cases

- Jobs in the same run, including matrix jobs, have separate deployment decisions. An unrelated job can continue while a targeted job waits.
- Removing reviewer eligibility before release removes that vote from quorum. The original vote remains in the audit trail. The job stays held if quorum is no longer attainable.
- Editing rules while a deployment is held triggers reevaluation under current rules. Deleting the target ends pending deployments with a visible failure. Recreating its name cannot restore their approvals.
- Cancellation while held ends the deployment without dispatching it. Late decisions have no effect.
- If the environment feature is disabled, a job explicitly requesting an environment reports that the target cannot be used. Workflows without an environment declaration retain their existing behavior.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — In 1.28, instances MUST opt in to Deployment Environments. Repository administrators MUST be able to create, update, and delete repository environments with a repository-unique name, optional URL, secrets, variables, and protection rules.
- **FR-002** — An Actions job MUST be able to declare one named target using `environment: production` or another configured name. Resolution failures MUST stop the targeted job. Each targeted job MUST have its own deployment record and visible status. Eligible jobs with no gates MUST proceed when otherwise ready.
- **FR-003** — Environment values MUST be available only to the eligible job targeting that environment after authorization to start. Existing Actions permissions and fork trust restrictions MUST still apply. Approval of a fork workflow MUST NOT grant access to environment values from untrusted fork code. Secret management MUST expose names and allow replacement or removal without returning stored values.
- **FR-004** — Environments MUST support named users and teams and a minimum count of distinct eligible human reviewers, defaulting to one when review is enabled. Reviewers MUST have current repository write access and match the configured reviewer list directly or by membership. The original initiator and retry initiator MUST NOT review their deployment. Eligibility MUST be checked at decision and release time.
- **FR-005** — The system MUST notify eligible reviewers when review is needed. The run page MUST show the exact workflow and commit being reviewed, the diff from the last successful deployment to the environment when one exists, and actions to approve or reject. The environment page MUST support selecting and approving multiple pending deployments with separate authorization and recorded outcomes.
- **FR-006** — A ref policy MUST support exact names and glob patterns separately for branches and tags. If configured, only a matching ref of the specified type qualifies. A wait timer MUST begin when the otherwise-ready deployment enters `awaiting_approval` and run concurrently with review. Every configured gate MUST pass before release. An eligible rejection MUST end that deployment.
- **FR-007** — Authorized users MUST be able to retry a failed deployment from the run page. Approval reuse MUST be limited to the same environment, repository, job, ref, commit, workflow and effective deployment inputs under unchanged protection rules, with a quorum that remains eligible for the retry. The retry MUST have its own outcome and an audit link to reused decisions. Branch and trust eligibility MUST be checked again. An unchanged completed wait may carry forward.
- **FR-008** — Authorized auditors MUST be able to filter tamper-evident records by `actions:environment`. Records MUST cover environment creation, update and deletion, secret and variable changes, deployment request, hold, start and completion, gate decisions, review, rejection and approval reuse. In 1.29 they MUST also cover external gate requests and results and emergency releases. Each event MUST identify actor, time, repository and environment, with commit and deployment identity for deployment events. Configuration-only events have no commit. Authorized users MUST be able to distinguish rejected, canceled, failed and successful outcomes. Records MUST omit secret values.
- **FR-009** — In 1.29, an external gate MUST send the run, deployment, environment, commit and initiating actor to a configured change-management service subject to instance outbound destination policy. Its authenticated decision MUST apply only to the corresponding pending deployment and gate. Delivery failure, absent or invalid decisions, and replay MUST NOT authorize release.
- **FR-010** — In 1.29, emergency release MUST be limited to instance administrators and require a recorded incident reason. It MAY bypass remaining review, timer and external gates for one pending deployment. Repository trust, ref eligibility and terminal decisions MUST remain enforced.
- **FR-011** — In 1.29, organization administrators MUST be able to share environments with authorized repositories. Repository settings MUST NOT weaken organization protections. The organization MUST explicitly authorize repositories before they can receive shared secrets.
- **FR-012** — In 1.29, authorized callers MUST be able to manage repository environments and rules, list pending reviews, submit decisions for identified deployments, and retrieve deployment history through the repository environments API. Each history entry MUST include commit, environment, approvers, and result. Programmatic operations MUST enforce the same access, review, and audit rules as the UI.

### Key Entities *(include if feature involves data)*

- **Environment** — Named deployment target with an owning repository or organization, optional URL, scoped values, and protection rules.
- **Deployment** — One targeted job attempt, identified by repository, run, job, environment, exact reviewed inputs, initiating actor, status, and outcome.
- **Gate Decision** — Recorded outcome of a reviewer, ref rule, timer, external service, or emergency release for a specific deployment. An approval can be referenced by an eligible retry.
- **Audit Event** — Tamper-evident record of a configuration change or deployment event, correlated with the relevant environment and deployment.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — Across acceptance runs covering other environments, untargeted jobs, held jobs, and untrusted fork jobs, zero jobs receive environment values outside their eligible target.
- **SC-002** — In release acceptance scenarios, 100% of protected deployments either meet the configured gate rules or have an authorized, recorded emergency release where supported. Zero timed deployments start early under normal gating.
- **SC-003** — For 100% of sampled deployments, an authorized auditor can identify the environment, commit, result, and applicable gate decisions or emergency release from audit records alone.
- **SC-004** — At least 90% of pilot reviewers can identify the proposed change and submit the intended decision on their first attempt without assistance, within two minutes excluding time spent evaluating the change.
- **SC-005** — Track time spent awaiting approval by environment and publish the median and 95th percentile during the pilot. Within 30 days of pilot repositories adopting a protected production environment, at least 95% of their observed Gitea Actions production deployments use it.

## Assumptions

- The rollout schedule controls delivery scope. The opt-in 1.28 release includes repository environments, scoped secrets and variables, review with batch approval, timers, ref policies, safe retries, and audit evidence. The deployment API, external gates, shared environments and emergency release are 1.29 scope. Progressive and canary helpers and richer views are 1.30 follow-on work. Deployment orchestration, automated rollback, change-management tooling, and infrastructure provisioning are outside this feature.
- Secret values are write-only even for administrators. Environment-specific OIDC claims are outside 1.28 and may be evaluated separately for 1.29.
- Reviewer removal or loss of write access invalidates the approval for a pending deployment or future retry. Eligibility changes preserve historical decisions. Replacing a protection rule while held requires a fresh review under the revised policy.
- The PRD's independent-review goal requires mandatory initiator exclusion. Target declaration alone grants no privileges. Approval is bound to the reviewed job and inputs, including when only part of a run is retried. Re-running an earlier successful release as a new deployment uses current gates.
- The PRD's no-escalation goal takes precedence over the proposed run-ID-only callback and outbound allow-list exemption. A run ID alone cannot authorize a decision, and the external integration requires an instance-approved destination. Emergency release is limited to eligible pending deployments so it cannot overturn a denial or grant new access.
- Environment names resolve case-insensitively. In 1.29, a repository cannot shadow a shared environment already assigned to it. A conflicting assignment must be resolved by an administrator before use.
- This feature depends on existing Actions identity, repository access, team membership, and workflow trust controls. The production adoption metric depends on pilot teams identifying production deployments that still run outside the designated environment.
- GitHub provided prior art for job-scoped secrets and combining ref, timer, and review protections. GitLab provided prior art for deployment-specific approvals and excluding the pipeline initiator by default. [GitHub deployment environments](https://docs.github.com/en/actions/concepts/workflows-and-actions/deployment-environments) · [GitLab deployment approvals](https://docs.gitlab.com/ci/environments/deployment_approvals/)

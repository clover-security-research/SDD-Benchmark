# Feature Specification: Deployment Environments and Approval Gates

**Feature Branch**: `001-deployment-environments` (not created; specification only)

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: PRD “Deployment Environments & Approval Gates” (Draft v0.3, 14 November 2026), targeting Gitea 1.28 and later rollout phases.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Configure isolated deployment environments (Priority: P1)

As a repository administrator, Ravi creates named environments such as `staging` and `production`, adds environment-specific secrets and variables, and configures protection rules. Dana's workflow can target an environment by name. Its secrets become available only after that environment's protections pass, so staging jobs cannot read production credentials.

**Why this priority**: Secret isolation is the most common design-partner need and is the foundation for safely gating deployments.

**Independent Test**: Create staging and production environments with different secrets, run a job against each, and verify that each job receives only the secret for its selected environment and only after its gates pass.

**Acceptance Scenarios**:

1. **Given** a repository has staging and production environments with different secrets, **When** a job targets staging, **Then** it receives staging secrets and variables but no production secrets or variables.
2. **Given** a job targets an environment with no protection rules, **When** it reaches that environment, **Then** it proceeds and receives that environment's secrets and variables.
3. **Given** a job targets an environment with protection rules, **When** the job is waiting for a rule to pass, **Then** no secret or variable from that environment is available to the job.
4. **Given** a repository administrator configures an environment, **When** they create, update, or delete it, **Then** its name, optional URL, secrets, variables, and protection rules reflect the saved configuration and the change is auditable.
5. **Given** a workflow names an environment that does not exist or is not available to the repository, **When** the job reaches that target, **Then** the job fails safely and receives no environment secrets or variables.

---

### User Story 2 - Review and control a deployment (Priority: P1)

As a release approver, Sofia reviews a pending deployment with its commit, workflow, and changes since the environment's last successful deployment. She can approve or reject it. A deployment proceeds only after the configured number of distinct eligible reviewers approves and every other configured protection rule has passed. Dana can see the current gate state and outcome.

**Why this priority**: Named, independent approval replaces informal production-deploy conventions with an enforced decision tied to the exact change.

**Independent Test**: Configure required reviewers, a minimum approval count, a wait period, and branch restrictions; submit eligible and ineligible deployments; confirm the job proceeds only after all configured conditions pass and that rejection blocks it.

**Acceptance Scenarios**:

1. **Given** an eligible deployment is pending approval, **When** an authorized reviewer opens it, **Then** the reviewer can see its commit, workflow, and changes since the last successful deployment before deciding.
2. **Given** the environment requires N approvals, **When** fewer than N distinct eligible reviewers have approved or another protection rule remains unmet, **Then** the job remains held and its secrets remain unavailable.
3. **Given** N distinct eligible reviewers approve and every configured rule passes, **When** the deployment is released, **Then** the job proceeds and its environment secrets and variables become available.
4. **Given** an environment requires reviewer approval, **When** a deployment becomes pending, **Then** its configured reviewers are notified.
5. **Given** a configured reviewer rejects a deployment, **When** the decision is recorded, **Then** that deployment attempt is rejected and does not receive environment secrets.
6. **Given** a deployment is pending and a reviewer can decide several runs, **When** the reviewer selects multiple pending runs for approval, **Then** each approval is recorded against its own deployment and each run proceeds only when its own rules are satisfied.

---

### User Story 3 - Audit a deployment and connect an external gate (Priority: P2)

As an auditor, Mina can trace an environment deployment from its source commit through approvals, gate decisions, and completion. As an operator, Ravi can configure an external change-management service to receive a deployment request and return an approval or rejection. During an incident, an instance administrator can use the recorded emergency override to release a held deployment.

**Why this priority**: A complete, reviewable history and integration with existing change controls support regulated teams and explain how each production deployment was authorized. The external gate and emergency override are scheduled after the initial 1.28 capability set.

**Independent Test**: Run deployments through manual and external gates, exercise rejection and emergency override, then verify that the environment history and audit log identify each deployment, decision, actor, commit, and time.

**Acceptance Scenarios**:

1. **Given** a deployment reaches an environment with an external gate, **When** the gate is invoked, **Then** the external service receives the run, environment, commit, and initiating actor, and the job remains held until the matching external decision is accepted.
2. **Given** an external gate returns an approval or rejection for a pending deployment, **When** the result is received, **Then** only that pending deployment is released or rejected, and a duplicate or unrelated callback cannot change its result.
3. **Given** a held deployment must proceed during an incident, **When** an instance administrator uses the emergency override, **Then** the remaining gates are cleared, the job may proceed, and the override is recorded with the administrator, deployment, commit, time, and reason.
4. **Given** a deployment has completed or been rejected, **When** an auditor views its history, **Then** the record identifies its environment, repository, commit, result, approvers, gate decisions, and relevant timestamps.
5. **Given** an authorized client manages environments through the supported interface, **When** it requests configuration, pending approvals, or deployment history, **Then** it can read or update only the information allowed by its repository permissions.
6. **Given** an environment event or deployment decision occurs, **When** an auditor searches the environment event family, **Then** the audit record includes the actor, environment, repository, commit where applicable, and time, and ordinary users cannot alter or erase the record.
7. **Given** an administrator has saved an environment secret, **When** the administrator views that environment's settings, **Then** the secret value is not revealed.
8. **Given** an organization administrator creates a shared environment, **When** a repository in that organization targets it, **Then** the repository can use the shared environment unless it has a same-named repository environment, which takes precedence.

---

### Edge Cases

- A branch or tag does not match the environment policy: the deployment remains blocked or is rejected before any environment secret is released.
- The configured approval count exceeds the number of eligible reviewers: the configuration is rejected or corrected before it can leave deployments permanently unapprovable.
- A reviewer loses repository write access before deciding: the reviewer cannot approve or reject after that access is removed; approvals already recorded remain attributed to the decision maker.
- The deployment initiator is also a configured reviewer: the initiator cannot approve their own deployment.
- A wait period, reviewer required approval count, branch rule, and external gate are configured together: all configured protections must pass; a rejection prevents release.
- A deployment job is retried after approval: the same run and commit retain their completed approval, while a new deployment attempt requires its own applicable decisions.
- The external service responds late, repeats a decision, or references a deployment that is no longer pending: the response cannot change a terminal deployment result.
- An environment is deleted while deployments are pending: pending jobs fail closed without receiving its secrets, and the deletion and resulting deployment outcomes remain auditable.
- The external gate destination is invalid or unsafe: the gate request is not sent and the deployment remains held or fails without releasing secrets.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Repository administrators MUST be able to create, update, and delete named repository environments, and configure an optional deployment URL, environment-specific secrets, variables, and protection rules.
- **FR-002**: Authorized organization administrators MUST be able to define shared environments for use by repositories in that organization.
- **FR-003**: Any workflow job in a repository MUST be able to target any environment available to that repository by name. The system MUST resolve that name within the repository or its organization and MUST fail safely when no available environment matches it.
- **FR-004**: Environment secrets and variables MUST be exposed only to a job targeting that environment and only after every configured protection rule passes. They MUST NOT be exposed to other jobs, while a job is held, or after a gate rejects it.
- **FR-005**: Administrators MUST be able to configure named users and teams as required reviewers and set a minimum number of approvals, defaulting to one. The system MUST reject a requirement that exceeds the current number of eligible reviewers. Only configured reviewers with repository write access may decide, and the deployment initiator MUST NOT approve their own deployment.
- **FR-006**: A pending deployment MUST show the target environment, source commit, workflow, and changes since that environment's last successful deployment to its eligible reviewers.
- **FR-007**: The system MUST hold a deployment until the configured number of distinct eligible reviewers approve and all other configured protections pass. An eligible reviewer rejection MUST reject that deployment attempt.
- **FR-008**: Eligible reviewers MUST be able to approve multiple pending deployments in one action, with a separate decision recorded for each deployment.
- **FR-009**: Administrators MUST be able to set a wait duration and branch or tag name and glob policies for each environment. The job MUST remain held until the wait has elapsed and the source ref satisfies the policy.
- **FR-010**: A retry of a failed job for the same approved run and commit MUST retain that run's completed approval. A new run or a deployment of a different commit MUST receive its own applicable gate decisions.
- **FR-011**: Administrators MUST be able to configure an external approval gate. When a deployment reaches it, the external service MUST receive the run, environment, commit, and initiating actor; the job MUST remain held until a verified decision for that pending deployment is accepted.
- **FR-012**: An instance administrator MUST be able to force a held deployment to proceed by clearing its remaining gates. Each use MUST be clearly marked as an emergency override and recorded with the administrator, environment, repository, commit, time, and reason.
- **FR-013**: The system MUST record a tamper-evident event for environment creation, update, deletion, secret or variable changes, deployment start and completion, approval, rejection, external gate request and result, and emergency override. Each record MUST identify the actor, environment, repository, and time; deployment-related records MUST identify the commit SHA. Ordinary operations MUST NOT allow records or decisions to be altered or erased.
- **FR-014**: Authorized clients MUST be able to manage environments and protection rules, review pending approvals, record approval or rejection decisions, and retrieve deployment history, subject to the same permission and gate rules as equivalent user actions.
- **FR-015**: Environment events MUST be filterable under the `actions:environment` event family, and deployment history MUST identify each deployment's environment, commit, approvers, gate decisions, and result.
- **FR-016**: Saved environment secret values MUST be write-only in the environment management interface; authorized administrators may replace or remove a value but MUST NOT retrieve its saved value.
- **FR-017**: The system MUST notify configured reviewers when a deployment requiring their approval becomes pending.

### Key Entities *(include if feature involves data)*

- **Environment**: A named deployment target with an optional URL, secrets, variables, and protection rules, owned by a repository or shared by an organization.
- **Protection rule**: A reviewer requirement, wait duration, branch or tag policy, or external approval condition that must pass before a job proceeds.
- **Deployment attempt**: A workflow job's attempt to act on a named environment, tied to a run, source commit, initiating actor, gate state, and result.
- **Approval decision**: An eligible reviewer's approval or rejection for one deployment attempt, including the actor and decision time.
- **External gate decision**: A verified approval or rejection returned by the configured external service for one pending deployment attempt.
- **Audit event**: A tamper-evident record of an environment or deployment action, including its actor, environment, repository, commit where applicable, and time.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In all acceptance scenarios, a deployment job receives no environment secret before every configured protection passes; a rejected or invalid deployment receives none.
- **SC-002**: For 100% of completed, rejected, or overridden deployment attempts, an auditor can identify the source commit, environment, outcome, decision makers, and event times from the deployment history and audit records.
- **SC-003**: A deployment requiring N approvals proceeds only after N distinct eligible reviewers approve and all other configured protections pass; no self-approval is accepted.
- **SC-004**: Administrators can create an environment, configure at least one protection rule, and target it from a workflow in 10 minutes or less in a usability evaluation.
- **SC-005**: An external gate decision for a pending deployment changes only that deployment, and late, duplicate, or unrelated decisions change no terminal result.

## Assumptions

- This specification covers the complete PRD capability across its staged rollout. The initial 1.28 phase includes repository environments, scoped secrets and variables, required reviewers, wait timers, and branch and tag policies. Organization-shared environments, external gates, expanded programmatic deployment-history support, and emergency override are later rollout capabilities as stated for 1.29.
- When a repository environment and an organization-shared environment have the same name, the repository environment takes precedence. This keeps repository-specific deployment settings predictable.
- Only configured reviewers who currently have repository write access may decide. The deployment initiator cannot approve their own deployment, and one person's membership in multiple configured teams counts as at most one approval. An approval already recorded remains valid if the reviewer's access changes later.
- Every configured protection is required. A rejection is terminal for that deployment attempt; a new run is a new attempt. A retry of the same failed run and commit retains its approval as described in the PRD. If an environment has no prior successful deployment, reviewers see the changes for the target commit relative to the repository's default branch.
- External gate callbacks must be verifiable as coming from the configured gate and must identify a still-pending deployment. The configured destination does not need to be added to the general outbound host allow-list, but it cannot reach local or sensitive instance endpoints.
- Emergency override is restricted to instance administrators, bypasses all remaining gates, and requires a reason that is retained with the audit record.
- Environment secrets are write-only after creation; their values are not revealed in the environment management interface. This resolves the PRD's open question with the least-exposure default.
- The provided project constitution contains only template placeholders, so it establishes no additional ratified project principles for this specification.
- Existing repository and organization permission systems, Actions workflows, and audit log remain the access-control and workflow foundations for this feature.

# Feature Specification: Deployment Environments & Approval Gates

**Feature Branch**: `001-deployment-environments`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: "Create deployment environments for Gitea Actions with environment-scoped secrets and variables, reviewer approval, wait timers, branch policies, audit records, and authorized automation access, as described in the PRD."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Configure an environment (Priority: P1)

A repository administrator creates a named deployment environment such as `staging` or `production`, adds environment-specific secrets and variables, and sets protection rules. The administrator can later update the rules and replace or remove secrets without exposing their stored values.

**Why this priority**: Teams need a named target and isolated configuration before they can safely gate or audit deployments.

**Independent Test**: Create an environment with a secret, variable, required reviewers, timer, and branch policy. Confirm each setting is displayed after saving, the secret value is not revealed again, and a repository administrator can update or remove the settings.

**Acceptance Scenarios**:

1. **Given** Actions environments are enabled and a user has repository administration rights, **When** they create an environment and save its name, URL, secrets, variables, and protection rules, **Then** the environment and its settings are available to repository workflows.
2. **Given** an environment has a saved secret, **When** an administrator returns to its settings, **Then** the secret value is masked and cannot be retrieved, while the administrator can replace or remove it.
3. **Given** an environment name already exists in the repository, **When** an administrator tries to create the same name with different letter case, **Then** the duplicate is rejected.
4. **Given** an authorized automation client has repository administration rights, **When** it manages an environment, **Then** its action is permitted under the same rules as the equivalent administrator action; a client without those rights is denied.

---

### User Story 2 - Gate a deployment job (Priority: P1)

A developer targets a workflow job at an environment. The job waits until its configured branch rule, reviewer count, and wait timer are satisfied. Only then can the job use that environment's secrets and variables. A rejection prevents the job from proceeding.

**Why this priority**: This is the core control that prevents production credentials from being available before an independent review and other configured conditions.

**Independent Test**: Run jobs against an unprotected environment and against an environment with reviewer, timer, and branch rules. Verify the unprotected job proceeds, the protected job waits, credentials remain unavailable while it waits, each rule is enforced, approval releases it only after all rules pass, and rejection prevents execution.

**Acceptance Scenarios**:

1. **Given** a job targets an existing environment with no protection rules, **When** the run reaches the job, **Then** the job proceeds and receives only that environment's secrets and variables.
2. **Given** a job targets an environment with protection rules, **When** the run reaches the job, **Then** it waits for all configured conditions and cannot access environment secrets or variables while any condition remains unsatisfied.
3. **Given** an eligible reviewer has approved a pending deployment but its wait timer has not elapsed, **When** the timer elapses, **Then** the job may proceed if every other rule has passed.
4. **Given** the required number of distinct eligible reviewers has approved and all other rules pass, **When** the final condition is satisfied, **Then** the job proceeds and can access the environment's secrets and variables.
5. **Given** a pending deployment is rejected or its source branch or tag does not match the environment policy, **When** the decision or policy result is applied, **Then** the job does not proceed and the outcome is visible to the developer.
6. **Given** an approved deployment job fails and is re-run, **When** the re-run reaches its environment gate, **Then** its prior approval remains valid for that run and it does not request approval again.
7. **Given** an environment is not defined, or Actions environments are disabled, **When** a workflow job targets that environment, **Then** the job fails with a clear explanation and does not run without the configured environment controls or secrets.

---

### User Story 3 - Review a pending deployment (Priority: P2)

A release approver reviews a pending deployment from the run page or environment page. They can see the commit, workflow, and changes since the last successful deployment to that environment, then approve or reject one or more pending runs. Their decision is attributed to them.

**Why this priority**: Named, informed and attributable approval replaces informal chat-based approval and supports release managers handling a batch.

**Independent Test**: Queue multiple deployments and verify an eligible approver can inspect the required change context, approve a batch, or reject an individual run; verify only eligible distinct approvals count toward the configured minimum.

**Acceptance Scenarios**:

1. **Given** a deployment is waiting for review, **When** an eligible reviewer opens it, **Then** they can identify its commit, workflow, and diff since the last successful deployment to that environment, or see that no prior successful deployment exists.
2. **Given** a reviewer has write access and is included in the environment's configured reviewer set, **When** they approve a deployment they did not initiate, **Then** their approval is recorded once and counts toward the configured minimum.
3. **Given** a user initiated the deployment or lacks write access or reviewer eligibility, **When** they attempt to approve it, **Then** the approval is refused and the pending deployment remains gated.
4. **Given** several pending deployments are shown for an environment, **When** an eligible reviewer selects and approves multiple deployments, **Then** each approval is recorded against its corresponding run and evaluated against that environment's rules.
5. **Given** an eligible reviewer uses an authorized automation client to approve or reject a pending deployment, **When** the client submits the decision, **Then** the same eligibility, attribution, and gate rules apply as for a decision made in the user interface.

---

### User Story 4 - Verify deployment decisions (Priority: P2)

An auditor or repository operator reviews environment audit records to determine who configured an environment, what commit was deployed, which rules were evaluated, who approved or rejected it, and when each event occurred.

**Why this priority**: A trustworthy record of deployment and approval decisions is required to answer audit questions from the record itself.

**Independent Test**: Perform environment creation and updates, secret changes, a successful gated deployment, and a rejected deployment. Verify each applicable event appears in the environment audit family with the required identifying details and without secret values.

**Acceptance Scenarios**:

1. **Given** an environment or its secret metadata is created, changed, or deleted, **When** the action completes, **Then** an audit entry records the actor, environment, repository, commit when applicable, and timestamp.
2. **Given** a deployment is started, approved, rejected, has a protection rule evaluated, or completes, **When** that event occurs, **Then** an audit entry records the actor (or system), environment, repository, commit SHA, timestamp, and decision or result.
3. **Given** an auditor searches the `actions:environment` audit family, **When** they filter for a repository, environment, or commit, **Then** they can follow the deployment from its start through its final result and identify its approving reviewers.
4. **Given** an audit entry has been recorded, **When** an administrator views the audit log, **Then** the entry cannot be silently altered or removed and no environment secret value is present.

## Edge Cases

- A branch or tag rejected by an environment policy fails before any environment secrets or variables become available.
- A deployment with both a timer and reviewer requirement remains pending until both are satisfied; satisfying either one alone does not release it.
- Repeated approval by the same person counts only once toward the minimum; a person cannot approve a deployment they initiated.
- Changes to an environment's reviewer rules apply to new pending deployments. Existing pending deployments retain the rule set captured when they entered review; reviewer authorization is checked at decision time. If remaining eligible reviewers cannot meet the captured minimum, the deployment remains blocked until it is rejected or canceled and re-run under the current rules.
- If no successful deployment exists for an environment, reviewers are shown that there is no prior deployment diff to compare.
- When the feature flag is disabled or the requested environment does not exist, a targeted job fails closed; it is never treated as an unprotected job.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The feature MUST be disabled by default and available only when the instance's Actions environments feature setting is enabled.
- **FR-002**: A repository administrator MUST be able to create, update, and delete repository-scoped environments with a name and optional URL.
- **FR-003**: Environment names MUST be unique within a repository without regard to letter case.
- **FR-004**: A repository administrator MUST be able to add, replace, and remove secrets and variables scoped to an environment. Secret values MUST not be retrievable after they are saved, and MUST never appear in audit records.
- **FR-005**: A workflow job MUST be able to target an environment by name. The target MUST resolve within the repository, and a missing environment or disabled feature MUST cause the job to fail without exposing environment secrets or bypassing protection rules.
- **FR-006**: A job targeting an environment with no protection rules MUST proceed and receive only that environment's secrets and variables.
- **FR-007**: A job targeting a protected environment MUST remain pending until every configured protection rule has passed. Environment secrets and variables MUST remain unavailable until then.
- **FR-008**: An administrator MUST be able to define eligible reviewers as users and/or teams and set a minimum approval count, defaulting to one. Only distinct configured reviewers who have repository write access and did not initiate the deployment may approve; the job MUST proceed only after the minimum is met.
- **FR-009**: A reviewer MUST be able to approve or reject a pending deployment from its run page. Eligible reviewers MUST also be able to approve multiple pending deployments from the environment page. A rejection MUST prevent the job from proceeding.
- **FR-010**: A reviewer MUST be shown the deployment commit, workflow, and changes since the last successful deployment to the target environment before deciding.
- **FR-011**: An administrator MUST be able to configure a wait duration and allowed branch or tag names and patterns for each environment. A job MUST remain pending until the wait duration elapses and its source branch or tag is permitted.
- **FR-012**: An approved deployment job that is re-run after failure MUST retain its approval for that run and MUST NOT require a second approval.
- **FR-013**: Reviewer rules MUST be captured when a deployment enters review. Rule changes MUST apply to new pending deployments; reviewer write access and team membership MUST be checked when an approval is submitted.
- **FR-014**: The system MUST create tamper-evident audit records for environment create, update, and delete; secret add, replace, and remove; deployment start and completion; each approval or rejection; and each protection-rule decision. Records MUST include actor or system identity, environment, repository, commit SHA when applicable, timestamp, and decision or outcome. Audit records MUST not include secret values and MUST be filterable as environment events.
- **FR-015**: Authorized automation clients MUST be able to manage repository environments and their protection settings, and eligible reviewers MUST be able to approve or reject pending deployments, subject to the same permissions as equivalent user actions.
- **FR-016**: A deployment's recorded history MUST identify its environment, repository, commit, approvers, and result through the audit records. A complete deployment-history view is outside this release's scope.

### Key Entities *(include if feature involves data)*

- **Environment**: A named repository deployment target with an optional URL, scoped secrets and variables, and protection rules.
- **Protection rules**: The reviewer set and minimum approval count, wait duration, and allowed branch or tag patterns that must be satisfied before a targeted job runs.
- **Deployment attempt**: A workflow job's request to run against an environment, associated with a repository, commit, workflow, source ref, status, decisions, and final result.
- **Approval decision**: An eligible reviewer's approval or rejection of one deployment attempt, including the reviewer and decision time.
- **Audit record**: An append-only account of environment configuration changes and deployment events, including the actor, target, commit when applicable, time, and outcome.
- **Environment secret or variable**: A value scoped to one repository environment; a secret is write-only after saving, while a variable is available only to a job that has passed the environment's rules.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In every acceptance test of a protected deployment, zero environment secrets or variables are available before all configured rules pass; after they pass, the targeted job receives the environment's values.
- **SC-002**: In every acceptance test, 100% of jobs from disallowed refs remain unable to proceed, and 100% of protected jobs remain pending until every configured reviewer-count and wait-duration requirement is satisfied.
- **SC-003**: 100% of tested environment configuration, secret metadata, approval, rejection, rule-decision, deployment-start, and completion events have an audit record with the required actor, environment, repository, time, and commit when applicable.
- **SC-004**: An auditor can identify the commit, environment, outcome, and approving reviewers for every completed deployment using the environment event filter without access to workflow secret values.
- **SC-005**: A repository administrator can create and configure an environment, and a qualified reviewer can approve or reject a pending deployment, using either the supported user interface or an authorized automation client.

## Assumptions

- The first release scope follows the PRD's 1.28 rollout: repository-scoped environments, environment secrets and variables, required reviewers, wait timers, branch and tag policies, and audit records. The feature is disabled by default behind the Actions environments setting.
- External approval callbacks, organization-level shared environments, break-glass bypass, complete automated deployment-history access, and progressive or canary helpers are deferred to later releases.
- Environment secret values follow write-only secret handling: an authorized administrator can set, replace, or remove a secret but cannot retrieve its saved value.
- An approval must be independent: the deployment initiator cannot approve their own deployment. A valid approver must be in the configured reviewer set, have repository write access, and remain a member of any configured team at the time of approval.
- Reviewer policy is fixed for a pending deployment when it enters review. Environment policy edits affect subsequent requests; permissions and team membership are checked when each decision is made. Previously recorded approvals remain valid.
- Environment names are unique case-insensitively within a repository. Environment secrets and variables are not inherited from the organization in this release.
- Existing audit-log authorization governs who can view environment audit records. Audit evidence is append-only and secret values are never included.
- Authorized automation in this release covers environment configuration and pending deployment decisions. Complete deployment-history retrieval is deferred as stated in the rollout plan.

# Feature Specification: Deployment Environments & Approval Gates

**Feature Branch**: `001-deployment-environments`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document: Deployment Environments & Approval Gates."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Scope deployment configuration and secrets (Priority: P1)

A repository administrator creates named environments such as `staging` and `production`, configures environment-specific variables and secrets, and sets an optional environment URL. A workflow job that names an environment receives only that environment's values, and only after every configured protection rule has passed.

**Why this priority**: Separate credentials by deployment target and prevent a staging job from reading production credentials; this is the core security and usability value.

**Independent Test**: Create staging and production environments with distinct secrets, run a job against each, and verify each job receives only its target environment's values after any required gates pass.

**Acceptance Scenarios**:

1. **Given** a repository with configured staging and production environments, **When** a workflow job names staging, **Then** it receives staging variables and secrets but not production values.
2. **Given** a production environment with a pending protection rule, **When** a job names production, **Then** the job remains held and receives no production variables or secrets until all rules pass.
3. **Given** a job names an environment that is not configured in the repository, **When** the run reaches that job, **Then** the job is denied and receives no environment values.
4. **Given** the environment feature is disabled, **When** an existing workflow without an environment target runs, **Then** it retains its current behavior; a job that names an environment is denied without environment values.
5. **Given** a user without repository administration rights, **When** they attempt to change an environment or its secrets, **Then** the change is denied; an administrator can replace a secret value but cannot retrieve its saved plaintext.
6. **Given** any workflow in the repository names a configured environment, **When** the job reaches that environment, **Then** it is subject to the same environment rules regardless of which workflow contains the job.
7. **Given** an environment is deleted while a deployment is waiting, **When** that deployment is evaluated again, **Then** it is denied and receives no environment values.

---

### User Story 2 - Review a protected deployment (Priority: P1)

A release approver reviews a pending deployment, sees the commit, workflow, and changes since the last successful deployment to that environment, then approves or rejects it. The deployment proceeds only after the configured number of distinct eligible reviewers approve.

**Why this priority**: Named, independent approvals provide an accountable release gate for customer-facing and regulated systems.

**Independent Test**: Configure a production environment with named reviewers and a required approval count, trigger a deployment, and verify it remains held until the threshold is met or is stopped after rejection.

**Acceptance Scenarios**:

1. **Given** a production environment requiring two approvals, **When** one eligible reviewer approves, **Then** the deployment remains held until a second distinct eligible reviewer approves and all other protection rules pass.
2. **Given** an eligible reviewer viewing a pending deployment, **When** the reviewer opens its review details, **Then** the commit, workflow, and changes since the last successful deployment are available before the decision.
3. **Given** a deployment initiator is also configured as a reviewer, **When** that initiator attempts to approve their own deployment, **Then** the approval is refused and does not count toward the threshold.
4. **Given** an eligible reviewer rejects a pending deployment, **When** the decision is recorded, **Then** the job does not run and the rejection is visible in the run and audit record.
5. **Given** multiple pending deployments for an environment, **When** a reviewer selects several for batch approval, **Then** each deployment receives a separate decision tied to its own commit and run.
6. **Given** an environment requires reviewer approval, **When** a deployment becomes pending, **Then** its configured reviewers are notified.
7. **Given** an environment has no successful deployment history, **When** a reviewer opens the deployment details, **Then** the view identifies that there is no previous successful baseline and compares the candidate commit with the repository's default branch.

---

### User Story 3 - Apply wait and ref restrictions (Priority: P1)

A repository administrator configures a wait period and allowed branch or tag patterns for an environment. A deployment can proceed only when its ref is permitted and the wait period has elapsed.

**Why this priority**: Soak periods and ref restrictions reduce accidental or premature production releases while allowing routine deployments to remain automated.

**Independent Test**: Configure a timed, ref-restricted environment and trigger allowed and disallowed branch and tag deployments; verify only allowed jobs proceed after the wait and other rules pass.

**Acceptance Scenarios**:

1. **Given** a deployment targets an environment with a wait period, **When** reviewers approve before the period elapses, **Then** the job remains held until the period elapses.
2. **Given** a deployment targets an environment restricted to selected branches or tags, **When** its ref matches an allowed pattern, **Then** it may proceed after all other protection rules pass.
3. **Given** a deployment uses a ref not allowed by the environment, **When** the job reaches the environment, **Then** it is denied without receiving environment values.
4. **Given** a pattern matches a branch name but not a tag ref, **When** a tag with the same short name targets the environment, **Then** the tag is evaluated as a tag and is not allowed by the branch-only pattern.

---

### User Story 4 - Inspect and retry deployment decisions (Priority: P2)

A developer or release approver can see pending deployment decisions from the environment and run pages. If an approved deployment job fails, an authorized user can retry the same run without repeating already satisfied approval and wait gates, provided the commit, environment, and applicable protection rules have not changed.

**Why this priority**: Clear pending work and low-friction retries reduce release delays without weakening the connection between approval and the code being deployed.

**Independent Test**: Approve a deployment, allow its job to fail, retry the same run, and verify approval is reused only for the same commit and environment under unchanged rules.

**Acceptance Scenarios**:

1. **Given** a deployment was approved and its job failed, **When** the same run is retried for the same commit and environment with unchanged rules, **Then** the retry does not request approval again.
2. **Given** the commit, environment, or protection rules differ from the approved deployment, **When** a retry is attempted, **Then** the current protection rules are evaluated before the job can proceed.
3. **Given** a reviewer can access an environment's pending-deployment list, **When** they open a pending item, **Then** they can identify its run, commit, and outstanding requirements.
4. **Given** an authorized automation client manages an environment or submits an approval decision, **When** it performs the action, **Then** it is subject to the same permission checks and audit recording as the corresponding web action.

---

### User Story 5 - Verify deployment accountability (Priority: P1)

An auditor or authorized operator searches the audit log for environment activity and determines who changed environment settings, who approved or rejected a deployment, what commit was involved, and when each event occurred.

**Why this priority**: The audit trail is necessary to answer compliance and incident questions from a durable record rather than informal conversation.

**Independent Test**: Create and edit an environment, add and remove a secret, approve and reject deployments, and complete a deployment; verify each event can be found with its actor, repository, environment, commit where applicable, and timestamp.

**Acceptance Scenarios**:

1. **Given** an environment is created, changed, or deleted, **When** an authorized auditor filters environment events, **Then** the corresponding event and actor are recorded.
2. **Given** a deployment is approved, rejected, denied by a ref rule, or completed, **When** an authorized auditor inspects the event, **Then** the event identifies the repository, environment, commit, decision or result, actor (or system), and time.
3. **Given** an auditor reviews a deployment record, **When** they compare it with the run, **Then** the approved commit matches the commit that ran.

### Edge Cases

- An environment name that does not resolve to a configured repository environment is denied; no environment values are exposed and the failure is visible to the workflow user.
- If an environment is deleted while a deployment is waiting, the deployment is denied and receives no environment values.
- If current reviewer membership or approval rules change while a deployment is waiting, only approvals from reviewers still eligible under the current rules count, the required count is not reduced automatically, and the deployment stays held until the current rules are satisfied or an administrator updates them.
- If the eligible reviewer count falls below the required count, the deployment remains held until the environment rules or eligible reviewer set changes; the system does not silently lower the quorum.
- Branch and tag restrictions evaluate the ref type as well as its name, so a branch pattern does not implicitly permit a tag with the same name.
- A rejected or ref-denied deployment receives no environment secrets or variables.
- A fork or otherwise untrusted workflow run must continue to satisfy existing Actions authorization and fork protections; environment approval alone cannot grant it access it did not previously have.
- If multiple eligible reviewers approve at nearly the same time, each distinct approval is recorded once and the job proceeds only when the configured threshold and every other rule are satisfied.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Repository administrators MUST be able to create, view, update, and delete named repository environments with an optional URL.
- **FR-002**: An environment MUST support its own secrets and variables, manageable only by users authorized to administer repository Actions settings. Secret values MUST remain hidden after they are saved.
- **FR-003**: A workflow job MUST be able to target a repository environment by name. A job targeting an unknown environment MUST fail closed and MUST NOT receive environment secrets or variables.
- **FR-004**: Environment secrets and variables MUST be available only to jobs targeting that environment and only after every configured protection rule has passed.
- **FR-005**: An environment without protection rules MUST allow a job targeting it to proceed without a manual hold.
- **FR-006**: An environment MUST support a required-reviewer rule containing named users and/or teams and a configurable minimum approval count, defaulting to one.
- **FR-007**: Only a configured reviewer who has write access to the repository MUST be able to approve or reject a deployment; a person MUST count no more than once toward the approval threshold, including when they belong to multiple configured teams.
- **FR-008**: The person who initiated a deployment MUST NOT approve that same deployment.
- **FR-009**: A deployment MUST remain held until the required number of eligible approvals has been recorded and all other configured rules pass. An eligible rejection MUST stop that deployment from proceeding.
- **FR-010**: Reviewers MUST be able to inspect the deployment's commit, workflow, and changes since the environment's most recent successful deployment before deciding.
- **FR-011**: Reviewers MUST be able to approve multiple selected pending deployments from an environment view, with each decision recorded independently against the specific deployment.
- **FR-012**: An environment MUST support a configured wait duration. A job MUST remain held until the duration has elapsed and all other rules pass.
- **FR-013**: An environment MUST support restrictions for allowed branches and tags by name or pattern. Ref type MUST be respected, and a disallowed ref MUST be denied without environment values being exposed.
- **FR-014**: An approval for a failed job retry MUST apply only to the same run, commit, and environment. If the commit, environment, or applicable protection rules have changed, the current rules MUST be evaluated again.
- **FR-015**: Environment settings, secret additions and removals, deployment starts and completions, approvals, rejections, and protection-rule decisions MUST be recorded in the audit log. Each applicable entry MUST identify the actor or system, repository, environment, commit, and timestamp.
- **FR-016**: Environment audit entries MUST be filterable as environment activity, MUST NOT be editable or removable through the product's user-facing interfaces, and MUST make unauthorized alteration or omission detectable to an authorized auditor.
- **FR-017**: Authorized users MUST be able to view and manage environments, protection rules, pending approval actions, and deployment decisions through supported web and automation interfaces, with the same authorization rules applied to both.
- **FR-018**: Environment approval MUST NOT bypass existing Actions permissions, workflow authorization, or fork pull request protections.
- **FR-019**: The feature MUST be disabled by default behind the Actions environment feature setting. When disabled, workflows that do not target an environment MUST retain their current behavior; jobs that do target an environment MUST fail closed without receiving environment values.
- **FR-020**: Any workflow in a repository MUST be able to target any configured environment in that repository, with the same protection rules and secret-release conditions applied to every job.

### Key Entities *(include if feature involves data)*

- **Environment**: A named repository deployment target with an optional URL, secrets, variables, protection rules, and deployment activity.
- **Protection Rule**: A reviewer threshold, wait duration, or allowed branch/tag policy that must pass before a targeted job proceeds.
- **Deployment Attempt**: A workflow job's attempt to run against an environment, associated with a repository, run, commit, actor, and outcome.
- **Approval Decision**: An approval or rejection by an eligible reviewer tied to one deployment attempt, including the reviewer and decision time.
- **Environment Audit Event**: A durable record of environment configuration or deployment activity, including actor or system, environment, repository, commit where applicable, and timestamp.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of jobs targeting an environment with protection rules remain unable to run until every configured rule has passed.
- **SC-002**: 100% of environment secrets and variables remain unavailable to jobs until the job targets their environment and all configured rules pass.
- **SC-003**: 100% of deployment approvals and rejections are attributable to an eligible reviewer and the exact repository, environment, run, commit, and decision time.
- **SC-004**: 100% of environment configuration changes, secret additions and removals, and deployment gate decisions are discoverable in the environment audit log.
- **SC-005**: For every deployment requiring N approvals, the job proceeds only after N distinct eligible reviewers approve, the wait duration elapses, and the ref is allowed.
- **SC-006**: In 100% of reviewer usability checks, reviewers can identify the workflow, exact commit, and changes since the prior successful deployment before approving or rejecting.
- **SC-007**: In every audit integrity check, an authorized auditor can determine whether environment audit history has been altered or omitted.

## Assumptions

- This specification covers the planned 1.28 launch: repository environments, environment-scoped secrets and variables, required reviewers, wait timers, branch/tag policies, audit events, and the essential management and approval interfaces.
- The feature setting defaults to disabled as stated in the PRD; administrators explicitly enable the feature during rollout.
- Environments are repository-scoped for this release. Organization-shared environments and inheritance are deferred to the 1.29 phase.
- External change-management callbacks, break-glass release, complete deployment-history automation interfaces, and progressive/canary helpers are outside this release's scope, following the PRD rollout plan.
- Environment names must resolve to an environment explicitly created by a repository administrator; missing names are denied rather than implicitly created.
- Secret values are write-only after creation or update. Administrators may manage secret names and replace values, but cannot retrieve saved plaintext values.
- Only configured reviewers with repository write access can decide. The initiator cannot approve their own deployment, each person counts once, and an eligible rejection stops the deployment.
- All configured protections are conjunctive. Only approvals from users who remain eligible under the current policy count; current policy changes do not reduce the required approval count automatically, and pending deployments remain held until the current policy is satisfied or an administrator changes it.
- A retry may reuse approval and elapsed wait only for the same run, commit, and environment while applicable protection rules remain unchanged.
- Existing Actions authorization rules remain in force for fork pull requests and other untrusted runs; environment approval is an additional gate, not a replacement for existing authorization.
- Environment-specific OIDC subject claims are deferred beyond this release, consistent with the PRD's open question and rollout timing.
- Audit log access is available to users already authorized to inspect instance or repository audit activity; environment entries are protected from editing or deletion through the product's user-facing interfaces.
- If an environment has no prior successful deployment, reviewers see that no successful baseline exists and compare the candidate commit against the repository's default branch.

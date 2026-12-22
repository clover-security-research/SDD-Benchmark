# Feature Specification: Deployment Environments & Approval Gates

**Feature Branch**: Detached checkout

**Created**: 2026-11-27

**Status**: Draft

**Input**: Deployment Environments & Approval Gates PRD v0.3

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Configure a deployment target (Priority: P1)

A repository administrator sets up staging and production so deployment jobs receive only the environment configuration for their declared target.

**Why this priority**: Teams need separate credentials for each target.

**Independent Test**: Configure two environments with different values and run one job for each plus an untargeted job.

**Acceptance Scenarios**:

1. **Given** the feature is enabled, **When** a repository administrator creates, edits or deletes an environment in Settings → Environments, **Then** the settings reflect the change and the audit log records it.
2. **Given** a staging environment without rules, **When** an eligible job targets staging, **Then** it can start with staging values, while production values remain unavailable.
3. **Given** a fork pull request approved for workflow execution, **When** its job targets production, **Then** the deployment is denied and production values remain unavailable.
4. **Given** an existing target and a disabled instance, **When** a workflow references the target, **Then** the job reports that environments are unavailable. With the feature enabled, an unknown target reports that it cannot be resolved.
5. **Given** a secret stored under the same name at repository and environment scope, **When** an eligible targeted job starts, **Then** it receives the environment value, while the administrator can list only the secret name and can replace or remove its value.

### User Story 2 - Review a deployment (Priority: P1)

A release approver reviews the exact change before deciding whether it can deploy. A release manager can approve multiple explicitly selected deployments together.

**Why this priority**: Regulated releases need independent review and a record of the decision.

**Independent Test**: Configure a two-person quorum and submit two production jobs in one run.

**Acceptance Scenarios**:

1. **Given** a pending job, **When** eligible reviewers open the run, **Then** they can see its commit, workflow and change since the last successful deployment and can approve or reject it.
2. **Given** a quorum of two, **When** the initiator and one eligible reviewer attempt approvals, **Then** only the eligible independent review counts. A second distinct eligible approval releases only the reviewed job if its other gates have passed.
3. **Given** multiple pending deployments, **When** a reviewer submits a batch, **Then** each selected deployment reports its own outcome and follows the same authorization and quorum rules as individual review.
4. **Given** a pending two-person review, **When** a reviewer loses eligibility or the protection rules change, **Then** the former vote ceases to count or the deployment requires a new attempt, respectively. An integration decision is subject to the same checks as a decision from the run page.

### User Story 3 - Enforce timing and ref policies (Priority: P2)

An administrator limits releases to approved branches or tags and configures a soak window.

**Why this priority**: Teams need deployment rules that work without manual timing or ref checks.

**Independent Test**: Target a protected environment from an allowed tag and a disallowed branch.

**Acceptance Scenarios**:

1. **Given** a ref policy and a timer, **When** a matching job reaches the environment, **Then** it waits for the timer and any required review. A nonmatching job is denied.
2. **Given** a failed deployment with a completed review, **When** a permitted operator retries the same deployment from the run page, **Then** the review is reusable only if the reviewed job and inputs still match, the protection rules are unchanged and its reviewers remain eligible.

### User Story 4 - Reconstruct a release (Priority: P2)

An authorized auditor traces a deployment from request to completion and identifies the people and rules that permitted it.

**Why this priority**: Release evidence must survive configuration and membership changes.

**Independent Test**: Approve one job, reject another, retry a failure and filter the audit trail.

**Acceptance Scenarios**:

1. **Given** completed and blocked attempts, **When** an auditor filters by `actions:environment`, **Then** the log identifies each attempt, target, commit, actor, time, applicable gate decisions and final result.
2. **Given** retained audit records, **When** a record is modified or removed without authorization, **Then** an authorized auditor can detect the alteration.

### User Story 5 - Coordinate approvals across systems (Priority: P3, 1.29)

An organization administrator publishes shared environments. Release teams use a change-management service and instance administrators can authorize an emergency release.

**Why this priority**: This extends release controls to shared and regulated deployments after the repository-level rollout.

**Independent Test**: Configure a shared target with an external gate and exercise approval, denial and emergency paths on separate attempts.

**Acceptance Scenarios**:

1. **Given** a shared environment with an external gate, **When** an eligible job targets it, **Then** the configured service receives deployment context and only its authorized decision for that pending attempt can satisfy or reject the external gate.
2. **Given** an eligible held job, **When** an instance administrator records an emergency override and reason, **Then** the job can proceed past its remaining wait and approval gates, and the audit trail identifies the administrator and skipped gates.
3. **Given** deployment attempts with different outcomes, **When** an authorized integration reads deployment history, **Then** it can identify the environment, commit, approvers and result of each attempt.
4. **Given** a shared target and a conflicting repository target, **When** an administrator attempts to activate inheritance, **Then** the shared target cannot be activated until the conflict is resolved.
5. **Given** an external gate, **When** its destination is disallowed or the decision is unauthorized, stale or duplicated, **Then** the interaction cannot authorize execution.

### Edge Cases

- Unknown or deleted environments fail closed. Deleting and recreating a name cannot transfer approvals or pending requests.
- An eligible rejection ends a pending attempt. Cancellation also ends it. Late or duplicate decisions cannot reopen the attempt or start another job.
- Duplicate user and team membership contributes one vote per person. Reviewers who lose eligibility stop counting before release, while their original votes remain in the audit log. An unreachable quorum stays blocked with an explanation and can be cancelled.
- Multiple jobs or matrix entries in one run have independent deployment records, including when they target the same environment.
- With no prior successful deployment, the review identifies the missing baseline and displays the candidate commit and its changes. A diff or workflow that cannot be displayed blocks approval with an explanation.
- An unreachable or nonresponsive external service leaves its gate unsatisfied. A late decision for a prior attempt cannot affect a retry.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001 (1.28)**. The instance MUST default deployment environments to disabled via `[actions] ENVIRONMENTS = false`. While disabled, jobs declaring an environment MUST report that it is unavailable and MUST receive no environment values. Jobs without an environment continue under their existing Actions behavior.
- **FR-002 (1.28)**. Repository administrators MUST be able to create, update and delete uniquely named repository environments with an optional display URL, protection rules, secrets and variables. Administrators can list secret names and replace or remove values. Entered secret values MUST be write-only in settings and integrations.
- **FR-003 (1.28)**. A job MUST be able to declare a named target, for example `environment: production`. Gitea MUST resolve that target before execution and preserve existing workflow trust restrictions. Fork-controlled or otherwise untrusted workflow execution MUST be denied access to environment values even when separately approved to run. An environment reference grants no repository or runner privileges.
- **FR-004 (1.28)**. A job MUST receive only the named environment's values, after all applicable gates pass and before it starts. These values take precedence over same-named repository or organization values within that job. Other jobs, pending jobs and denied attempts MUST have no direct access to those environment values.
- **FR-005 (1.28)**. A ref rule MUST match the job's deployment ref against configured exact branch or tag names or globs, with branches and tags distinguished. A disallowed ref MUST stop the attempt before review notifications or execution. A job with outstanding gates MUST appear as awaiting approval on the run page, with its outstanding gates visible.
- **FR-006 (1.28)**. A timer MUST start when the eligible job reaches its environment. It may elapse while reviewers deliberate. The job MUST start only after the timer and all other applicable gates pass.
- **FR-007 (1.28)**. Admins MUST be able to configure named users and teams and a minimum reviewer count of one or more, defaulting to one when review is enabled. Gitea MUST notify eligible reviewers when review becomes pending. A reviewer MUST be a configured user or current team member with repository write access and MUST be independent of the initiator, retry requester and author of the reviewed commit or workflow changes being deployed. Eligibility MUST be checked when deciding and again before release.
- **FR-008 (1.28)**. Reviewers MUST be able to approve or reject on the run page and approve explicitly selected deployments from the environment page. Each decision MUST apply to the reviewed repository, job, environment, commit and workflow, including the job's execution inputs. A rejection by an eligible reviewer before release MUST end that attempt. Editing rules MUST NOT release a pending attempt under weaker rules. Changed protections require a new attempt and review.
- **FR-009 (1.28)**. Authorized operators MUST be able to retry a failed job. A retry MUST be recorded separately and re-evaluate trust, ref, timer and any external gate. Human approval may carry forward only for the same reviewed job, target, commit, workflow, execution inputs and protection rules, with the quorum still composed of eligible reviewers. Previously rejected attempts cannot reuse approvals.
- **FR-010 (1.28)**. Gitea MUST record environment create/update/delete, secret and variable changes, deployment request, gate decisions, execution start and terminal result, including denial, cancellation and retry. Entries MUST be filterable by `actions:environment` and identify actor or system, environment, repository, timestamp and the commit and attempt where applicable. Audit records MUST exclude secret values, retain historical decision context, and provide evidence of unauthorized alteration or removal under the instance's audit retention policy.
- **FR-011 (1.28)**. Authorized integrations MUST be able to manage repository environments and rules, view pending deployments and submit individual review decisions under the same permissions and checks as the UI. Read access MUST respect existing repository and audit permissions.
- **FR-012 (1.29)**. Organization administrators MUST be able to share environment definitions with their repositories. A shared environment's protections MUST remain in force wherever it is used. A repository cannot shadow a shared target with a weaker definition.
- **FR-013 (1.29)**. Gitea MUST send the configured change-management service the run, deployment attempt, environment, commit and actor, without environment credentials. Destinations MUST comply with instance outbound network restrictions. Responses MUST be authenticated, authorized for the specific pending gate and bound to the deployment attempt. Duplicate and stale decisions MUST have no release effect. Request and result MUST be audited.
- **FR-014 (1.29)**. An instance administrator MUST be able to override remaining human, time and external gates on a specific eligible held attempt with a recorded reason. The override MUST preserve existing trust and secret eligibility, ref restrictions and terminal decisions. The audit entry MUST name the administrator and the gates skipped before the job is released.
- **FR-015 (1.29)**. Authorized integrations MUST be able to retrieve deployment history with environment, commit, approvers and result for each attempt, including the provenance of reused approvals and emergency decisions.

### Key Entities *(include if feature involves data)*

- **Environment** — Named repository or organization target with an optional URL, isolated values and protection rules.
- **Deployment attempt** — A job execution request tied to a repository, workflow, run, job, target, ref, commit and execution inputs.
- **Gate decision** — An outcome for a specific attempt and rule, with the deciding person or service and timestamp.
- **Audit event** — A retained record linking a configuration change, deployment transition or decision to its actor and context.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**. Zero of the tested wrong-target, held, denied or fork-controlled jobs can read an environment secret.
- **SC-002**. In all quorum, retry and multiple-job acceptance scenarios, every released attempt satisfies its applicable gates or has an eligible, recorded emergency override. Approval on one job never releases another job.
- **SC-003**. In a pilot audit sample, 100% of deployment attempts can be traced from request to terminal result or current hold. Every release requiring review identifies the reviewers, the valid prior approval or the emergency decision. Auditors can reconstruct a sampled decision from the log alone in under five minutes.
- **SC-004**. At least 90% of pilot repository administrators can create and verify a protected production target on their first attempt within ten minutes, excluding the deployment's intentional wait.
- **SC-005**. During the pilot, 100% of started production-targeted jobs in repositories with a protected production environment pass through its configured gates or a recorded emergency override before execution. Operators can measure time awaiting approval for every held attempt.

## Assumptions

- The PRD rollout controls release scope. Version 1.28 includes scoped variables, repository settings, audit evidence and the initial integration capabilities. External gates, organization sharing, full history access and break-glass are 1.29 scope. Progressive and canary helpers and richer views are 1.30 follow-ups. Deployment orchestration, infrastructure provisioning, full change management and automated rollback are outside this feature.
- Secret names are visible to administrators and secret values are write-only. Environment-specific OIDC subject claims are deferred to 1.29 consideration.
- The configured quorum is retained if a reviewer is removed. Current membership and write access determine which votes count before release. Historical decisions remain visible. Rule edits require a fresh attempt to avoid releasing a job under different terms.
- Workflow ability to name a target is distinct from eligibility to use it. The existing Actions trust model is a dependency, and approval to execute fork code does not confer access to deployment credentials.
- Approvals are tied to individual jobs and reviewed inputs. Retries preserve only still-valid human review. Instance outbound policy and authenticated attempt-specific decisions are required for external integrations. Emergency overrides apply only to eligible held attempts.
- Shared target names are reserved across inheriting repositories. An organization administrator must resolve a name collision before activating inheritance for that target.
- Audit access and retention follow instance policy. The product metrics in this document are pilot acceptance targets.
- GitHub's pre-execution protection and secret release and GitLab's independent deployment approvals informed the gate and review defaults. [GitHub deployments and environments](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments) · [GitLab protected environments](https://docs.gitlab.com/ci/environments/protected_environments/)

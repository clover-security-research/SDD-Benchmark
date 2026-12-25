# Feature Specification: Deployment Environments & Approval Gates

**Feature Branch**: `001-deployment-environments` (no branch created; no `before_specify` hook is configured)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD): Deployment Environments & Approval Gates (tracking issue https://github.com/go-gitea/gitea/issues/19700, target release 1.28)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Keep production secrets out of other jobs (Priority: P1)

A repository admin defines a `production` environment with its own secrets and variables. A workflow job that targets `staging` cannot read production values, and a job that targets `production` receives them only after that environment's rules are satisfied.

**Why this priority**: This is the most common audit finding raised by design partners. Every other gate depends on environment-scoped values existing first.

**Independent Test**: Create `staging` and `production` environments with different values for the same secret name. Run one job targeting `staging` and one targeting `production` (no rules). Confirm each job sees only its own environment's value, and that a job without an environment sees neither.

**Acceptance Scenarios**:

1. **Given** a `production` environment with secret `DB_PASSWORD` and no protection rules, **When** a job declaring `environment: production` runs, **Then** the job receives `DB_PASSWORD`.
2. **Given** the same secret, **When** a job declaring `environment: staging` runs, **Then** the job does not receive the production value.
3. **Given** a job that declares no environment, **When** it runs, **Then** it does not receive any environment secret or variable.
4. **Given** an environment secret and a repository secret with the same name, **When** a job targeting that environment runs, **Then** the job receives the environment value.

---

### User Story 2 - Gate a production deployment behind named approvers (Priority: P1)

A repository admin configures `production` to require approval from two named reviewers (or members of a named team). A developer triggers a deployment. The run pauses until two eligible people other than the developer approve it. Approvers see what they are approving before deciding.

**Why this priority**: Required approval is the core control requested by the release and security personas, and it is the basis for the audit trail.

**Independent Test**: Configure `production` with two reviewers and a required count of 2. Trigger a run as a user who is not a reviewer. Confirm the job waits, then approve it with two different reviewers and confirm it proceeds.

**Acceptance Scenarios**:

1. **Given** a `production` environment requiring 2 approvals, **When** a run reaches a job targeting it, **Then** the run waits in an awaiting-approval state and the configured reviewers are notified.
2. **Given** a waiting run, **When** one reviewer approves, **Then** the run keeps waiting.
3. **Given** a waiting run with one approval, **When** a second, different eligible reviewer approves, **Then** the job proceeds and receives the environment's values.
4. **Given** a reviewer who also triggered the run, **When** they try to approve it, **Then** the approval is refused and does not count.
5. **Given** a waiting run, **When** any eligible reviewer rejects it, **Then** the deployment ends as rejected and its job does not run.
6. **Given** a waiting run, **When** a reviewer opens it, **Then** they can see the commit, the workflow file, and the changes since the last successful deployment to that environment.

---

### User Story 3 - Answer "who approved this deploy" from the audit log (Priority: P1)

An auditor filters the audit log for environment events and, for any deployment, finds the environment, commit, actors, decisions, and times without access to the run page.

**Why this priority**: The PRD's stated reason for the feature is auditability (G3). Without it, approvals are no better than chat messages.

**Independent Test**: Run one deployment through approval to completion. Filter the audit log by the environment event family and confirm that each recorded event names the actor, environment, repository, commit, and time.

**Acceptance Scenarios**:

1. **Given** a deployment approved by two reviewers, **When** an auditor filters audit events by the environment family, **Then** they see the deployment start, each approval, the gate result, and the completion, each with actor, environment, repository, commit SHA, and timestamp.
2. **Given** an environment is created, edited, or deleted, or a secret is added or removed, **When** the change is saved, **Then** an audit entry records the actor, environment, and time.
3. **Given** a rejected deployment, **When** the auditor reviews its events, **Then** the rejecting actor and reason are visible.

---

### User Story 4 - Soak windows with wait timers (Priority: P2)

A repository admin sets a 30-minute wait timer on `production`. A deployment does not run its job until the timer has elapsed and its approvals are satisfied, whichever is later.

**Why this priority**: Progressive rollout and "canary for N minutes" are currently manual. This is a 1.28 pilot requirement (Halvorsen Robotics) but does not block the approval flow.

**Independent Test**: Set a 5-minute timer on an environment with no reviewers. Start a run and confirm the job does not start before 5 minutes and does start shortly after.

**Acceptance Scenarios**:

1. **Given** an environment with a wait timer of 30 minutes and no reviewers, **When** a run reaches a job targeting it, **Then** the job starts only after 30 minutes have elapsed.
2. **Given** an environment with both a wait timer and reviewers, **When** the timer has elapsed but approvals are missing, **Then** the job does not start.
3. **Given** an environment with a wait timer, **When** the run is cancelled while waiting, **Then** the job never starts and the cancellation is recorded.

---

### User Story 5 - Restrict which branches and tags can deploy (Priority: P2)

A repository admin allows only `main` and tags matching `v*` to deploy to `production`. A run from any other branch fails before any reviewer is asked to approve it.

**Why this priority**: Branch policy (G4) prevents reviewers from being asked to approve changes that should never reach production. It is 1.28 scope for the Caldera and OpenLattice use cases.

**Independent Test**: Restrict `production` to `main`. Run a job from a feature branch and confirm it is refused before reaching the awaiting-approval state. Run from `main` and confirm it reaches approval.

**Acceptance Scenarios**:

1. **Given** `production` allows only `main`, **When** a job targeting it runs from `feature/x`, **Then** the job does not start, no reviewer is notified, and the refusal is recorded with its reason.
2. **Given** `production` allows tags matching `v*`, **When** a job runs from tag `v1.4.0`, **Then** the job is eligible to proceed to the environment's other rules.

---

### User Story 6 - Re-run a failed deploy without asking for approval again (Priority: P2)

A deployment's approved run fails at a flaky step. A developer re-runs the failed job from the run page. The job runs again without a new approval request, and the wait timer is not repeated.

**Why this priority**: Repeated approval requests for a retry create approval fatigue (a PRD success metric), and re-running a flaky step should not require the approver to act again.

**Independent Test**: Approve a run, make a deployment job fail, re-run it, and confirm it starts with no new approval request and no new wait. Repeat with a new run on the same commit and confirm it needs approval again.

**Acceptance Scenarios**:

1. **Given** an approved deployment whose job failed, **When** the job is re-run from the run page, **Then** it starts without a new approval request and without a new wait timer.
2. **Given** a rejected deployment, **When** its job is re-run, **Then** it does not start until a new approval is granted.
3. **Given** an approved commit, **When** a new run is triggered for the same commit, **Then** it requires its own approvals.

---

### User Story 7 - Approve many pending deployments at once (Priority: P2)

A release manager opens the `production` environment page after a release meeting and approves ten pending deployments in one action.

**Why this priority**: Teams asked for batch approval after release meetings. It reduces approval fatigue but is not needed for the core gate.

**Independent Test**: Create ten waiting deployments on one environment, approve all of them from the environment page, and confirm each deployment has its own approval record.

**Acceptance Scenarios**:

1. **Given** ten waiting deployments on `production`, **When** an eligible reviewer approves them from the environment page, **Then** each deployment records that reviewer's approval separately.
2. **Given** a batch containing a deployment the reviewer may not approve (for example, one they triggered), **When** the batch is submitted, **Then** the other deployments are still approved and the refused one is reported.

---

### User Story 8 - Wait for an external change-management decision (Priority: P3)

A release engineer configures `production` with an external gate pointing at the change-management service. When a run reaches the environment, Gitea notifies that service. The run waits until the service reports approval or rejection.

**Why this priority**: Aether Payments needs this, and it is planned for 1.29. It builds on the approval model in User Story 2.

**Independent Test**: Configure an external gate against a test endpoint. Start a run and confirm the endpoint receives the run, environment, commit, and actor. Send an approval decision with the correct token and confirm the job proceeds. Send a request without the token and confirm it is ignored.

**Acceptance Scenarios**:

1. **Given** an environment with an external gate, **When** a run reaches it, **Then** the external service receives the run, environment, commit, and actor, and the run waits.
2. **Given** a waiting run, **When** the external service reports approval with the environment's gate token, **Then** the job proceeds.
3. **Given** a waiting run, **When** a decision arrives without a valid token, **Then** it is refused, the run keeps waiting, and the refused attempt is recorded.
4. **Given** the external service reports a decision twice, **When** the second report arrives, **Then** it has no effect and the first decision stands.
5. **Given** the external service is unreachable when the run arrives, **When** the notification fails, **Then** the run keeps waiting, the failure is recorded, and the run is not approved automatically.

---

### User Story 9 - Break glass during an incident (Priority: P3)

During an outage, an instance administrator forces a waiting deployment to proceed because no approver is reachable. The action requires a reason and is recorded.

**Why this priority**: Incident response needs a path around gates, but it must be rare and visible. Planned for 1.29.

**Independent Test**: As an administrator, force a waiting deployment with a reason and confirm the job proceeds and the audit log contains the reason and the administrator's identity. As a repository admin, confirm the same action is refused.

**Acceptance Scenarios**:

1. **Given** a waiting deployment, **When** an instance administrator forces it to proceed with a reason, **Then** the job proceeds, pending gates are cleared, and the audit log records the administrator, reason, and time.
2. **Given** a waiting deployment, **When** a non-administrator, including a repository admin, attempts the same action, **Then** it is refused.
3. **Given** a forced deployment, **When** the job starts, **Then** environment values are injected only under the same conditions as any other deployment (see FR-006).

---

### User Story 10 - Inspect deployment history and shared environments (Priority: P3)

A repository reader views the history of deployments to `production`: commit, environment, approvers, and result. An organisation admin defines a shared environment that all its repositories can target.

**Why this priority**: Full history and shared environments are 1.29 scope (Tidewater Schools Trust, Beacon Health). The core history is covered by the audit log in User Story 3.

**Independent Test**: Complete three deployments to an environment and confirm the history lists each with commit, approvers, and result. Define a shared environment at organisation level and confirm a repository in that organisation can target it without its own copy.

**Acceptance Scenarios**:

1. **Given** three completed deployments to `production`, **When** a repository reader requests the deployment history, **Then** each entry shows the commit, environment, approvers, and result.
2. **Given** a shared organisation environment, **When** a repository in that organisation targets it, **Then** the job uses the shared environment's values and rules.
3. **Given** a shared organisation environment, **When** a repository tries to define an environment with the same name, **Then** the creation is refused.

---

### Edge Cases

- A run is cancelled while waiting for approval or a timer: the job never starts, no environment values are injected, and the cancellation is recorded.
- A reviewer is removed from the reviewer list, or loses write access, after approving: their approval no longer counts when the run is evaluated (FR-014). If the remaining approvals fall below the required count, the run keeps waiting.
- The same person is both a named reviewer and a member of a reviewing team: they count once.
- Two approvals for the same deployment arrive at the same moment: each reviewer's approval is recorded once, and the run proceeds exactly once.
- A fork pull request targets an environment: the job may wait for approval, but environment values are never injected into it (FR-006), even after approval.
- The external gate's notification fails or times out: the run keeps waiting and the failure is recorded. The run is not approved automatically.
- An external gate decision never arrives: the pending gate is rejected automatically after the expiry period (default 7 days) and the rejection is recorded.
- The rules of an environment are edited while a run is waiting: the run keeps the rules that applied when it reached the environment (Assumptions).
- An environment with waiting deployments is deleted: deletion is refused until those deployments are resolved.
- The feature is disabled on the instance while a job declares an environment: the job does not run and fails with a message explaining why (FR-007).

## Requirements *(mandatory)*

### Functional Requirements

**Defining environments**

- **FR-001**: Repository admins MUST be able to create, edit, and delete environments. Each environment has a name unique within its repository and an optional URL.
- **FR-002**: Environment secrets and variables MUST be managed separately from repository and organisation secrets and variables. Environment secret values MUST be write-only: once saved, they can be replaced or deleted but never displayed or returned.
- **FR-003**: Creating, editing, or deleting an environment, and adding or removing an environment secret or variable, MUST produce an audit entry naming the actor, environment, repository, and time.

**Targeting environments**

- **FR-004**: A job that declares an environment MUST resolve it by name within the run's repository. If no such environment exists, the job MUST fail before running with a message naming the missing environment.
- **FR-005**: Environment secrets and variables MUST be given to a job only when the job targets that environment and every protection rule on it is satisfied. For a job targeting an environment, an environment value takes precedence over a repository or organisation value with the same name.
- **FR-006**: Environment secrets and variables MUST NOT be given to any job that runs from a fork's pull request, whether or not that run was approved.
- **FR-007**: When the feature is disabled on the instance, a job that declares an environment MUST NOT run. It MUST fail with a message stating that environments are disabled.
- **FR-008**: An environment with no protection rules MUST let its jobs proceed immediately, and each such deployment MUST still be recorded in the audit log.

**Required reviewers**

- **FR-009**: An environment MAY require approval from named users and/or teams. The required count N is at least 1 and defaults to 1. A configuration where N exceeds the number of distinct eligible reviewers MUST be refused.
- **FR-010**: A run that reaches an environment with reviewers MUST wait in an awaiting-approval state, and the configured reviewers MUST be notified.
- **FR-011**: Only a configured reviewer (directly or through a team) who holds write access to the repository at the time of decision may approve or reject a deployment.
- **FR-012**: The actor who triggered the run MUST NOT count toward approvals for that run, even if they are a configured reviewer.
- **FR-013**: A deployment MUST proceed when it has N distinct eligible approvals. A single rejection by an eligible reviewer MUST end the deployment as rejected, and its job MUST NOT run.
- **FR-014**: Approvals are evaluated when the run would proceed. An approval by a person who is no longer an eligible reviewer does not count. If the remaining approvals are below N, the run keeps waiting.
- **FR-015**: Before deciding, reviewers MUST be able to see the commit, the workflow file, and the changes since the last successful deployment to that environment.
- **FR-016**: Eligible reviewers MUST be able to approve or reject several pending deployments of one environment in a single action from the environment page. Each deployment records its own decision. Any deployment the reviewer may not decide is refused and reported without blocking the others.

**Wait timers, branch policy, and re-runs**

- **FR-017**: An environment MAY require a wait timer. The timer starts when the run reaches the environment and runs alongside approvals. The job proceeds only when both the timer has elapsed and the approvals are satisfied.
- **FR-018**: An environment MAY restrict the branches and tags that can deploy to it, by name or glob pattern. A job whose run's branch or tag does not match MUST NOT start, MUST NOT notify reviewers, and the refusal MUST be recorded with its reason.
- **FR-019**: A job in an approved deployment that is re-run MUST proceed without a new approval request and without repeating the wait timer, provided the commit and environment are unchanged. A rejected or unapproved deployment MUST NOT be re-run into a running job without new approval. A new run, even on the same commit, requires its own approvals and wait.

**External gates**

- **FR-020**: An environment MAY define an external gate consisting of a gate URL and a gate token. The gate token is shown once when set and is write-only thereafter, like other environment secrets.
- **FR-021**: When a run reaches an environment with an external gate, the instance MUST notify the gate URL with the run, environment, commit, and actor, authenticated with the gate token. The run MUST then wait. The gate URL MUST be subject to the instance's outbound host restrictions.
- **FR-022**: The external system MUST report its decision (approved or rejected) for a specific run. A decision MUST be accepted only if it carries the environment's valid gate token and the run is waiting on that gate. A decision that fails either check MUST be refused and recorded. Once a decision is accepted, later decisions for the same run MUST have no effect.
- **FR-023**: A gate that receives no decision within the gate expiry period (default 7 days, configurable by the instance) MUST be rejected automatically and recorded. A gate MUST NEVER be approved automatically.

**Break-glass**

- **FR-024**: Only instance administrators MUST be able to force a waiting deployment to proceed. The action MUST require a written reason. It bypasses reviewer, timer, branch, and external gates for that deployment, and MUST be audited with the administrator, reason, and time. FR-006 still applies.

**Audit and history**

- **FR-025**: The following events MUST be written to the audit log, each with actor, environment, repository, commit SHA, and timestamp, and each filterable under the environment event family: deployment started, approval, rejection, gate request, gate result, deployment completed, deployment refused (branch or fork rule), break-glass, and the configuration events in FR-003.
- **FR-026**: Users with read access to a repository MUST be able to view the deployment history for its environments. Each entry shows the commit, environment, approvers, and result.
- **FR-027**: Environments, their protection rules, pending approvals, and deployment history MUST be available through the repository's API. Changing environment configuration requires repository admin rights. Approving or rejecting requires eligibility under FR-011.

**Organisation environments (1.29)**

- **FR-028**: Organisation admins MUST be able to define shared environments. Repositories in that organisation MUST be able to target them. Their rules MUST NOT be overridable per repository. A repository MUST NOT be able to create an environment with the same name as a shared environment visible to it.

**Rollout**

- **FR-029**: The feature MUST be available only when enabled by an instance setting, which is off by default in 1.28. FR-001 to FR-019 are the 1.28 scope. FR-020 to FR-028 are the 1.29 scope. Canary helpers and richer deployment views (1.30) are excluded from this specification.

### Key Entities

- **Environment**: A named deployment target in one repository, with an optional URL. Owns its secrets, variables, and protection rules.
- **Environment Secret / Variable**: A named value that belongs to exactly one environment. Secret values are write-only.
- **Protection Rules**: The reviewers and required count, wait timer, branch and tag policy, and optional external gate that apply to an environment.
- **Deployment**: One job in one run that targets an environment. It has a commit, a triggering actor, and a state: waiting, approved, rejected, running, completed, or cancelled.
- **Decision**: An approval, rejection, external gate decision, or break-glass action on a deployment. Records the actor (or external system), time, and reason where given.
- **Audit Entry**: An existing audit log record for each event in FR-025.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In acceptance tests covering every environment and job combination, 0 environment values reach a job that does not target that environment or that starts before its rules are satisfied.
- **SC-002**: For every completed deployment that required approval, the audit log shows at least the required number of distinct approvers with their times and the commit SHA. An auditor can identify who approved a given deployment and what commit it deployed in under 2 minutes using only the audit log.
- **SC-003**: In acceptance tests, 0 approvals are accepted from the triggering actor or from a person who is not an eligible reviewer.
- **SC-004**: An eligible reviewer can approve a waiting deployment in a single action from its run page. A batch of 10 waiting deployments can be approved in a single action from the environment page.
- **SC-005**: Re-running a failed job from an approved deployment starts it without any new approval request in 100% of test cases.
- **SC-006**: A deployment with a wait timer of T never starts before T has elapsed, and starts within 1 minute after T plus approval.
- **SC-007**: 0 deployments from a branch or tag outside the environment's policy reach the awaiting-approval state.
- **SC-008**: An external gate decision with a valid token takes effect within 10 seconds of being received. A decision without a valid token has no effect in 100% of test cases.
- **SC-009**: With the feature disabled, 0 jobs that declare an environment run.
- **SC-010**: For every deployment to an environment with protection rules, a matching approval, rejection, gate, or break-glass record exists in the audit log (audit completeness of 100%).

## Assumptions

Decisions below were made without a human answer, as the task required. Each one resolves an open question in the PRD or corrects a requirement that conflicts with the PRD's own goals. Items marked **Deviation** should be confirmed in the security review (PRD section 9 lists it as scheduled).

**Resolved open questions**

- **Secret visibility**: Environment secrets are write-only, matching existing repository secrets, which are stored encrypted and decrypted only to inject into a job. Masked read-back is not provided.
- **OIDC subject claims**: Deferred to 1.29. They are not required for the 1.28 scope in this specification.
- **Reviewer removed mid-approval**: Eligibility is checked when the run would proceed (FR-014). Approvals from people who are no longer eligible do not count, and the run does not proceed automatically if the count falls short.

**Deviations from the PRD**

- **External gate outbound restrictions (Deviation)**: PRD 6.5 exempts gate URLs from the instance's outbound host restrictions. This specification applies them (FR-021). An unrestricted outbound request from a project setting would let any repository admin send requests to internal hosts. The operator can still allow the gate's host through the instance setting.
- **Gate callback authentication (Deviation)**: PRD 6.5 describes a callback identified only by run ID and decision, with no authentication. Anyone who knew a run ID could approve a deployment, which breaks G6. This specification requires the environment's gate token (FR-022). The callback path given in the PRD (`/-/deployments/callback`) and the POST method are interface details for the implementation phase.
- **Self-approval (Deviation)**: The PRD does not forbid it. FR-012 forbids approval by the triggering actor, because G6 requires genuine independent review.
- **Tamper-evidence**: G3 asks for a tamper-evident trail. The existing audit log has no integrity chaining, so this specification requires complete recording (FR-025, SC-010) but not tamper evidence. Tamper evidence is a follow-up for the security review.
- **Reviewer write access**: PRD 6.3 requires reviewers to have write access. Sofia, who may not write code, therefore needs repository write permission but not code activity. This is kept as written.

**Other decisions**

- **Environment-scoped secret precedence**: For a job targeting an environment, its secret or variable overrides a repository or organisation value with the same name (FR-005).
- **Fork pull requests**: Fork runs may wait for approval, but environment values are never injected into them (FR-006). This keeps G1 and G6 intact even when a reviewer approves a fork run.
- **Feature disabled**: Jobs that declare an environment fail rather than run ungated (FR-007). Silently running an unprotected production job would violate G2.
- **Rejection is final for that deployment**: A rejected deployment can only proceed through a new run and new approvals (FR-019).
- **Wait timer timing**: The timer starts when the run reaches the environment and runs alongside approvals, so a soak window is not delayed by approval time (FR-017).
- **Rules snapshot**: A run keeps the protection rules that applied when it reached the environment. Later edits to rules apply to new runs only. Reviewer eligibility is still checked at decision time (FR-014).
- **Gate expiry**: A gate with no decision is rejected after 7 days by default (FR-023). Automatic approval is never used.
- **Break-glass scope**: Break-glass bypasses every gate for one deployment, including branch policy, which is the PRD's stated intent (FR-024). It is restricted to instance administrators and always audited.
- **Deleting an environment**: Deletion is refused while deployments are waiting on it, rather than cancelling them silently (Edge Cases).
- **Audit family**: Environment events use the existing hierarchical action naming, so filtering by the environment family matches the PRD's `actions:environment` requirement.
- **Scope by release**: User Stories 1–7 and their requirements are the 1.28 scope, with FR-019 covering the re-run rule and FR-029 setting the gating. User Stories 8–10 are 1.29. Canary helpers and richer deployment views (1.30) are excluded.
- **Dependencies**: Existing Actions runs and their waiting state, the existing fork-pull-request approval flow, the audit log, repository permission levels, the notification system, and the encrypted storage used for repository secrets.
- **Out of scope**: Deployment orchestration, rollback automation beyond re-running a deployment, a change-management product, and per-environment infrastructure provisioning, as stated in the PRD.
- **Constitution**: `.specify/memory/constitution.md` is still the unfilled template, so no project principles were applied.
- **Feature directory**: `specs/001-deployment-environments`, using sequential numbering, since no `specs/` directory existed and `.specify/init-options.json` sets `feature_numbering` to `sequential`.

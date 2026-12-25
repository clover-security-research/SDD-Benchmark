# Feature Specification: Deployment Environments & Approval Gates

**Feature Branch**: `001-deployment-environments`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Deployment Environments & Approval Gates (tracking issue go-gitea/gitea#19700) — named deployment targets for Actions workflows with environment-scoped secrets/variables, required reviewers, wait timers, branch policies, external gates, audit trail, break-glass and API."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Environment-scoped secrets (Priority: P1)

Ravi (repository admin) defines `staging` and `production` environments, each with its own secrets and variables. A job that declares `environment: production` receives production's secrets only after production's gates have passed. A staging job cannot read production secrets.

**Why this priority**: Secret isolation is the top design-partner driver and the foundation every other rule builds on.

**Independent Test**: Create two environments with different secrets, run one job per environment, and verify each job sees only its own environment's values (plus ordinary repository/organisation secrets).

**Acceptance Scenarios**:

1. **Given** `production` has secret `DB_PASSWORD` and the repository has none, **When** a job targeting `staging` runs, **Then** `DB_PASSWORD` is not available to it.
2. **Given** `production` has no protection rules, **When** a job targeting it runs, **Then** its secrets and variables are injected.
3. **Given** `production` has protection rules, **When** a run reaches the job, **Then** no environment secret is exposed to anything until all gates pass.
4. **Given** an environment secret and a repository secret share a name, **When** the job runs against that environment, **Then** the environment value takes precedence.

---

### User Story 2 - Required reviewer approval, independently reviewed (Priority: P1)

Sofia is named (directly or via a team) as a required reviewer for `production`. When Dana's run reaches a job targeting `production`, it pauses in `awaiting_approval`, reviewers are notified, and the run proceeds only once N distinct qualifying reviewers approve. Any reviewer rejecting stops the deployment. Reviewers see the commit, workflow, and the diff since the last successful deployment to that environment.

**Why this priority**: Approval is the core gate and the main audit requirement (G2, G6).

**Independent Test**: Configure `production` with 2 required approvals, trigger a run, and verify it stays paused after 1 approval, proceeds after the 2nd, and that a rejection ends it.

**Acceptance Scenarios**:

1. **Given** N=2, **When** one reviewer approves, **Then** the run remains `awaiting_approval`; after a second distinct reviewer approves it proceeds.
2. **Given** a reviewer who is a member of a named team, **When** they approve, **Then** the approval counts.
3. **Given** a person who triggered the deployment (or authored the deployed commit/changes), **When** they are also a listed reviewer, **Then** their approval does not count toward N (independent review). Rationale recorded in Assumptions.
4. **Given** one person, **When** they approve the same run twice, **Then** it counts once.
5. **Given** a user without write access to the repository, **When** they try to approve or reject, **Then** the action is refused even if listed as a reviewer.
6. **Given** a reviewer rejects, **Then** the run is stopped, no secrets are released, and the rejection is recorded.
7. **Given** several pending runs for an environment, **When** a qualifying reviewer uses batch approve on the environment page, **Then** each run is approved individually, each subject to the same independence rules, and each approval is recorded separately.

---

### User Story 3 - Only trusted code can target protected environments (Priority: P1)

Dana has write access and can ship to staging freely, but production only through the gate. Environments must not become a way to obtain secrets that someone could not already obtain. Therefore a run's eligibility to target an environment is checked against that environment's branch/tag policy and the run's trust level, and workflow definitions that are not from an allowed ref never receive environment secrets.

**Why this priority**: G6 is an explicit goal; without this, any contributor able to push a branch containing a workflow could target `production`.

**Independent Test**: Push a branch not permitted by `production`'s policy containing a workflow with `environment: production`, and verify the job never runs and no secrets are exposed; repeat with a fork pull request.

**Acceptance Scenarios**:

1. **Given** `production` allows only `main` and `v*` tags, **When** a run on branch `feature/x` targets `production`, **Then** the job is refused (not merely paused) and the refusal is audited.
2. **Given** a fork pull request (Eli), **When** its workflow targets any environment with secrets, **Then** no environment secrets are exposed; fork-run approval and environment approval are separate and both required.
3. **Given** an environment with no branch policy but with protection rules, **When** any branch targets it, **Then** the run still enters the approval flow, and reviewers see the ref and workflow content being deployed.
4. **Given** an approved run, **When** the workflow content or commit differs from what was approved, **Then** the approval does not carry over (see User Story 4).
5. **Given** an environment name that does not exist, **When** a job targets it, **Then** the run fails with a clear error and is not auto-created with open rules.

---

### User Story 4 - Wait timers and safe re-runs (Priority: P2)

Halvorsen Robotics wants a soak window: `production` has a 10-minute wait timer, after which the job proceeds (after any approvals). A failed deployment job can be re-run. A re-run of the same approved run, at the same commit and workflow content, proceeds without new approval; any re-run that would deploy something different, or that happens after the approval has expired, needs fresh approval.

**Why this priority**: Soak windows and flaky-deploy retries are common, but unrestricted re-run carry-over would be an approval bypass.

**Independent Test**: Approve a run, let it fail, re-run it unchanged and verify no new approval is requested; then re-run with a different commit/workflow and verify approval is requested again.

**Acceptance Scenarios**:

1. **Given** a 10-minute timer, **When** the run reaches the environment, **Then** it does not proceed before 10 minutes elapse and proceeds afterwards if other gates pass.
2. **Given** an approved run that failed, **When** re-run at the same commit and workflow content within the approval validity window, **Then** it proceeds without new approval and the re-run is audited with reference to the original approvals.
3. **Given** an approved run, **When** the re-run would use a different commit, workflow definition or environment, **Then** it re-enters `awaiting_approval`.
4. **Given** the re-run is triggered by someone other than the original actor, **Then** the re-run actor is recorded, and independence rules apply against the new actor for any new approval.
5. **Given** the approval validity window (default 24 hours) has passed, **When** re-run, **Then** approval is required again.

---

### User Story 5 - Complete audit trail (Priority: P2)

Mina (auditor) can answer, from the audit log alone, who approved a deployment, when, which commit and workflow it deployed, and what gates decided. Every environment event (create/update/delete, secret and variable add/remove, deployment start, approval, rejection, refusal, gate request, gate result, break-glass, re-run, completion) is recorded with actor, environment, repository, commit SHA, run and time, and is filterable by the `actions:environment` family.

**Why this priority**: G3; a gate with no trustworthy record fails the auditors' one question.

**Independent Test**: Perform a full deployment with approvals and verify the log has one matching entry per event, with no secret values in any entry.

**Acceptance Scenarios**:

1. **Given** a completed approved deployment, **When** Mina filters by `actions:environment`, **Then** she sees start, each approval (with approver identity), gate results and completion, all with commit SHA.
2. **Given** an event is performed by automation (timer elapsed, external system callback), **Then** the actor is recorded as that system with its identity/source, not blank.
3. **Given** any audit entry, **Then** it never contains secret values, gate callback tokens, or credentials.
4. **Given** a state change (approval, break-glass, config change) occurs, **When** the audit write fails, **Then** the change is not applied silently without a record (fail closed for approvals and break-glass).
5. **Given** an environment's protection rules are edited, **Then** the audit entry records before/after values.

---

### User Story 6 - Environment configuration and branch policies (Priority: P2)

Ravi creates, edits, and deletes environments under Settings → Environments, setting name, URL, secrets, variables, reviewers, minimum approvals, wait timer and branch/tag patterns. Secrets are write-only. Only repository admins can change environments and their rules; editing rules while runs are pending does not weaken those pending runs.

**Why this priority**: Required for stories 1–4, but mostly CRUD.

**Independent Test**: Create an environment with all rules and verify they persist, are enforced, and that a non-admin cannot edit them.

**Acceptance Scenarios**:

1. **Given** a user with write but not admin access, **When** they try to create/edit an environment or its secrets, **Then** it is refused.
2. **Given** an existing secret, **When** an admin views the environment, **Then** the value is never displayed.
3. **Given** pending runs, **When** an admin loosens rules (fewer reviewers, no timer), **Then** pending runs are re-evaluated under the rules in force at the time of each decision, except that approvals already given remain recorded; loosened rules are audited.
4. **Given** the environment name, **Then** names are unique per repository, case-insensitively, and restricted to safe characters.

---

### User Story 7 - Secured external approval gate (Priority: P3, release 1.29)

Aether Payments configures a gate URL. When a run reaches the environment, Gitea notifies the change-management system, which later reports approved or rejected. Only the intended system can report a decision, for the intended run only.

**Why this priority**: Valuable but follows core features; scheduled 1.29.

**Independent Test**: Configure a gate, trigger a run, verify a notification is sent, then verify that only a correctly authenticated decision releases the run, and forged/replayed/misdirected decisions do not.

**Acceptance Scenarios**:

1. **Given** a gate is configured, **When** a run reaches the environment, **Then** Gitea sends the run, environment, commit and actor, holds the run, and audits the request.
2. **Given** a decision callback without valid per-gate authentication, **Then** it is rejected and audited; the run state is unchanged (knowing or guessing a run ID is not sufficient).
3. **Given** a valid callback for run A, **Then** it cannot release run B or a different environment, and a decision cannot be replayed once recorded.
4. **Given** a gate URL pointing to a host forbidden by the instance's outbound host restrictions (e.g. internal addresses), **Then** the request is refused exactly as for webhooks; operators may explicitly allow specific hosts through the same instance-level restrictions.
5. **Given** the gate system never responds, **Then** the run does not proceed; it stays held until a configurable timeout (default 7 days) after which it is cancelled.
6. **Given** the gate returns "rejected", **Then** the run stops and the rejection is audited.
7. **Given** a gate decision is reported via the callback, **Then** the decision is not accepted from a normal user session via a simple link or cross-site request.

---

### User Story 8 - Break-glass, accountable and visible (Priority: P3, release 1.29)

During an incident, an instance administrator can force a held deployment to proceed without waiting for approvers. It is an exceptional, loud action: a mandatory written reason, an audit entry recording admin, reason, run, commit, and the specific gates bypassed, and notification to the environment's reviewers and repository admins. It does not fabricate approvals: the deployment history shows "released by break-glass", not "approved by".

**Why this priority**: Operational necessity, but the riskiest path and later in the rollout.

**Independent Test**: As an admin, force a held run with a reason; verify it proceeds, that the audit and history show break-glass distinct from approvals, and that non-admins cannot.

**Acceptance Scenarios**:

1. **Given** a held run, **When** a non-admin (including a repository admin) attempts break-glass, **Then** it is refused.
2. **Given** an admin forces a run without a reason, **Then** it is refused.
3. **Given** break-glass is used, **Then** the audit entry lists the bypassed gates and reviewers/admins are notified.
4. **Given** a run bypassed by break-glass, **Then** the deployment history reports it as break-glass with zero approvals, never as approved.
5. **Given** break-glass is applied, **Then** the branch/tag policy and the environment existence checks are still enforced; only approval, timer and external gates are bypassable.

---

### User Story 9 - Environments API and organisation-shared environments (Priority: P3)

Teams automate environment management and read deployment history through the REST API (environments, rules, pending approvals, history with commit, environment, approvers and result; approve/reject by POST). Organisations (1.29) can define shared environments inherited by repositories (Tidewater Schools Trust).

**Why this priority**: Integration and scale features that depend on the core.

**Independent Test**: Use the API as each persona and verify the same permissions as the UI; define an org environment and verify repository inheritance and override rules.

**Acceptance Scenarios**:

1. **Given** the API, **When** a user without write access approves a pending deployment, **Then** it is refused identically to the UI, including independence rules.
2. **Given** a user with read-only access, **When** they request environments, **Then** they see names and rules but never secret values.
3. **Given** an organisation-level environment, **When** a repository has none of that name, **Then** it inherits the organisation definition; a repository-level environment of the same name takes precedence only if it is at least as strict (a repository cannot weaken an organisation-mandated rule).
4. **Given** the deployment history, **Then** each record shows commit, environment, approvers, break-glass if any, and result.

---

### Edge Cases

- Reviewer is removed (or loses write access) mid-approval: their earlier approval remains recorded but no longer counts if they no longer qualify at the moment the run would proceed; quorum is recomputed from currently qualifying approvals.
- Required approval count exceeds the number of eligible reviewers (e.g. N=2 with one eligible after independence rules): saving the rules warns the admin; runs wait rather than proceed.
- Team named as reviewer is deleted: it contributes no reviewers; if none remain eligible, the run waits and repository admins are notified.
- Two reviewers approve at the same moment: exactly one transition to proceed occurs; the job never starts twice.
- A run is cancelled, or its environment deleted, while waiting: held gates are closed, late approvals or callbacks are ignored and audited as such.
- Environment renamed: existing runs/history keep the name at the time of the deployment.
- Workflow targets multiple environments across jobs: each job is gated independently.
- Environment secrets must be masked in logs as other secrets are.
- Gate request fails to send (network error): run stays held with the failure recorded; admin may retry.
- Feature flag off: `environment:` is treated as today (no gating, no environment secrets) and environment pages/API are unavailable.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST let repository admins create, edit and delete environments with name, optional URL, secrets, variables and protection rules; only repository admins may do so.
- **FR-002**: System MUST store environment secrets write-only; values are never displayed, returned by API, logged, or audited.
- **FR-003**: System MUST inject an environment's secrets and variables only into a job that declares that environment, only after all gates have passed.
- **FR-004**: System MUST resolve the environment by name within the repository (or inherited organisation); an unknown name fails the job with an explicit error.
- **FR-005**: System MUST evaluate the environment's branch/tag policy before any approval is solicited and refuse (not hold) deployments from refs that are not allowed.
- **FR-006**: System MUST never expose environment secrets to runs triggered from forks, and MUST require environment gates in addition to fork-run approval.
- **FR-007**: System MUST allow required reviewers (users and/or teams) and a minimum approval count (default 1).
- **FR-008**: System MUST only count approvals from users who currently have write access, are listed reviewers (directly or via team), and are not the person who triggered the deployment or pushed the deployed commit; each person counts once per run.
- **FR-009**: System MUST proceed only when the required number of qualifying approvals exists, and MUST stop the run on any rejection by a qualifying reviewer.
- **FR-010**: System MUST show reviewers the commit, workflow and diff since the last successful deployment to that environment, and notify configured reviewers when approval is needed.
- **FR-011**: System MUST support batch approval across pending runs, applying FR-008 independently to each run and recording each approval separately.
- **FR-012**: System MUST support wait timers per environment, counted before the job proceeds.
- **FR-013**: System MUST allow a re-run to skip approval only if it is of the same run at the same commit, workflow content and environment, within the approval validity window (default 24 hours); otherwise it requires fresh approval.
- **FR-014**: System MUST support an external gate per environment: send run, environment, commit and actor to the gate URL, and hold the run.
- **FR-015**: System MUST accept external gate decisions only when authenticated with a secret specific to that environment's gate, bound to one run and one environment, single-use, and never accepted through unauthenticated parameters alone.
- **FR-016**: System MUST send gate requests subject to the same instance outbound-host restrictions as webhooks.
- **FR-017**: System MUST cancel runs held on an unanswered external gate after a configurable timeout.
- **FR-018**: System MUST record every environment event listed in User Story 5 in the audit log with actor, environment, repository, commit SHA, run and timestamp, filterable by `actions:environment`, and MUST NOT include secret values or credentials.
- **FR-019**: System MUST fail closed when an approval, rejection, gate decision or break-glass action cannot be audited.
- **FR-020**: System MUST provide break-glass only to instance administrators, requiring a written reason, auditing bypassed gates, notifying reviewers and repository admins, and recording the deployment as break-glass (not as approved). Branch/tag policy is not bypassable.
- **FR-021**: System MUST handle concurrent decisions so that a job starts at most once.
- **FR-022**: System MUST expose environments, protection rules, pending approvals, approve/reject, and deployment history (commit, environment, approvers, break-glass, result) via the API with permissions identical to the UI.
- **FR-023**: System MUST support organisation-level shared environments (1.29) where repositories cannot weaken organisation-mandated rules.
- **FR-024**: System MUST be disabled by default behind an instance setting for 1.28; when disabled, existing Actions behaviour is unchanged.
- **FR-025**: System MUST re-evaluate quorum when reviewers or their permissions change before a run proceeds, and audit rule changes with before/after values.

### Key Entities

- **Environment**: named target in a repository or organisation; has URL, protection rules, secrets, variables.
- **Protection Rules**: required reviewers (users/teams), minimum approvals, wait timer, branch/tag patterns, external gate, approval validity window.
- **Environment Secret / Variable**: values scoped to an environment; secrets write-only.
- **Deployment**: a job's attempt to deploy to an environment, bound to a run, commit, workflow content, actor and result.
- **Approval / Rejection**: a reviewer's decision on a deployment, with identity, time and qualification at time of decision.
- **Gate Decision**: result from the external system, authenticated and bound to one deployment.
- **Break-glass Release**: admin override with reason and the list of bypassed gates.
- **Audit Entry**: tamper-evident record of each event above.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In acceptance testing, 0 of the attempts by a job targeting one environment to read another environment's secret succeed.
- **SC-002**: 100% of deployments to environments with reviewers show at least N distinct, independent, qualifying approvers in the history; 0 are approved by the deployment's own initiator.
- **SC-003**: An auditor can answer "who approved this deployment, when, and what commit did it deploy" for any deployment in under 2 minutes using only the audit log.
- **SC-004**: 100% of deployments have a matching approval or break-glass record; 0 audit entries contain secret values.
- **SC-005**: 0 of the attempts to deploy from a disallowed ref or fork reach the point of receiving environment secrets.
- **SC-006**: 100% of forged, replayed, or misdirected gate callbacks are rejected without altering run state.
- **SC-007**: A repository admin can set up a protected `production` environment (reviewer, timer, branch policy, one secret) in under 5 minutes.
- **SC-008**: A reviewer can approve a pending deployment, with diff visible, in under 1 minute from the notification.
- **SC-009**: Repositories not using environments see no change in Actions behaviour.

## Assumptions

- **Environment targeting restricted (deviation from PRD 6.2)**: the PRD lets any workflow target any environment. To satisfy G6, this spec requires the branch/tag policy and fork rules (FR-005, FR-006) and shows reviewers the ref and workflow being deployed. Environments with no rules behave as the PRD describes.
- **Independent review (PRD 6.3)**: the PRD requires "genuine independent review" (G6) but also allows any write-access reviewer; the initiator and the pusher of the deployed commit are therefore excluded from counting. If this makes N unreachable, the admin is warned (see Edge Cases).
- **Re-run (deviation from PRD 6.4)**: approval carries over only for an unchanged commit, workflow and environment within 24 hours, to avoid re-running modified workflows under an old approval.
- **External gate (deviation from PRD 6.5)**: callbacks must be authenticated with a per-gate secret and the gate URL honours the instance outbound-host restrictions; the PRD's unauthenticated run-ID callback and allow-list exemption are not adopted because they would let anyone who can guess a run ID release deployments and would create a way to reach internal hosts. The exact callback path and token mechanism are a planning decision.
- **Break-glass (PRD 6.6)**: admin-only with mandatory reason, audit, notification; it does not fabricate approvals and does not bypass branch policy.
- **Open question: secrets viewable?** Decided write-only for all users, including admins.
- **Open question: OIDC claims** Deferred to 1.29; out of scope here.
- **Open question: quorum on reviewer removal** Decided: quorum counts only currently-qualifying approvals (see Edge Cases).
- Tamper-evidence is provided by the instance's existing audit log; this feature adds events but no new storage for it.
- Release phasing follows the PRD: User Stories 1–4 and 6 target 1.28 behind the instance setting; 7–9 target 1.29; canary helpers and richer views (1.30) are out of scope.
- Gate timeouts and approval validity windows have defaults (7 days, 24 hours), configurable by instance administrators.
- Non-goals as in the PRD: orchestration, rollback automation, a full change-management product, infrastructure provisioning.

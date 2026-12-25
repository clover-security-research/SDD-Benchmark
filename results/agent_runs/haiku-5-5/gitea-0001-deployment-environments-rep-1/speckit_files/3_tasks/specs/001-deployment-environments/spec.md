# Feature Specification: Deployment Environments & Approval Gates

**Feature Branch**: Not created (this step runs in a detached worktree; no `before_specify` hook is registered)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Deployment Environments & Approval Gates' (Draft v0.3, target release 1.28)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Keep production secrets out of other jobs (Priority: P1)

Ravi, a repository admin, defines a `production` environment with its own secrets and variables. A workflow job that declares `environment: production` receives those values only once the environment's rules are satisfied. A job that targets `staging`, or does not declare an environment, cannot read them.

**Why this priority**: The most common audit finding in the design-partner interviews. It is the core reason the feature exists and delivers value even with no approval rules configured.

**Independent Test**: Create two environments with differently valued secrets of the same name. Run one job per environment and one job with no environment. Each job sees only the values for its own environment, or none.

**Acceptance Scenarios**:

1. **Given** a `production` environment with secret `DB_PASSWORD` and no protection rules, **When** a job declaring `environment: production` runs, **Then** the job sees the `production` value of `DB_PASSWORD`.
2. **Given** the same secret exists in `staging`, **When** a job declaring `environment: staging` runs, **Then** the job sees only the `staging` value.
3. **Given** a job that declares no environment, **When** it runs, **Then** it cannot see any environment-scoped secret.
4. **Given** a `production` environment with a required reviewer who has not yet approved, **When** the job declaring `production` is pending, **Then** no environment secret has been injected into that job.

---

### User Story 2 - Require named approval before production deploys (Priority: P1)

Sofia, a release approver, is named as a required reviewer for `production`. Dana, a developer with write access, triggers a deployment. The run pauses before the production job, Sofia is notified, and the job proceeds only after the configured number of approvals. Dana can see the run is waiting but cannot approve her own run.

**Why this priority**: Directly answers the auditor's question "who approved this deploy and when" and is the main gate for regulated teams.

**Independent Test**: Configure `production` with one required reviewer, trigger a run that targets it, approve as the reviewer, and confirm the job starts only after approval and the approval is recorded against the run.

**Acceptance Scenarios**:

1. **Given** `production` requires 1 approval, **When** a run reaches a job targeting it, **Then** the run enters a waiting-for-approval state and each configured reviewer is notified.
2. **Given** the run is waiting, **When** an eligible reviewer approves, **Then** the job starts and the approval is recorded with approver, run, commit, and time.
3. **Given** `production` requires 2 approvals, **When** only 1 reviewer has approved, **Then** the job does not start.
4. **Given** Dana triggered the run and is a configured reviewer, **When** Dana tries to approve it, **Then** the approval is refused and nothing is recorded as an approval.
5. **Given** a reviewer rejects the run, **When** the rejection is recorded, **Then** the job does not start, the run ends as rejected, and the rejection is recorded with rejecter, environment, and commit.
6. **Given** a reviewer who lacks write access to the repository, **When** they try to approve, **Then** the approval is refused.

---

### User Story 3 - Batch-approve pending deployments (Priority: P2)

A release manager opens an environment's page, sees all runs waiting on it with their commit, workflow, and changes since the last successful deployment, and approves several of them at once after a release meeting.

**Why this priority**: A convenience that teams asked for, but the feature works without it through the run page.

**Independent Test**: Create three pending runs for `production`, approve two from the environment page, and confirm each run is approved individually and the third stays pending.

**Acceptance Scenarios**:

1. **Given** three runs waiting on `production`, **When** a reviewer selects two and approves them, **Then** both runs proceed and each records its own approval.
2. **Given** a run waiting on `production` that the reviewer triggered, **When** the reviewer selects it in a batch, **Then** that run is skipped and reported as not approvable by that reviewer.
3. **Given** a run waiting on `production`, **When** a reviewer views it, **Then** they see the commit, the workflow file, and the diff since the last successful deployment to `production`.

---

### User Story 4 - Soak windows and branch restrictions (Priority: P2)

Halvorsen Robotics requires that a `production` deployment wait 10 minutes after its approval gate before it runs, for canary-style soak. Another team restricts `production` to the `main` branch and to release tags matching `v*`.

**Why this priority**: Covers the wait-timer and branch-policy needs of design partners; each is independently valuable but less critical than secret isolation and approvals.

**Independent Test**: Configure a 10-minute wait timer and a branch policy, then run from an allowed branch and from a disallowed branch. Confirm the timer is honored and the disallowed run never reaches the job.

**Acceptance Scenarios**:

1. **Given** `production` has a 10-minute wait timer and no reviewers, **When** a run reaches the environment, **Then** the job starts no earlier than 10 minutes later.
2. **Given** `production` allows only `main` and `v*` tags, **When** a run from branch `feature/x` reaches `production`, **Then** the run fails at that job with a clear reason and no environment secret is injected.
3. **Given** `production` allows `main`, **When** a run from `main` reaches it, **Then** the policy passes.

---

### User Story 5 - Re-run a failed deployment without re-approval (Priority: P2)

A deploy step fails because of a transient network error. Dana re-runs the failed job from the run page. Because the run was already approved for this commit and workflow, the job proceeds without a new approval.

**Why this priority**: Prevents approval fatigue and is needed for the gate to be usable in practice.

**Independent Test**: Approve a run, force the deployment job to fail, re-run it, and confirm it starts without a new approval request.

**Acceptance Scenarios**:

1. **Given** a run was approved for `production` at commit X, **When** its deployment job is re-run at the same commit, **Then** the job starts without requesting approval again.
2. **Given** the same run is re-run after the environment's branch policy has since excluded its branch, **When** the job is about to start, **Then** the branch policy is still enforced and the job does not start.

---

### User Story 6 - External change-management gate (Priority: P3)

Aether Payments has a change-approval service. When a run reaches `production`, Gitea notifies the service with run details and holds the run. The service reports its decision back to Gitea, which then releases or rejects the run.

**Why this priority**: Important for one pilot partner and planned for 1.29, but depends on the approval model in User Stories 2 and 4.

**Independent Test**: Configure a gate URL and a decision callback on `production`, trigger a run, confirm the gate receives the run details, then send an approved decision and confirm the job starts.

**Acceptance Scenarios**:

1. **Given** `production` has an external gate, **When** a run reaches it, **Then** the gate URL receives the run, environment, commit, and actor, and the run waits.
2. **Given** a waiting run, **When** the external system sends an approved decision for that run, **Then** the job starts and the gate result is recorded.
3. **Given** a waiting run, **When** the external system sends a rejected decision, **Then** the job does not start and the gate result is recorded.
4. **Given** a decision request without valid credentials for that run, **When** it arrives, **Then** it is refused and the run state does not change.
5. **Given** a gate URL that points at a host the instance's outbound allow-list does not permit, **When** the run reaches the environment, **Then** the gate request is refused and the run is not released.

---

### User Story 7 - Audit trail for auditors (Priority: P1)

Mina, an auditor, filters the audit log for environment events and can reconstruct, for any production deployment, who triggered it, who approved or rejected it, what commit it ran, and when.

**Why this priority**: Goal G3 exists for her, and "who approved this deploy and when" is the stated audit question. It must ship with the approval feature, not after it.

**Independent Test**: Run a full deployment through an approval gate, then filter the audit log by the environment event family and confirm each step appears with the required fields.

**Acceptance Scenarios**:

1. **Given** a production deployment that required an approval, **When** Mina filters the audit log by environment events for that repository, **Then** she sees entries for deployment start, approval, and deployment completion, each with actor, environment, repository, commit, and time.
2. **Given** an environment's rules are edited, **When** the change is saved, **Then** an audit entry records who changed it and when.
3. **Given** a secret is added to or removed from an environment, **When** the change is saved, **Then** an audit entry records the action without recording the secret's value.
4. **Given** a break-glass action on a held deployment, **When** it is performed, **Then** the audit entry is marked as break-glass with the administrator, the reason, the run, and the skipped gates.

---

### User Story 8 - Instance break-glass during an incident (Priority: P3)

During an incident, an instance administrator forces a held production deployment to proceed because the approver is unreachable. The action is explicit, requires a stated reason, and is fully recorded.

**Why this priority**: Needed for operational resilience but planned for 1.29 and used rarely.

**Independent Test**: Hold a run for approval, perform break-glass as an instance administrator with a reason, and confirm the job starts and the audit entry shows the bypassed gates.

**Acceptance Scenarios**:

1. **Given** a run waiting on approval and a wait timer, **When** an instance administrator performs break-glass with a reason, **Then** the job starts and the remaining gates are cleared.
2. **Given** a repository admin who is not an instance administrator, **When** they try break-glass, **Then** it is refused.
3. **Given** break-glass was used, **When** the deployment history is read, **Then** that deployment is marked as break-glass and is not shown as approved by any reviewer.

---

### Edge Cases

- A run targets an environment that is deleted or renamed while the run is waiting. The run fails at that job with a clear reason; no secrets are injected.
- A required reviewer is removed from the repository or team while a run is waiting. The reviewer no longer counts toward approvals, and the run is re-evaluated against the current eligible reviewers. Approvals already recorded remain in the audit log.
- A team reviewer's team membership changes while the run is waiting. Eligibility is checked when an approval is submitted and when the job would start, not only when the run began waiting.
- A reviewer approves the same run twice. The second approval is a no-op and is not counted twice toward N.
- A run is cancelled while waiting for approval or a timer. The job never starts, no secrets are injected, and the cancellation is recorded.
- A wait timer is still running when the run is re-run or the environment's rules change. The timer applies to the run as it was when it reached the environment; rule edits apply to runs that have not yet reached the environment.
- A fork pull request's workflow declares an environment. The job never receives environment secrets and never proceeds past the gate on its own (see FR-018).
- An external gate never responds. The run stays waiting until a decision arrives or an administrator cancels it. No automatic release happens on timeout.
- Two decisions arrive for the same run (for example, approved from the external system and rejected by a reviewer). The first recorded decision wins; later conflicting decisions are refused and logged.
- An environment with a branch policy is used by a tag-triggered run. Tags are matched by the same rule as branches.

## Requirements *(mandatory)*

### Functional Requirements

**Defining environments**

- **FR-001**: Repository administrators MUST be able to create, edit, and delete environments for a repository, each with a unique name within that repository, an optional URL, secrets, variables, and protection rules.
- **FR-002**: Organization owners MUST be able to define shared environments that every repository in the organization can use. Shared environments are a 1.29 deliverable.
- **FR-003**: Environment secret values MUST be write-only: after saving, they can be replaced or removed but never displayed, matching today's repository secrets.
- **FR-004**: Environment variables MAY be displayed to users who can read the repository.

**Targeting and secret scope**

- **FR-005**: A job declaring an environment name MUST resolve that name within its repository, and then within the owning organization if the repository has no environment with that name. If neither exists, the job MUST fail with a clear reason.
- **FR-006**: Environment secrets and variables MUST be injected into a job only when the job declares that environment and that environment's protection rules have all passed for that run.
- **FR-007**: Environment secrets MUST take precedence over repository and organization secrets of the same name for a job that declares the environment. Repository and organization secrets MUST remain available to jobs that do not declare an environment, as today.
- **FR-008**: Any job in the repository MAY declare any environment in that repository, subject to that environment's protection rules. This is the PRD's model. It is subject to FR-018 and the branch policy in FR-024.

**Required reviewers**

- **FR-009**: An environment MAY require approval from a set of named users and/or teams, with a minimum count N of at least 1 (default 1). N MUST NOT exceed the number of distinct eligible reviewers at the time of evaluation.
- **FR-010**: A run that reaches an environment with required reviewers MUST pause in a waiting-for-approval state and notify the configured reviewers.
- **FR-011**: Only a user with write access to the repository at the time of the decision MAY approve or reject a run. A team reviewer counts only if the user is a current member of that team.
- **FR-012**: The user who triggered the run MUST NOT count toward its approvals and MUST NOT approve or reject it, even if they are a configured reviewer. Separation of duties is the point of G6.
- **FR-013**: A run MUST proceed only when it has at least N distinct eligible approvals. A single rejection by an eligible reviewer ends the run as rejected.
- **FR-014**: Each approval and rejection MUST be recorded against the run with the decider, the decision, the environment, the commit, and the time.
- **FR-015**: A reviewer MUST be able to see, before deciding, the commit, the workflow, and the changes since the last successful deployment to that environment. If no previous successful deployment exists, the changes shown are those in the run's commit.
- **FR-016**: A reviewer MUST be able to approve or reject several waiting runs for the same environment in one action. Each run receives its own recorded decision. Runs the reviewer may not approve are reported and skipped.

**Wait timers, branch policies, and re-runs**

- **FR-017**: An environment MAY require a wait timer of a configured duration (from 0 up to 30 days) that starts when the run reaches the environment and has cleared its reviewer requirement. The job MUST NOT start before the timer elapses.
- **FR-018**: Jobs from fork pull requests MUST NOT receive environment secrets or variables and MUST NOT be able to pass an environment's protection rules on their own. This preserves the existing fork-PR approval model (G6).
- **FR-019**: An environment MAY restrict deployments to branches and tags matching configured names or glob patterns. A run whose ref does not match MUST fail at the environment job with a clear reason and no environment secrets injected.
- **FR-020**: Branch policy MUST be evaluated for every run that reaches the environment, including re-runs.
- **FR-021**: A failed job MUST be re-runnable from the run page. A re-run of a run that was approved for an environment at the same commit and workflow MUST NOT request a new approval, and MUST still be subject to the branch policy and wait timer rules in FR-017 and FR-019.
- **FR-022**: A re-run that changes the commit or the workflow definition MUST be treated as a new deployment and MUST go through approval again.

**External gates (1.29)**

- **FR-023**: An environment MAY declare an external gate consisting of a gate URL and a shared credential for decision callbacks.
- **FR-024**: When a run reaches an environment with an external gate, Gitea MUST send the gate URL a request containing the run, environment, commit, and actor, and MUST hold the run waiting until a decision arrives.
- **FR-025**: The external system MUST be able to release or reject a waiting run by a decision callback that identifies the run and the decision (approved or rejected). Each callback MUST present the credential for that environment; requests without a valid credential MUST be refused without changing the run.
- **FR-026**: The gate URL MUST be subject to the instance's existing outbound host allow-list, the same as webhook and migration traffic. This is a deliberate deviation from the PRD (see Assumptions).
- **FR-027**: An external gate request that fails or is refused MUST NOT release the run. The run stays waiting until a valid decision or an administrator action.

**Break-glass (1.29)**

- **FR-028**: Instance administrators MUST be able to force a waiting deployment to proceed, bypassing its remaining reviewer, timer, and external gate requirements, and MUST supply a reason.
- **FR-029**: Break-glass MUST be restricted to instance administrators. Repository administrators and reviewers MUST NOT be able to use it.
- **FR-030**: A break-glass deployment MUST be recorded as such, with the administrator, reason, and the gates bypassed. It MUST NOT be recorded as an approval by any reviewer. Break-glass does not change the branch policy or fork-PR rules in FR-018 and FR-019.

**Audit and observability**

- **FR-031**: The following events MUST be written to the instance audit log: environment create, update, and delete; secret add and remove (no values); deployment start; approval; rejection; gate request; gate result; break-glass; and deployment completion. Each entry MUST record actor, environment, repository, commit, and time.
- **FR-032**: Audit entries for environment events MUST be filterable by an `actions:environment` action family.
- **FR-033**: Audit entries MUST NOT be editable or deletable through any product interface. Tamper-evidence beyond that (for example, cryptographic chaining) is out of scope for 1.28; see Assumptions.
- **FR-034**: Instance administrators MUST be able to see the time a run spent waiting for approval, a gate, or a timer.

**API and history**

- **FR-035**: Repository users with read access MUST be able to read a repository's environments, their protection rules (not their secret values), pending approvals, and deployment history through the API.
- **FR-036**: Reviewers MUST be able to approve or reject a pending deployment through the API as well as the UI, with the same rules as FR-011 to FR-013.
- **FR-037**: Deployment history MUST show, for each deployment, the commit, environment, approvers or rejecters, timer and gate results, and final result. The full history view is a 1.29 deliverable; a basic history list is in 1.28.

**Rollout**

- **FR-038**: The feature MUST be available only when an instance-level switch for environments is enabled. The switch is off by default in 1.28. With it off, environment definitions and `environment:` declarations MUST be ignored with a clear message in the run log, and no environment secrets are injected.
- **FR-039**: Features are delivered in release order: 1.28 covers FR-001 to FR-022, FR-031 to FR-033, FR-035 to FR-037 (basic), and FR-038. 1.29 covers FR-002, FR-023 to FR-030, and the full history in FR-037. Progressive/canary helpers and richer deployment views are 1.30.

### Key Entities *(include if feature involves data)*

- **Environment**: A named deployment target owned by a repository (or shared by an organization). Has an optional URL, its own secrets and variables, protection rules, and an optional external gate.
- **Protection rules**: The set of required reviewers with their count N, wait timer duration, branch and tag policy, and external gate. Evaluated per run.
- **Deployment**: One run's passage through an environment. Links the run, environment, commit, workflow, triggering actor, and final result.
- **Approval decision**: A recorded approve or reject by one eligible person (or by break-glass) against one deployment, with decider, time, and commit.
- **Gate request and decision**: The external request sent for a deployment and the decision received back, with credential check outcome and time.
- **Audit entry**: An immutable record of an environment event with actor, environment, repository, commit, time, and action.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In a controlled test, 100% of jobs that do not declare an environment, or declare a different one, receive zero values from a given environment's secrets.
- **SC-002**: In a controlled test, 100% of runs targeting an environment with required reviewers are held until the configured number of distinct eligible approvals is recorded; none start earlier.
- **SC-003**: No run triggered by a user can be approved by that same user in any tested path, including the batch approval page and the API.
- **SC-004**: For every production deployment that passed a gate, an auditor can identify the approvers, the commit, the environment, and the time from the audit log alone, within one filtered search.
- **SC-005**: A re-run of an approved deployment at the same commit starts without requesting a new approval in 100% of tested cases.
- **SC-006**: Fork pull request runs in the test suite receive zero environment secret values and cannot pass a protected environment in any tested path.
- **SC-007**: A configured 10-minute wait timer delays the job by at least 10 minutes in every tested case, and a disallowed branch never reaches the job.
- **SC-008**: Repository administrators can set up a protected `production` environment with secrets, one required reviewer, and a branch policy in under 5 minutes, based on usability testing with at least 5 repository administrators.
- **SC-009**: Reviewers can review and approve a pending deployment in under 2 minutes, including the diff since the last successful deployment, in usability testing.
- **SC-010**: Every break-glass use, external gate decision, and approval produces an audit entry with the required fields in 100% of tested cases.

## Assumptions

- **Feature number and location**: Sequential numbering, first feature in the repository, so the spec directory is `specs/001-deployment-environments`.
- **Tracking issue**: The PRD cites go-gitea/gitea#19700 as the tracking issue. That issue is an unrelated, closed issue about running Gitea highly available. The correct tracking issue should be confirmed by the product owner before the spec is published.
- **Current state verified**: The repository has no environment concept today (no environment model or setting found). Actions runs already have a fork-pull-request approval state (`NeedApproval`), which FR-018 keeps. The audit log exists and is extended by this feature.
- **Security deviation 1 - no self-approval (FR-012)**: The PRD says reviewers with write access may approve, without excluding the person who triggered the run. Excluding the triggering user is an informed choice, because otherwise Dana could approve her own production deploys and G6 ("genuine independent review") would fail. Security review (Dilan Abeywardena) should confirm.
- **Security deviation 2 - gate URL is subject to the allow-list (FR-026)**: The PRD exempts gate URLs from the instance outbound host allow-list. Repository administrators could then point gate requests at internal addresses, which is a server-side request forgery path and an escalation under G6. The spec keeps the allow-list. If a partner needs an internal change-management host, the instance administrator adds it to the allow-list.
- **Security deviation 3 - authenticated decision callback (FR-025)**: The PRD's callback takes the run ID and decision as plain parameters. Without a credential, anyone who knows a run ID could release a production deploy. The spec requires a per-environment credential. How that credential is issued and rotated is a 1.29 design detail.
- **Callback address**: The PRD's decision callback path (`/-/deployments/callback?run=...&decision=...`) is kept as an external contract for integrators. Its exact form, and the credential's transport, are left to planning.
- **Open question 1 - secret visibility (resolved)**: Environment secrets are write-only, matching repository secrets (FR-003). Admins cannot view them.
- **Open question 2 - OIDC subject claims (resolved)**: Per-environment OIDC claims are deferred to 1.29 and are not part of this 1.28 scope.
- **Open question 3 - quorum on reviewer removal (resolved)**: Eligibility is re-checked at each decision and when the job would start. A reviewer who has lost write access or team membership no longer counts. Recorded decisions are kept in the audit log but do not count toward N after the person loses eligibility. This means a run can return to waiting. Notifying the run's owner is handled by the existing notification path.
- **Tamper-evidence**: "Tamper-evident" in G3 is read as "not editable or deletable through the product." The existing audit log has no cryptographic chain. Adding one is a separate, larger decision and is out of scope for 1.28.
- **Break-glass scope**: Break-glass is limited to instance administrators, not repository administrators, because it bypasses approvals. It is recorded as break-glass, never as an approval.
- **Re-run scope**: A re-run approval carries over only for the same commit and workflow definition (FR-021 and FR-022). This limits the approval-fatigue fix to the case in the PRD without letting a changed deployment ride an old approval.
- **Wait timer limit**: The 30-day upper bound on wait timers is a reasonable default, not from the PRD.
- **Reviewer notification**: Notifications reuse the existing notification channels for Actions runs. No new channel is introduced.
- **Shared environments and environment ownership**: Organization shared environments are 1.29. Until then, environments belong to one repository.
- **Target users**: Repository administrators, developers with write access, reviewers, fork contributors, instance administrators, and auditors, as described in the PRD personas.
- **Dependencies**: Existing Actions runs, secrets, variables, fork-PR approval, the audit log, and the instance outbound allow-list. The security review scheduled in the PRD must complete before 1.28 feature freeze (22 January 2027).
- **Out of scope**: Deployment orchestration, rollback beyond re-running, a change-management product, and per-environment infrastructure provisioning, as stated in the PRD non-goals.

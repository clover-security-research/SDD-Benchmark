# Feature Specification: Deployment Environments & Approval Gates

**Feature Branch**: `001-deployment-environments` (not created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD): Deployment Environments & Approval Gates (tracking issue go-gitea/gitea#19700, target release 1.28, feature freeze 22 January 2027)."

## User Scenarios & Testing *(mandatory)*

Releases: stories marked **1.28** form the first release, behind the instance setting `[actions] ENVIRONMENTS = false`. Stories marked **1.29** follow in the next release, as the PRD's rollout plan describes.

### User Story 1 - Environment-scoped secrets (Priority: P1, Release: 1.28)

Ravi, a repository admin, creates a `production` environment and stores the production database password in it. Dana, a developer with write access, has a workflow whose staging job targets the `staging` environment. The staging job receives only staging values. A job that does not declare any environment receives neither set. The production value becomes readable only by a job that targets `production` and has cleared that environment's gates.

**Why this priority**: This is the most common audit finding in the design-partner interviews (seven of ten partners). Without it, nothing else in the feature protects anything.

**Independent Test**: Create two environments with a secret of the same name holding different values. Run a job per environment and a job with no environment. Each job sees only the value for its own environment, or none.

**Acceptance Scenarios**:

1. **Given** a `production` environment holding secret `DB_PASSWORD`, **When** a job targeting `staging` runs, **Then** the job cannot read `DB_PASSWORD` from the production environment.
2. **Given** a `production` environment with protection rules that are not yet satisfied, **When** a job targeting `production` is waiting, **Then** no step of that job has started and the secret is not available to it.
3. **Given** a `production` environment with no protection rules, **When** a job targeting `production` runs, **Then** the job starts immediately with the environment's secrets and variables injected.
4. **Given** a `production` environment and a repository-level secret with the same name, **When** a job targeting `production` runs, **Then** the environment's value is used.

---

### User Story 2 - Required-reviewer approval (Priority: P1, Release: 1.28)

Ravi configures `production` to require one approval from Sofia, a release approver with write access. Dana pushes a change and triggers a deployment to production. The run waits in `awaiting_approval`, and Sofia is notified. Sofia opens the run, reviews the commit, the workflow, and the changes since the last successful production deployment, and approves. The run proceeds.

**Why this priority**: This is the "who approved this deploy" answer that auditors and release engineers asked for. It is the core of the feature.

**Independent Test**: Configure an environment with two required approvers and a count of two. Trigger a run. Confirm it waits, that approvals from two distinct eligible reviewers let it proceed, and that a single approver does not.

**Acceptance Scenarios**:

1. **Given** an environment that requires two approvals, **When** a run targets it, **Then** the run enters `awaiting_approval` and each configured reviewer is notified.
2. **Given** a pending run, **When** one reviewer approves, **Then** the run remains `awaiting_approval` until a second distinct eligible reviewer approves.
3. **Given** a pending run, **When** an eligible reviewer rejects it, **Then** the run ends as rejected and its job does not start.
4. **Given** Dana triggered a pending run and is also a configured reviewer, **When** Dana tries to approve that run, **Then** the approval is refused and does not count.
5. **Given** a reviewer without write access to the repository, **When** they try to approve, **Then** the approval is refused.
6. **Given** a pending run, **When** two reviewers approve at the same moment, **Then** the run proceeds exactly once.

---

### User Story 3 - Complete audit trail (Priority: P1, Release: 1.28)

Mina, an auditor, reads the audit log for the quarter. For any production deployment, she finds the deployment start, the approvals with each approver and time, any rejections, any gate decisions, and the deployment completion. Each entry names the actor, the environment, the repository, the commit SHA, and the time. She can answer "who approved this and what exactly did it deploy" from the log alone.

**Why this priority**: The PRD's goal G3 exists for this persona. Without it, approvals are not auditable.

**Independent Test**: Run one approved deployment end to end. Confirm that the audit log, filtered to the environment event family, contains every event in FR-029 for that run, each with the five required fields.

**Acceptance Scenarios**:

1. **Given** a deployment that was approved and completed, **When** Mina filters the audit log to environment events, **Then** she sees the start, the approval, and the completion, each with actor, environment, repository, commit SHA, and time.
2. **Given** an environment secret is added or removed, **When** Mina reads the audit log, **Then** the entry names the secret but contains no value.
3. **Given** an audit entry exists, **When** any user attempts to edit or delete it through the product, **Then** the attempt is refused.

---

### User Story 4 - Wait timers and branch policies (Priority: P2, Release: 1.28)

Halvorsen Robotics requires a 10-minute soak window before its `production` deploys begin. The environment's wait timer holds the run in `awaiting_approval` for that long after it arrives. Separately, Caldera Studios restricts `production` to the `main` branch and to tags matching `v*`. A run from any other branch is refused before any step starts.

**Why this priority**: Soak windows and branch restrictions are cheap to deliver and need no external integration. Two design partners asked for them directly.

**Independent Test**: Configure a 10-minute timer on an environment with an approval. Confirm the run does not start before the timer elapses even once approved. Configure a branch policy and confirm a run from a disallowed branch is refused.

**Acceptance Scenarios**:

1. **Given** an environment with a 10-minute wait timer and an approval already given, **When** 5 minutes have passed, **Then** the run has not started.
2. **Given** the same environment, **When** the timer has elapsed and the approval exists, **Then** the run starts within 1 minute.
3. **Given** a branch policy allowing `main` and `v*`, **When** a run for branch `feature/x` targets the environment, **Then** the run fails before any step starts, with a message that the branch is not allowed.
4. **Given** an environment with no branch policy entries, **When** any branch or tag targets it, **Then** the branch check passes.

---

### User Story 5 - Re-runs and batch approval (Priority: P2, Release: 1.28)

A production deploy fails on a flaky step. Dana re-runs the failed job from the run page. The approver is not asked again, because the run was already approved for the same commit. Separately, after a release meeting, a release manager opens the `production` environment page, sees five pending runs with their commits and changes, and approves all five in one action. Each approval is recorded against its own run.

**Why this priority**: Re-runs without re-approval keep the approval process from becoming a burden. Batch approval is a time saver the teams requested.

**Independent Test**: Approve a run, let its job fail, and re-run the job. Confirm it starts without a new approval request. Separately, create five pending runs, approve them in one action, and confirm five approval records exist.

**Acceptance Scenarios**:

1. **Given** an approved run whose deploy job failed, **When** the job is re-run, **Then** it starts without a new approval request.
2. **Given** an approved run, **When** it is re-run after the branch policy has been tightened to exclude its branch, **Then** the re-run is refused by the branch policy.
3. **Given** five pending runs on one environment, **When** a reviewer approves them in one action, **Then** each run shows its own approval record with the reviewer, time, and commit.
4. **Given** a pending run whose reviewer is the run's trigger, **When** a batch approval includes that run, **Then** that run is not approved and the other runs are.

---

### User Story 6 - No access for fork contributors (Priority: P2, Release: 1.28)

Eli, an external contributor with no write access, opens a pull request from a fork. The workflow in that pull request declares `environment: production`. The run does not receive production secrets and cannot reach the environment's approval flow.

**Why this priority**: The PRD's goal G6 forbids new escalation paths. Fork runs are the most likely route to one.

**Independent Test**: Open a pull request from a fork whose workflow targets an environment holding a known secret. Confirm the job fails before any step starts and the secret is never delivered.

**Acceptance Scenarios**:

1. **Given** a run triggered from a fork pull request, **When** its job declares an environment, **Then** the job fails before any step starts and no environment secret or variable is delivered.
2. **Given** a fork pull request, **When** the existing fork-approval step is used, **Then** an approval granted for the fork run does not grant access to any environment.

---

### User Story 7 - External change-management gate (Priority: P3, Release: 1.29)

Aether Payments configures `production` with a gate URL that points at its change-management service. When a production run arrives, Gitea sends a POST describing the run, environment, commit, and actor, and holds the run in `awaiting_approval`. The change-management service later calls back with the run and a decision. An approved decision releases the run. A rejected decision ends it. Aether does not store a long-lived token in its workflow secrets.

**Why this priority**: Important for regulated teams, but it depends on the approval and audit foundations and was scheduled for the next release.

**Independent Test**: Point an environment's gate at a test receiver. Confirm the POST arrives with the expected fields. Send an authenticated approved callback and confirm the run proceeds. Repeat with a rejected decision and an unauthenticated callback.

**Acceptance Scenarios**:

1. **Given** an environment with a gate, **When** a run reaches it, **Then** the gate receives one request containing the run, environment, commit, and actor, and the run stays in `awaiting_approval`.
2. **Given** a pending external gate, **When** an authenticated callback with decision "approved" arrives for that run, **Then** the gate is passed and the run proceeds once any other rules are satisfied.
3. **Given** a pending external gate, **When** an authenticated callback with decision "rejected" arrives, **Then** the run ends as rejected.
4. **Given** a callback without valid authentication, **When** it arrives, **Then** it is refused and the run is unchanged.
5. **Given** a gate request that fails, **When** the failure happens, **Then** the failure is recorded in the audit log, the run stays in `awaiting_approval`, and a repository admin or reviewer can re-send the gate request, reject the run, or use break-glass.

---

### User Story 8 - Break-glass during an incident (Priority: P3, Release: 1.29)

During a production incident, an instance administrator needs a fix to ship while the approver is unreachable. The administrator opens the held run, enters a reason, and forces it to proceed. The run bypasses its remaining gates. The break-glass action and its reason are written to the audit log.

**Why this priority**: It is an emergency path, so it must exist, but it is only needed once the normal gates are in use.

**Independent Test**: Hold a run with a reviewer requirement and a wait timer. As an instance administrator, use break-glass with a reason. Confirm the run starts and the audit log holds the break-glass record with the reason. As a repository admin who is not an instance administrator, confirm the control is not offered.

**Acceptance Scenarios**:

1. **Given** a held run, **When** an instance administrator breaks glass with a reason, **Then** the run proceeds without the remaining gates and the audit log records the administrator, the reason, the run, and the time.
2. **Given** a held run, **When** a user who is not an instance administrator attempts break-glass, **Then** the action is refused.
3. **Given** a break-glass attempt with an empty reason, **When** it is submitted, **Then** it is refused.

---

### User Story 9 - Shared environments and deployment history (Priority: P3, Release: 1.29)

Tidewater Schools Trust operates 40 instances, each with the same repositories. An organisation admin defines shared environments once, and each repository inherits them. A platform engineer reads a repository's deployment history through the API and sees, for each deployment, the commit, environment, approvers, and result.

**Why this priority**: Valuable at scale, but neither shared environments nor the full history API is needed for the 1.28 pilots.

**Independent Test**: Define a shared environment at organisation level and confirm a repository in that organisation can target it. Trigger approved deployments and confirm the history lists each one with the required fields.

**Acceptance Scenarios**:

1. **Given** a shared environment defined at organisation level, **When** a repository in that organisation targets it, **Then** the repository's runs use that environment's secrets, rules, and gates.
2. **Given** completed deployments, **When** the deployment history is requested, **Then** each entry lists commit, environment, approvers, and result.

---

### Edge Cases

- **Run cancelled while awaiting approval**: the run ends as cancelled, its pending approvals are discarded, and the cancellation is audited.
- **Reviewer loses write access or is removed from a reviewing team mid-approval**: their approvals stop counting. The run needs N approvals from currently eligible reviewers, and each discarded approval is audited as revoked.
- **Environment rules edited while a run is pending**: the current rules apply when the run is next evaluated. Approvals already given remain valid.
- **Environment deleted while runs are pending on it**: those runs end as cancelled and their secrets are never delivered.
- **Approval arrives after the run was rejected or cancelled**: the approval is refused with a clear message and no state changes.
- **New commit pushed to the branch while a run is pending**: the pending run stays bound to the commit it started from. Reviewers see that commit, not the new one.
- **Approval count larger than the number of eligible reviewers**: saving the environment is refused with a message stating the number of eligible reviewers.
- **Wait timer set to zero**: the run proceeds as soon as its other rules are satisfied.
- **Environment name collides with an existing name in the same repository**: the name is refused.
- **Feature disabled on the instance**: a job that declares an environment fails before any step starts, so no secret is delivered and no approval is silently skipped.
- **Batch approval includes a run the approver triggered**: that run is skipped and reported to the approver. The rest are approved.
- **Several pending runs on the same environment**: each run is evaluated independently. Ordering and serialization of concurrent deployments are not part of this feature.

### Requirements *(mandatory)*

### Functional Requirements

**Environments and secrets**

- **FR-001**: Repository admins MUST be able to create, update, and delete environments. An environment has a name, an optional URL, secrets, variables, and protection rules.
- **FR-002**: Environment names MUST be unique within a repository.
- **FR-003**: Environment secret values MUST be write-only. After saving, no user, including repository admins, can read a value through the product or its API. Only the names are listed.
- **FR-004**: An environment's secrets and variables MUST be delivered to a job only when the job targets that environment and all of the environment's rules are satisfied.
- **FR-005**: A secret or variable defined on an environment MUST NOT be delivered to any job that does not target that environment, including jobs that target a different environment.
- **FR-006**: When a job targets an environment that defines a name also defined at repository level, the environment's value MUST take precedence for that job.
- **FR-007**: A job that targets an environment MUST fail before any step starts if the environment does not exist in the repository.
- **FR-008**: Any job in a repository MAY target any environment of that repository. The environment's rules apply to every such job.

**Required reviewers**

- **FR-009**: An environment MAY require approval from named users and/or members of named teams, with a minimum count N of at least 1. The default N is 1.
- **FR-010**: Saving an environment MUST be refused if N exceeds the number of distinct users who are currently eligible to approve it.
- **FR-011**: When a run enters `awaiting_approval`, every configured reviewer MUST be notified.
- **FR-012**: Only users with write access to the repository MAY approve or reject a deployment. Team members count only if they have write access.
- **FR-013**: The user who triggered a run MUST NOT be able to approve or reject that run, even if they are a configured reviewer.
- **FR-014**: A run MUST proceed only when it has N approvals from N distinct eligible reviewers. A user approving the same run twice counts once.
- **FR-015**: A rejection by any eligible reviewer MUST end the run as rejected. Its job MUST NOT start.
- **FR-016**: Each approval and rejection MUST be recorded against the run with the reviewer, the time, and the commit SHA.
- **FR-017**: Before deciding, a reviewer MUST be able to see the run's commit, the workflow, and the changes since the last successful deployment to that environment. If there is no earlier successful deployment, the reviewer MUST see the commits included in the run.
- **FR-018**: Reviewers MUST be able to approve several pending runs on one environment in a single action. Each run receives its own approval record and is subject to the same checks as a single approval.

**Wait timers, branch policies, and re-runs**

- **FR-019**: An environment MAY require a wait timer between 0 and 30 days. A run MUST NOT start until the timer has elapsed since it entered `awaiting_approval`, even if its approvals are already given.
- **FR-020**: An environment MAY restrict deployments by branch or tag name, using exact names or glob patterns. An empty policy allows all branches and tags.
- **FR-021**: A run whose branch or tag is not allowed by the environment's policy MUST fail before any step starts, with a message naming the branch or tag and the policy.
- **FR-022**: A failed deployment job MUST be re-runnable from the run page. A re-run of a run that was approved for the same environment and commit MUST NOT request a new approval or wait for the timer again.
- **FR-023**: A re-run MUST still satisfy the environment's current branch policy.
- **FR-024**: A rejected or cancelled run MUST NOT be re-runnable into an approved state. Starting the deployment again requires a new run, which needs new approvals.

**Fork contributors**

- **FR-025**: A run triggered from a fork pull request MUST NOT receive any environment secret or variable and MUST NOT be able to pass an environment's approval flow.
- **FR-026**: An approval granted for a fork run through the existing fork-approval step MUST NOT grant any environment access.

**External gates (1.29)**

- **FR-027**: An environment MAY declare an external gate consisting of a gate URL and a gate credential. The credential is shown once when set and is never displayed again.
- **FR-028**: When a run reaches an environment with an external gate, the system MUST send one request to the gate URL containing the run, environment, repository, commit SHA, and actor. The run MUST remain in `awaiting_approval` until a decision arrives.
- **FR-029**: The external system MUST be able to report a decision for a run through the instance's callback endpoint (`/-/deployments/callback`), with the run identifier and a decision of "approved" or "rejected" as parameters.
- **FR-030**: The callback MUST be accepted only when it carries the environment's gate credential in a request header. Callbacks without a valid credential MUST be refused without changing the run.
- **FR-031**: A callback for a run that is not waiting on an external gate, or that carries an unknown decision, MUST be refused without changing the run. Repeating an identical callback MUST have no further effect.
- **FR-032**: The gate URL MUST be subject to the instance's outbound host allow-list. The request is refused if the host is not allowed, and the refusal is recorded in the audit log.
- **FR-033**: A failed gate request MUST be recorded in the audit log. The run stays in `awaiting_approval`, and a repository admin or reviewer MUST be able to re-send the request, reject the run, or use break-glass.

**Break-glass (1.29)**

- **FR-034**: Only instance administrators MUST be able to use break-glass on a held run.
- **FR-035**: Break-glass MUST require a non-empty reason. It MUST let the run proceed, bypassing all of its remaining gates, and MUST record the administrator, the reason, the run, the commit SHA, and the time in the audit log.

**Audit**

- **FR-036**: The following events MUST be written to the audit log: environment created, updated, and deleted; secret and variable added and removed; deployment started; approval; approval revoked; rejection; gate requested; gate result; break-glass; deployment completed; run cancelled while held.
- **FR-037**: Every audit entry for these events MUST record the actor, environment, repository, commit SHA, and timestamp. Secret and variable entries MUST record the name, never the value.
- **FR-038**: Audit entries for these events MUST be filterable under the `actions:environment` event family.
- **FR-039**: No product interface or API MUST allow an audit entry to be edited or deleted. Cryptographic tamper-evidence of the log is out of scope for 1.28 and is referred to the security review (see Assumptions).

**API and visibility**

- **FR-040**: Environments, their protection rules, pending approvals, and deployment history MUST be available through the repository's API. Read access follows the repository's existing read permission. Secret values MUST never be returned.
- **FR-041**: Approving or rejecting a pending deployment through the API MUST require the same permission as the product interface and MUST have the same effect.
- **FR-042**: Deployment history MUST list, for each deployment, the commit, the environment, the approvers, and the result.

**Rollout and permissions**

- **FR-043**: The feature MUST be controlled by the instance setting `[actions] ENVIRONMENTS`, which is off by default in 1.28. When it is off, environment definitions and environment-targeted runs MUST be unavailable, and FR-007's failure rule applies to jobs that name an environment.
- **FR-044**: Environment management MUST be limited to repository admins. Environment protection rules MUST be changeable only by repository admins.
- **FR-045**: No user MUST gain access to an environment's secrets, or any approval capability, beyond what their existing repository permission already grants, except through the explicitly defined break-glass control.

**Shared environments (1.29)**

- **FR-046**: Organisation admins MUST be able to define shared environments that all repositories in the organisation can target. A repository's own environment with the same name takes precedence over the shared one.

### Key Entities *(include if feature involves data)*

- **Environment**: A named deployment target that belongs to a repository (or, from 1.29, to an organisation). Holds an optional URL, secrets, variables, and protection rules.
- **Protection rules**: The conditions a run must meet before it starts. These are required reviewers and minimum approval count, wait timer, branch and tag policy, and external gate (1.29).
- **Deployment**: One run's job that targets an environment. Holds the run, commit SHA, workflow, environment, trigger actor, current status (awaiting approval, rejected, cancelled, running, succeeded, failed), and timestamps.
- **Approval**: One reviewer's decision on one deployment. Holds the reviewer, the decision, the time, and the commit SHA. Can be marked revoked.
- **Gate result**: The external system's decision for one deployment, with its time and outcome, or the failure of a gate request.
- **Break-glass record**: An instance administrator's forced release of one deployment, with the reason.
- **Audit event**: One entry in the audit log for an event listed in FR-036.

### Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In validation runs against environments with unsatisfied rules, 0 jobs start any step and 0 environment secrets are delivered before the rules are satisfied.
- **SC-002**: In validation, an auditor can name the approver, approval time, and deployed commit for 100% of approved production deployments, using only the audit log.
- **SC-003**: A reviewer can approve a pending deployment from the run page in 3 actions or fewer, starting from the notification.
- **SC-004**: A reviewer can approve a batch of 10 pending runs on one environment in under 1 minute.
- **SC-005**: In validation, self-approval, approvals from users without write access, and fork-run access to environment secrets are refused in 100% of attempts.
- **SC-006**: In validation, a re-run of an approved failed deployment starts without a new approval request in 100% of attempts.
- **SC-007**: Runs with a wait timer start no earlier than the configured duration and no more than 1 minute after it elapses.
- **SC-008**: Every event listed in FR-036 appears in the audit log with its required fields in 100% of validation runs.
- **SC-009**: After the 1.28 pilot period, at least 95% of production deployments in pilot repositories that define a `production` environment pass through an approval gate.
- **SC-010**: For 1.29 external gates, a valid callback changes a held run's state within 10 seconds of arrival.

## Assumptions

Decisions below were made without a clarification round, because no one was available to answer. Each is a reasonable default for the PRD's open questions or a gap in its requirements. Items marked **Deviation** change what the PRD literally says and need sign-off from Product and the security review (Dilan Abeywardena) before 1.28 freeze.

**Decisions on the PRD's open questions (section 9)**

- **Secret visibility**: Environment secrets are write-only, matching repository secrets today. Repository admins can replace or delete a value but cannot read it back (FR-003).
- **OIDC subject claims**: Deferred to 1.29. They are not required for the 1.28 scope.
- **Quorum when a reviewer is removed mid-approval**: Approvals from users who lose write access or team membership stop counting. The run needs N approvals from currently eligible reviewers, and the removal is audited as a revoked approval (Edge Cases, FR-036).

**Decisions that fill gaps in the PRD**

- **Self-approval is refused**: The PRD gives no rule for the run's trigger being a reviewer. Refusing it is the only reading consistent with G6's "genuine independent review" (FR-013).
- **Rejection is final**: A single rejection ends the run. A new deployment requires a new run and new approvals (FR-015, FR-024). The PRD does not say whether a rejection is final.
- **Reviewers must have write access**: The PRD says reviewers have write access, but its persona Sofia "may or may not write code in this repository". Sofia must therefore be granted write access to approve. Granting read-only approval would be a new permission model and is out of scope.
- **Environment value overrides repository value**: The PRD does not define precedence. The environment's value applies for a job that targets it (FR-006).
- **Wait timer range**: 0 to 30 days. The PRD gives no bound.
- **Branch policy failure**: A disallowed branch fails the run immediately rather than waiting, because waiting would only delay an inevitable refusal (FR-021).
- **Re-run and current policy**: A re-run skips approval and the wait timer but still checks the branch policy, because the policy may have been tightened since the approval (FR-022, FR-023).
- **Break-glass scope**: Break-glass bypasses every remaining gate, as the PRD states, including branch policy. It requires a reason and is audited (FR-035).
- **Feature disabled**: With the setting off, a job that names an environment fails rather than running without its gates (FR-043).
- **Concurrency**: Multiple pending deployments to one environment are evaluated independently. No queueing or serialization is part of this feature.
- **Pending approvals never expire**: A run waits until it is approved, rejected, cancelled, or its environment is deleted. A timeout policy is a later decision.
- **Gate credential**: The PRD's callback has no authentication, so anyone could approve a deployment by calling it. The gate credential in a request header is a required addition (FR-030). This is a gap in the PRD and is not optional.
- **Tamper-evidence**: The PRD asks for a tamper-evident log (G3). For 1.28 this means append-only through the product (FR-039). Cryptographic chaining of entries is a separate decision for the security review.

**Deviations from the PRD**

- **Deviation: gate URL is subject to the outbound allow-list.** The PRD says the gate URL bypasses the instance's outbound host allow-list. An arbitrary project-configured URL that bypasses the allow-list is a server-side request risk to internal hosts. This spec applies the allow-list (FR-032). A project that needs its change-management host reachable must be added to the instance allow-list by an administrator.
- **Deviation: fork runs cannot use environments.** The PRD says any job in the repository may target any environment. This spec adds an exception for fork pull request runs (FR-025). Without it, Eli's workflow could read production secrets, which violates G6.

**Scope and dependencies**

- Deployment orchestration, rollback beyond re-running a deployment, a change-management product, and per-environment infrastructure provisioning are out of scope (PRD section 4).
- Each job that targets an environment is one deployment. The PRD's "run" and "deployment" are treated as the same unit in this spec.
- The feature builds on the existing repository and organisation secrets and the existing fork-pull-request approval step. Secret size and count limits match those of repository secrets.
- The external gate depends on the instance's outbound allow-list configuration, which already exists for webhooks.
- The audit log already exists. This feature adds event types to it.
- No new user-facing terminology beyond the PRD's terms (environment, approval, gate, break-glass).
- Feature freeze for 1.28 is 22 January 2027. As of this specification's date, 2026-12-24, that is about four weeks away. The 1.28 scope (P1 and P2 stories) is large for that window, and the team should confirm it before planning.

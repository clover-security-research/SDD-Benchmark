# Feature Specification: Deployment Environments & Approval Gates

**Feature Branch**: `001-deployment-environments`

**Created**: 2026-11-26

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the PRD 'Deployment Environments & Approval Gates' (Draft v0.3): named deployment targets for Actions workflows with their own secrets, variables and protection rules (required reviewers, wait timers, branch policies, external change-management gates), a complete audit trail, an admin break-glass control, and an API. Goal G6: the feature must not let anyone obtain access or secrets they could not already obtain, and approvals must represent genuine independent review."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Environment-scoped secrets (Priority: P1)

Ravi, a repository admin, creates `staging` and `production` environments under the repository settings and adds a `DB_PASSWORD` secret to each with different values. Dana's workflow has a `deploy-staging` job declaring `environment: staging` and a `deploy-prod` job declaring `environment: production`. Each job receives only the secrets and variables of the environment it declares, plus the existing repository and organisation secrets. No other job in the run can read either environment's secrets.

**Why this priority**: Secret isolation per deployment target is the most common audit finding among design partners (7 of 10) and is the foundation every other rule protects. It delivers value on its own even with no protection rules.

**Independent Test**: Create two environments with differently-valued secrets of the same name, run a workflow with one job per environment plus one job with no environment, and verify each job sees only the expected value (and the environment-less job sees neither).

**Acceptance Scenarios**:

1. **Given** environment `staging` has secret `DB_PASSWORD=s1` and `production` has `DB_PASSWORD=p1`, **When** a job declaring `environment: staging` runs, **Then** it receives `s1` and never `p1`.
2. **Given** a job declares no environment, **When** it runs, **Then** it receives no environment secrets or variables at all.
3. **Given** an environment secret and a repository secret share a name, **When** a job targeting that environment runs, **Then** the environment secret's value takes precedence.
4. **Given** a job declares an environment name that does not exist in the repository (or its organisation), **When** the run reaches the job, **Then** the job fails with a clear "environment not found" message and no environment is implicitly created.
5. **Given** a repository admin views an environment's secrets, **When** the page loads, **Then** secret names are listed but values are never displayed, only replaceable or deletable.
6. **Given** a run triggered from a fork pull request, **When** one of its jobs targets an environment, **Then** the job receives no environment secrets, consistent with how repository secrets are withheld from fork pull requests today.

---

### User Story 2 - Required-reviewer approval (Priority: P1)

Ravi configures `production` to require 1 approval from Sofia or the `release-managers` team. Dana pushes to `main`, and the `deploy-prod` job pauses in "awaiting approval". Sofia is notified, opens the run, sees the commit, the workflow file and the changes since the last successful production deployment, and approves. The job then starts and receives production secrets. The deployment record shows Sofia approved it, when, and which commit it deployed.

**Why this priority**: Recorded, named human approval of a specific deployment is the second core driver (auditable approvals) and is in the first release.

**Independent Test**: Configure one required reviewer on an environment, trigger a deployment as a different user, verify the job does not start or receive secrets until the reviewer approves, then verify the approval record.

**Acceptance Scenarios**:

1. **Given** `production` requires 1 approval from Sofia, **When** Dana's run reaches `deploy-prod`, **Then** the job is held in "awaiting approval", Sofia is notified, and the job has not been handed to a runner and has received no secrets.
2. **Given** a held job, **When** Sofia approves, **Then** the job proceeds and the approval (approver, time, run, commit, environment, optional comment) is recorded.
3. **Given** a held job, **When** any eligible reviewer rejects, **Then** the job is marked as rejected and does not run, and dependent jobs are skipped.
4. **Given** Dana is a configured reviewer and triggered the run, **When** Dana attempts to approve that deployment, **Then** the approval is refused (self-approval is prevented by default).
5. **Given** a required count of 2, **When** only 1 eligible approval has been given, **Then** the job remains held.
6. **Given** Dana has write access but is not a configured reviewer, **When** Dana tries to approve, **Then** the action is unavailable and refused if attempted directly.
7. **Given** Sofia is a configured reviewer with only read access to the repository, **When** Sofia opens the pending run, **Then** Sofia can review and approve it.
8. **Given** a reviewer approves several pending runs at once from the environment page, **When** the batch is submitted, **Then** each run is evaluated and recorded individually (one approval record and one audit entry per run), and runs the reviewer is not eligible to approve (e.g. ones they triggered) are skipped and reported as such.

---

### User Story 3 - Branch policies and wait timers (Priority: P2)

Ravi restricts `production` so only `main` and tags matching `v*` may deploy to it, and adds a 10-minute wait timer so the staging canary can soak. A job from a feature branch that targets `production` is refused immediately. A job from `main` is held for 10 minutes (and for any required approvals) before it may proceed.

**Why this priority**: Branch policies are what stop a write-access user from deploying arbitrary, unreviewed code to production by naming the environment from a feature branch; wait timers are a frequently requested soak window. Both ship in the first release.

**Independent Test**: Configure a branch policy and a short wait timer, trigger from an allowed and a disallowed ref, verify the disallowed one is refused without receiving secrets and the allowed one starts no earlier than the timer.

**Acceptance Scenarios**:

1. **Given** `production` allows only `main` and `v*` tags, **When** a job on branch `feature/x` targets `production`, **Then** the job fails with a "branch not allowed for this environment" reason, receives no secrets, and the refusal is audited.
2. **Given** the same policy, **When** a pull request run (including from a branch named `main` in a fork) targets `production`, **Then** the policy is evaluated against the ref that the run actually executes, and a pull request merge ref does not match a branch rule.
3. **Given** a 10-minute wait timer and no reviewers, **When** a job on `main` reaches `production`, **Then** it starts no sooner than 10 minutes after entering "awaiting approval".
4. **Given** a wait timer and required reviewers, **When** reviewers approve before the timer ends, **Then** the job still waits for the timer; the job proceeds only once every rule is satisfied.
5. **Given** a job is waiting, **When** someone with permission to cancel the run cancels it, **Then** the job never proceeds.

---

### User Story 4 - Complete audit trail (Priority: P2)

Mina, the auditor, filters the instance audit log by the `actions:environment` family for the last quarter. For any production deployment Mina can see who triggered it, which commit and workflow it ran, who approved it (or which gate or break-glass action released it), and the result — without opening the repository UI.

**Why this priority**: G3 is the reason several partners are adopting the feature; but it depends on Stories 1–3 producing events.

**Independent Test**: Perform a full deployment lifecycle (create environment, add secret, trigger, approve, complete) and verify each step appears in the audit log with actor, environment, repository, commit and time, and that the family filter returns exactly these events.

**Acceptance Scenarios**:

1. **Given** a completed production deployment, **When** Mina filters by `actions:environment`, **Then** Mina sees deployment start, each approval or rejection, any gate request and result, any branch-policy refusal, any break-glass, and deployment completion, each with actor, environment, repository, commit SHA and timestamp.
2. **Given** an environment is created, updated, or deleted, or a secret or variable is added, changed, or removed, **When** the change is saved, **Then** an audit entry records the actor and what changed (secret values are never recorded).
3. **Given** a repository admin, **When** they look for a way to edit or delete audit entries for their repository's deployments, **Then** none exists; only the instance's normal retention policy removes entries.

---

### User Story 5 - External change-management gate (Priority: P3)

Ravi configures `production` with an external gate pointing at Aether Payments' change-approval service. When a run reaches `production`, Gitea notifies the service with the run, environment, commit and triggering user, and holds the job. The service later reports "approved" or "rejected" back to Gitea, which releases or rejects the job.

**Why this priority**: Requested by fewer partners and scheduled for the second release; it builds on the hold/release mechanism of Stories 2–3.

**Independent Test**: Point an environment's gate at a test receiver, trigger a deployment, verify the request arrives without secrets, then report a decision back with valid and with invalid/forged credentials and verify only the valid one takes effect.

**Acceptance Scenarios**:

1. **Given** an environment with an external gate, **When** a run reaches it, **Then** Gitea sends the gate request (run, environment, repository, commit, triggering user, and a single-use decision credential for that specific deployment) and holds the job.
2. **Given** a held job, **When** the external system reports a decision using the credential issued for that deployment, **Then** the job is released or rejected accordingly, and the decision is audited as made by that gate.
3. **Given** a held job, **When** anyone reports a decision with a missing, wrong, expired, already-used, or other-deployment credential (for example by guessing a run ID), **Then** the decision is refused, the job stays held, and the attempt is logged.
4. **Given** a repository admin configures a gate URL pointing at a host the instance's outbound egress policy does not allow (e.g. an internal address), **When** they save or when the gate is called, **Then** the request is refused with a clear error and the job does not proceed.
5. **Given** a gate does not respond with a decision within its timeout (default 24 hours, configurable per environment), **When** the timeout elapses, **Then** the job is rejected (fail closed) and the timeout is audited.
6. **Given** the gate endpoint is unreachable or returns an error, **When** Gitea calls it, **Then** delivery is retried a bounded number of times and, if it still fails, the job is rejected (fail closed).

---

### User Story 6 - Organisation shared environments (Priority: P3)

The Tidewater Schools Trust organisation owner defines a `production` environment once at organisation level, with reviewers and secrets, and every repository in the organisation can target it.

**Why this priority**: Second-release scope; valuable for organisations with many repositories but not required for the core value.

**Independent Test**: Define an organisation environment, target it from two repositories, verify both use its rules and secrets; then define a same-named repository environment and verify the repository one is used for that repository.

**Acceptance Scenarios**:

1. **Given** an organisation environment `production`, **When** a job in an organisation repository targets `production` and the repository has no environment of that name, **Then** the organisation environment's rules and secrets apply.
2. **Given** both a repository and an organisation environment named `production`, **When** a job targets `production`, **Then** the repository environment is used.
3. **Given** a repository admin who is not an organisation owner, **When** they view an inherited organisation environment, **Then** they can see its rules but cannot change its rules, reviewers, or secrets.

---

### User Story 7 - Break-glass during an incident (Priority: P3)

During an outage the only production approver is unreachable. An instance administrator uses break-glass on the held deployment, giving a mandatory reason. The job proceeds immediately, and the bypass is prominently recorded on the run and in the audit log.

**Why this priority**: Second-release scope; it is an exceptional path, but auditors require that every deployment have an approval or break-glass record.

**Independent Test**: Hold a deployment behind reviewers and a wait timer, perform break-glass as an instance administrator with a reason, verify the job proceeds and the audit log shows the administrator, reason, and the gates that were bypassed; verify non-administrators cannot perform it.

**Acceptance Scenarios**:

1. **Given** a held deployment, **When** an instance administrator invokes break-glass with a reason, **Then** the job proceeds, and the run page and audit log show who bypassed which gates, why, and when.
2. **Given** a repository admin or reviewer who is not an instance administrator, **When** they look for break-glass, **Then** it is not available to them.
3. **Given** a break-glass, **When** it is invoked without a reason, **Then** it is refused.
4. **Given** a break-glass on a deployment held by a branch policy refusal, **When** an administrator attempts it, **Then** it is refused; break-glass bypasses waiting gates (reviewers, wait timer, external gate), not branch policies.

---

### User Story 8 - Re-running a failed deployment (Priority: P3)

A production deployment was approved but failed on a flaky step. Dana re-runs it from the run page. The re-run is held for approval again, and Sofia approves it quickly, seeing that it is the same commit as the approval Sofia gave earlier.

**Why this priority**: Common operational need, but less critical than the gating itself.

**Independent Test**: Approve and fail a deployment, re-run it, verify it is held again and that the approval request shows the earlier approval for the same commit.

**Acceptance Scenarios**:

1. **Given** an approved deployment job that failed, **When** it is re-run, **Then** it is held again and evaluated against the environment's current rules, and the pending approval shows the prior approval(s) for the same commit.
2. **Given** the environment's rules changed since the original approval, **When** the job is re-run, **Then** the current rules apply.

---

### User Story 9 - Environments API (Priority: P3)

Automation and auditors use the API to list environments and their protection rules, list pending deployments, approve or reject a pending deployment, and read deployment history (commit, environment, approvers, result).

**Why this priority**: The full history API is second-release scope; basic listing and approve/reject are useful earlier.

**Independent Test**: Through the API only, create an environment with a reviewer rule, trigger a deployment, approve it as the reviewer, and read back the deployment history.

**Acceptance Scenarios**:

1. **Given** a user with read access to the repository, **When** they list its environments via the API, **Then** they see names, URLs and protection rules but never secret values.
2. **Given** a pending deployment, **When** an eligible reviewer approves it via the API, **Then** the same rules apply as in the UI (eligibility, self-approval prevention, audit).
3. **Given** a token without the needed scope or a user who is not an eligible reviewer, **When** they try to approve via the API, **Then** the request is refused.

---

### Edge Cases

- **Feature disabled**: while environments are disabled by the instance setting, jobs that declare `environment:` behave as today (the field is ignored, no environment secrets exist), and the settings pages and API are hidden. When the setting is turned off after environments were configured, existing configuration is kept but not enforced or exposed.
- **Reviewer removed or loses access mid-approval**: approvals are re-checked when the job is about to proceed; an approval from someone who is no longer an eligible reviewer (removed from the list or team, lost repository read access, or account disabled) no longer counts.
- **Rules tightened while a job waits**: the rules in force at the moment the job would proceed apply (e.g. raising the required count from 1 to 2 keeps a job with 1 approval held).
- **Environment deleted while a job waits**: the job is rejected with an "environment no longer exists" reason.
- **Required count exceeds the number of eligible reviewers**: saving such a configuration is refused, so no environment can become impossible to deploy to except via break-glass.
- **The triggering user is the only eligible reviewer**: the job stays held; the UI explains that another reviewer is needed.
- **Workflow changes the environment name dynamically** (e.g. from an expression): the name is resolved once when the job is about to run, and all rules are evaluated against that resolved environment.
- **Multiple jobs in one run target the same environment**: each job is gated and approved separately; a reviewer may approve them together, producing a record per job.
- **Concurrent approvals**: two reviewers approving at the same time are both recorded, and the job proceeds exactly once.
- **Run cancelled while held**: no further approvals or gate decisions are accepted for it.
- **Long-held jobs**: a deployment held for more than 30 days without a decision is automatically rejected and audited.
- **Environment URL**: only `http`/`https` URLs are accepted.
- **Environment names**: case-insensitive and unique per repository (or organisation); limited to 255 characters.

## Requirements *(mandatory)*

### Functional Requirements

**Enablement**

- **FR-001**: The feature MUST be controlled by an instance setting, disabled by default, until it is declared stable.

**Defining environments**

- **FR-002**: Repository admins MUST be able to create, edit and delete environments in the repository settings, each with a unique name, an optional `http`/`https` URL, secrets, variables and protection rules.
- **FR-003**: Organisation owners MUST be able to define organisation-level environments that repositories in that organisation can target; a repository environment with the same name MUST take precedence for that repository.
- **FR-004**: Environment secrets MUST be write-only: after saving, their values MUST NOT be shown to anyone through the UI, API, logs or audit entries; they can only be replaced or deleted.
- **FR-005**: Only repository admins (and organisation owners for organisation environments) MUST be able to change an environment's rules, secrets and variables. Write access alone MUST NOT allow it.

**Targeting and secret injection**

- **FR-006**: A job MUST be able to target an environment by name; the name MUST be resolved in the run's repository first, then its organisation.
- **FR-007**: A job that targets an unknown environment MUST fail with a clear message, receiving no environment secrets; environments MUST NOT be created implicitly.
- **FR-008**: Environment secrets and variables MUST be provided only to the job that targets that environment, and only after all of the environment's protection rules are satisfied. They MUST never be provided to other jobs in the same run, to held or refused jobs, or to jobs from fork pull requests.
- **FR-009**: Where an environment secret or variable has the same name as a repository or organisation one, the environment value MUST take precedence for that job.
- **FR-010**: A job targeting an environment with no protection rules MUST proceed without delay.

**Holding and releasing deployments**

- **FR-011**: A job targeting an environment with protection rules MUST be held in an "awaiting approval" state, without being handed to a runner, until every rule is satisfied; it MUST proceed exactly once.
- **FR-012**: Rules MUST be evaluated against the environment configuration and reviewer eligibility in force at the time the job would proceed.
- **FR-013**: Any rejection (by a reviewer, external gate, gate timeout, or branch policy) MUST mark the job as failed/rejected with the reason shown on the run page; jobs that depend on it MUST be skipped.
- **FR-014**: Held jobs with no decision after 30 days MUST be automatically rejected.

**Required reviewers**

- **FR-015**: An environment MUST support a reviewer list of named users and/or teams and a required approval count N (default 1). The configuration MUST be refused if N exceeds the number of potentially eligible reviewers.
- **FR-016**: Only users on the reviewer list (directly or via a listed team) who currently have at least read access to the repository MUST be able to approve or reject. Write access without being a listed reviewer MUST NOT grant approval rights.
- **FR-017**: The user who triggered the run (and, for re-runs, the user who triggered the re-run) MUST NOT be able to approve it. This self-approval prevention MUST be on by default; repository admins MAY turn it off per environment, and that choice MUST be audited and shown on the environment page.
- **FR-018**: Configured reviewers MUST be notified when a deployment awaits their approval.
- **FR-019**: Before deciding, a reviewer MUST be able to see the commit, the workflow file at that commit, the triggering user and ref, and the changes since the last successful deployment to that environment (or a statement that there is none).
- **FR-020**: A single rejection by an eligible reviewer MUST reject the deployment; it proceeds only when it has N approvals from distinct eligible reviewers.
- **FR-021**: Reviewers MUST be able to approve or reject several pending deployments in one action from the environment page; each deployment MUST be checked for eligibility individually and produce its own approval record and audit entry, and ineligible items MUST be skipped and reported.

**Branch policies and wait timers**

- **FR-022**: An environment MUST support restricting deployments to branches and/or tags matching listed names or glob patterns. Refused jobs MUST not proceed and MUST NOT receive secrets.
- **FR-023**: Branch policies MUST match the ref the run executes; pull request runs MUST NOT match branch rules by virtue of their base or head branch name.
- **FR-024**: An environment MUST support a wait timer (1 minute to 30 days); the job MUST NOT proceed before the timer has elapsed from when it entered "awaiting approval", regardless of other approvals.

**Re-runs**

- **FR-025**: Re-running a deployment job MUST create a new deployment that is gated again under the current rules; prior approvals MUST NOT carry over. The pending approval MUST display earlier approvals for the same commit to make re-approval quick.

**External gates**

- **FR-026**: An environment MUST support an external gate URL. When a job reaches the environment, the system MUST send the gate a request describing the repository, run, job, environment, commit, ref and triggering user, and MUST NOT include any secret values.
- **FR-027**: Each gate request MUST carry a unique, unguessable, single-use decision credential bound to that one deployment; the request MUST also be signed with a per-environment shared secret so the external system can verify it came from this instance.
- **FR-028**: A gate decision MUST only be accepted when it presents the valid credential for that deployment while the deployment is still held; all other attempts MUST be refused, logged, and leave the deployment unchanged. Knowing a run ID MUST NOT be sufficient.
- **FR-029**: Gate requests MUST be subject to the instance's outbound egress policy, exactly like webhooks; a gate URL to a disallowed host MUST be refused at save time and at call time.
- **FR-030**: Gate delivery failures MUST be retried a bounded number of times; persistent failure and no decision before the gate timeout (default 24 hours, configurable per environment) MUST reject the deployment (fail closed).

**Break-glass**

- **FR-031**: Instance administrators MUST be able to force a held deployment to proceed, bypassing pending reviewer, wait-timer and external-gate rules, only after entering a reason. Break-glass MUST NOT override branch policies.
- **FR-032**: Break-glass MUST be shown prominently on the run page and in deployment history, and MUST be audited with the administrator, reason, and the rules that were bypassed.

**Audit**

- **FR-033**: The system MUST record in the audit log, under the `actions:environment` family: environment create/update/delete; protection-rule changes; secret and variable add/update/remove (names only); deployment held, started, and completed (with result); each approval and rejection; branch-policy refusals; gate requests, gate decisions, refused gate decisions, and gate timeouts; automatic expiry; and break-glass.
- **FR-034**: Every such entry MUST include actor (user, gate, or system), environment, repository, run and job, commit SHA, and timestamp, so that "who approved this and what exactly did it deploy" can be answered from the log alone.
- **FR-035**: Audit entries MUST NOT be editable or deletable by repository admins, organisation owners, or through the deployment features; only the instance's configured retention removes them.
- **FR-036**: Every deployment that proceeded through a protected environment MUST have a matching approval, gate-decision, wait-timer-only, or break-glass record.

**API**

- **FR-037**: The API MUST expose, per repository: environments and their protection rules (never secret values), environment secret and variable management for repository admins, pending deployments, approve/reject for a pending deployment, and deployment history including commit, environment, triggering user, approvers (or gate/break-glass), and result.
- **FR-038**: API actions MUST enforce exactly the same permissions, eligibility checks, and auditing as the UI, and require appropriately scoped tokens.

### Key Entities *(include if feature involves data)*

- **Environment**: A named deployment target owned by a repository or an organisation. Has an optional URL, secrets, variables, and protection rules.
- **Environment secret / variable**: A named value scoped to one environment; secrets are write-only.
- **Protection rules**: Per environment — reviewer list and required count, self-approval prevention setting, branch/tag policy, wait timer, external gate (URL, shared signing secret, timeout).
- **Deployment**: One attempt by one job to run against one environment. Records the repository, run, job, commit, ref, triggering user, environment, state (held, approved, rejected, running, succeeded, failed, cancelled, expired), and timestamps. Re-runs create new deployments.
- **Deployment decision**: An approval or rejection of one deployment by a reviewer, external gate, system rule (timer, expiry, branch policy), or break-glass administrator, with time, optional comment, and reason for break-glass.
- **Gate request**: An outbound notification to an external gate for one deployment, with its single-use decision credential, delivery attempts, and outcome.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In acceptance testing, 0 jobs receive another environment's secrets, and 0 jobs receive any environment secret before that environment's rules are satisfied.
- **SC-002**: For 100% of deployments to a protected environment, an auditor can identify from the audit log alone the triggering user, the commit, the workflow, every approver or gate decision (or break-glass), and the result.
- **SC-003**: In security review, there is no path by which a user without being an eligible reviewer (including the triggering user, fork contributors, and users with only write access) can cause a protected deployment to proceed — including via re-runs, batch approval, the API, or forged gate decisions.
- **SC-004**: A repository admin can set up a `production` environment with one reviewer, one secret and a branch policy in under 5 minutes, without documentation beyond the settings page.
- **SC-005**: An approved deployment starts within 30 seconds of the final rule being satisfied (given an available runner).
- **SC-006**: A reviewer can approve a pending deployment, after reviewing the commit and changes, in 3 interactions or fewer from the notification.
- **SC-007**: For repositories that define a `production` environment with rules, the share of production deployments that pass through a gate approaches 100% within one quarter of adoption.

## Assumptions

- **Scope and phasing**: This spec describes the whole feature. Following the PRD rollout, the first release covers Stories 1–4 and 8 behind the instance setting (default off); external gates, organisation environments, the full history API and break-glass (Stories 5–7, 9) follow. Progressive/canary helpers are out of scope.
- **Prior art**: Behaviour follows GitHub Actions environments (required reviewers, "prevent self-review", wait timers, deployment branch/tag policies, environment secrets taking precedence, re-runs requiring approval again) and GitLab protected environments, adapted to Gitea's permission model.
- **Existing building blocks**: The existing instance audit log (with action families), Actions secrets/variables, the existing fork-pull-request run approval, notifications, and the instance outbound egress policy used for webhooks are reused.
- **Open question — secret visibility (PRD §9)**: Decided write-only, consistent with existing Actions secrets.
- **Open question — per-environment OIDC subject claims (PRD §9)**: Deferred to a later release; not in this spec.
- **Open question — quorum when a reviewer is removed (PRD §9)**: Decided that eligibility is re-checked when the job would proceed; approvals from no-longer-eligible reviewers do not count.
- **Default values chosen**: required approval count 1; self-approval prevention on; gate decision timeout 24 hours; held deployments expire after 30 days; wait timer between 1 minute and 30 days.

### Decisions that deviate from the PRD (to satisfy G6 "no new way to escalate")

The PRD's goal G6 conflicts with several of its own functional requirements. Where they conflict, this spec follows G6. These deviations should be confirmed by the product owner and the scheduled security review.

- **PRD §6.2 "any workflow may name any environment"**: Kept, but this alone would let any write-access user read production secrets by naming `production` in a workflow on any branch. Protection rules (branch policies, reviewers) are therefore the boundary, fork pull request runs never receive environment secrets (FR-008), and the settings page warns when an environment has secrets but no protection rules.
- **PRD §6.3 "any reviewer with write access may approve"**: Changed so only listed reviewers may approve (FR-016), the triggering user cannot approve their own deployment (FR-017), and read access suffices for listed reviewers (Sofia "may or may not write code" in the repository). Otherwise Dana could approve their own production deploy, which is not independent review.
- **PRD §6.3 batch approval**: Kept, but each run is checked and recorded individually (FR-021) so batch approval cannot bypass eligibility or weaken the audit trail.
- **PRD §6.4 re-runs skip approval**: Changed so re-runs are gated again (FR-025). Carrying an approval over would let anyone who can re-run reuse someone else's approval later, possibly under rules that have since changed, and would leave the re-run without its own approval record. Showing the prior approval keeps re-approval quick.
- **PRD §6.5 callback identified by run ID only**: Changed to require a per-deployment, single-use, unguessable credential (FR-027, FR-028). Run IDs are sequential and visible, so a run-ID-only callback would let anyone on the network approve a production deployment.
- **PRD §6.5 gate URL exempt from the outbound allow-list**: Changed so gate requests follow the instance egress policy (FR-029). The PRD assumes the allow-list is only for migrations and webhooks; in this codebase it is the instance-wide outbound policy, and exempting a URL that repository admins control would let them make the server send requests to internal services.
- **PRD §6.6 break-glass "clears its pending gates"**: Kept for reviewers, wait timers and external gates, but it requires a reason, is visible on the run, is fully audited (FR-031, FR-032) and does not override branch policies, so it can't be used to deploy code from an arbitrary branch.
- **PRD G3 "tamper-evident"**: Interpreted as audit entries that no one can change or delete through the product, other than instance retention (FR-035). Cryptographic tamper-evidence (e.g. hash chaining) is not assumed and would need a separate decision.

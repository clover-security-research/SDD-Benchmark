# Feature Specification: Deployment Environments & Approval Gates

**Feature Branch**: `001-deployment-environments`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Deployment Environments & Approval Gates (Draft v0.3, 14 November 2026, tracking issue https://github.com/go-gitea/gitea/issues/19700). Deployment Environments give an Actions workflow a named target (`staging`, `production`, `eu-prod`) that carries its own secrets and variables and its own protection rules. A job that declares an environment pauses before it runs until the environment's rules are satisfied: required reviewers have approved, a wait timer has elapsed, the branch is allowed, and any external change-management gate has returned OK."

## Overview

Teams that deploy from Actions workflows today keep every environment's secrets in one bucket, approve production deployments by convention, run soak windows by hand, and call their change-management tool from inside the workflow with a long-lived token. None of this leaves a record an auditor can use.

This feature introduces **deployment environments**: named targets, defined by a repository admin (or shared by an organisation), each with its own secrets, variables and protection rules. A job that targets an environment is held until every rule of that environment is satisfied, receives that environment's secrets only afterwards, and leaves a complete audit record of who let it run and what it deployed.

Goals carried over from the PRD:

- **G1** Environment-scoped secrets, released only after the environment's gates have passed.
- **G2** Required-reviewer approval by N named people or team members.
- **G3** A complete, tamper-evident audit trail.
- **G4** Wait timers and branch policies per environment.
- **G5** External approval gates.
- **G6** No new way to escalate: nobody obtains access or secrets they could not already obtain, and approvals represent genuine independent review.

G6 is treated as a constraint on every other requirement. Where a PRD statement, read literally, would contradict G1, G3 or G6, this specification follows the goal and records the decision under [Assumptions](#assumptions).

Personas: **Ravi** (repository admin), **Dana** (developer with write access), **Sofia** (release approver), **Eli** (fork contributor without write access), **Mina** (auditor).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Isolate secrets per environment (Priority: P1)

Ravi creates `staging` and `production` environments in the repository settings and attaches the production database password to `production` only. A job that targets `staging` cannot read it. A job that targets `production` receives it only once the environment's rules are satisfied.

**Why this priority**: Secret isolation is the audit finding raised by seven of ten design partners, and every other story depends on environments existing.

**Independent Test**: Define two environments with a differently valued secret of the same name, run one job against each, and confirm each job sees only its own environment's value and that a job targeting neither sees neither.

**Acceptance Scenarios**:

1. **Given** Ravi is a repository admin, **When** he creates an environment with a name and an optional URL, **Then** it appears in the repository's environment list and can be given secrets, variables and protection rules.
2. **Given** `production` has a secret `DB_PASSWORD` and has no protection rules, **When** a job declaring `environment: production` runs from a branch of the repository, **Then** the job receives `DB_PASSWORD`.
3. **Given** the same setup, **When** a job that declares `environment: staging` or no environment runs, **Then** `DB_PASSWORD` from `production` is not available to it by any means.
4. **Given** `production` has protection rules that are not yet satisfied, **When** the job is held, **Then** no secret or variable of `production` has been made available to it.
5. **Given** a secret named `API_KEY` exists on the repository and on `production`, **When** a job targets `production`, **Then** it receives the environment's value.
6. **Given** a user with write but not admin access, **When** they try to create, change or delete an environment, its rules, secrets or variables, **Then** the action is refused.
7. **Given** a secret was saved on an environment, **When** anyone views the environment afterwards, **Then** the secret's name is shown and its value is never shown again.
8. **Given** a job names an environment that is not defined, **When** the run reaches the job, **Then** the job fails with a message naming the missing environment and no environment is created.
9. **Given** a workflow run that executes a fork's version of the workflow for a pull request, **When** one of its jobs declares an environment, **Then** the job does not receive that environment's secrets or variables and is not treated as a deployment to it.

---

### User Story 2 - Require independent approval before deploying (Priority: P1)

Ravi names Sofia and the `release-managers` team as required reviewers of `production`, with a minimum of one approval. Dana triggers a deployment. The job is held, Sofia is notified, reviews what is about to be deployed, and approves. Only then does the job run.

**Why this priority**: A recorded approval by a named person is the second core promise of the feature and the answer to "who approved this deploy and when".

**Independent Test**: Configure one required reviewer, trigger a deployment as another user, and verify the job stays held until the reviewer approves, fails when the reviewer rejects, and cannot be released by anyone else.

**Acceptance Scenarios**:

1. **Given** `production` requires 1 approval from Sofia, **When** Dana's run reaches a job targeting `production`, **Then** the job is held in `awaiting_approval`, Sofia is notified, and other jobs of the run that do not depend on it are unaffected.
2. **Given** a held deployment, **When** Sofia opens it, **Then** she sees the commit, the branch or tag, who triggered it, the workflow, and the changes since the last successful deployment to that environment.
3. **Given** a held deployment, **When** Sofia approves it, **Then** the approval is recorded with her identity, the time and the commit, and the job proceeds once all other rules are also satisfied.
4. **Given** a held deployment, **When** an eligible reviewer rejects it, **Then** the job fails, does not receive the environment's secrets, and the rejection is recorded.
5. **Given** Dana is herself a required reviewer of `production`, **When** she tries to approve a deployment she triggered, **Then** her approval is refused and does not count.
6. **Given** a user who has write access but is not a required reviewer of `production`, **When** they try to approve or reject, **Then** the attempt is refused.
7. **Given** `production` requires 2 approvals, **When** one reviewer approves twice or is a member of two listed teams, **Then** it counts as one approval and the job remains held.
8. **Given** a run with one job targeting `staging` and another targeting `production`, **When** the `staging` deployment is approved, **Then** the `production` deployment is still held.
9. **Given** several deployments are pending for `production`, **When** Sofia selects several on the environment's page and approves them together, **Then** each is checked and recorded individually, and those she is not allowed to approve (for example ones she triggered) remain held with the reason shown.
10. **Given** a job is running inside a workflow, **When** it uses the workflow's own automatically issued credential to approve a deployment or change an environment, **Then** the attempt is refused.

---

### User Story 3 - Answer "who approved this and what did it deploy" from the audit log (Priority: P1)

Mina opens the audit log, filters to environment events, and for any production deployment in the quarter finds who triggered it, which commit it deployed, who approved or rejected it, what each gate decided, and how it ended.

**Why this priority**: G3 exists for the auditor. Without it the approvals in Story 2 cannot be evidenced.

**Independent Test**: Perform one of each environment action and confirm each produces exactly one audit entry with actor, environment, repository, commit and time, findable with the environment filter, without consulting any other screen.

**Acceptance Scenarios**:

1. **Given** a deployment that was approved and completed, **When** Mina filters the audit log by the `actions:environment` family, **Then** she finds entries for deployment start, each approval, each gate decision and completion, each with actor, environment, repository, commit and timestamp.
2. **Given** an environment secret was added or removed, **When** Mina views the entry, **Then** it names the secret and the actor and never contains the secret's value.
3. **Given** an approval attempt, external-gate decision or break-glass request that was refused, **When** Mina reviews the log, **Then** the refused attempt is recorded with the actor and reason.
4. **Given** an environment was deleted, **When** Mina reviews an earlier deployment to it, **Then** its audit entries and deployment history are still available.
5. **Given** a repository admin or organisation owner, **When** they look for a way to edit or delete environment audit entries, **Then** none exists.

---

### User Story 4 - Restrict branches and add a soak window (Priority: P2)

Ravi restricts `production` to `main` and `release/*` and adds a 10-minute wait timer. A deployment from a feature branch is refused outright. A deployment from `main` is held for 10 minutes and then proceeds if every other rule is satisfied.

**Why this priority**: Completes the 1.28 protection rules. Valuable on its own, but environments with reviewers already deliver the core value.

**Independent Test**: Configure a branch pattern and a timer with no reviewers, trigger deployments from an allowed and a disallowed branch, and verify the refusal and the delay.

**Acceptance Scenarios**:

1. **Given** `production` allows only `main` and `release/*`, **When** a job from `feature/x` targets it, **Then** the job fails immediately, reviewers are not asked, and no environment secret is released.
2. **Given** the same policy, **When** a job from `release/1.28` targets it, **Then** the branch rule is satisfied.
3. **Given** `production` has a 10-minute wait timer and no other rules, **When** a job targets it, **Then** the job is held and starts no earlier than 10 minutes after it was held.
4. **Given** a timer and required reviewers, **When** reviewers approve before the timer elapses, **Then** the job remains held until the timer elapses; and when the timer elapses first, the job remains held until approved.
5. **Given** a held deployment, **When** the run is cancelled, **Then** the deployment ends as cancelled and no environment secret is released.

---

### User Story 5 - Re-run a failed deployment without waking the approver (Priority: P2)

Dana's approved production deployment fails on a flaky step. She re-runs the failed job and it proceeds without a second approval, because exactly the same thing that was approved is being deployed. Re-running an older deployment to roll back is a new decision and asks for approval again.

**Why this priority**: Requested by design partners to limit approval fatigue, but it must not turn one approval into a standing permission.

**Independent Test**: Approve a deployment whose job fails, re-run it and observe it proceeds; then change the environment's rules, or wait past the reuse period, or re-run a deployment that succeeded, and observe approval is requested again.

**Acceptance Scenarios**:

1. **Given** an approved deployment whose job failed, **When** the failed job is re-run within the reuse period, **Then** it proceeds without new approval and the audit entry for the re-run references the original approvals.
2. **Given** an approved deployment that succeeded, **When** it is re-run, **Then** it is held for approval again.
3. **Given** an approved deployment whose job failed, **When** the environment's protection rules were changed after the approval, or the reuse period has passed, or an approver is no longer an eligible reviewer, **Then** a re-run is held for approval again.
4. **Given** a deployment that was rejected or released by break-glass, **When** it is re-run, **Then** it is held and evaluated from the start.
5. **Given** any re-run, **When** it reaches the environment, **Then** the branch policy is evaluated again.

---

### User Story 6 - Let the change-management system decide (Priority: P3)

Ravi configures an external gate on `production`. When a deployment reaches the environment, Gitea notifies the organisation's change-approval service and holds the job. The service later reports its decision and the job is released or rejected accordingly.

**Why this priority**: Planned for 1.29. Needed by one pilot partner and carries the most integration risk.

**Independent Test**: Configure a gate pointing at a test receiver, trigger a deployment, confirm the request arrives with the expected content, report a decision with and without the credential issued for that request, and confirm only the authenticated decision takes effect.

**Acceptance Scenarios**:

1. **Given** `production` has an external gate, **When** a deployment reaches it, **Then** Gitea sends one request to the gate address identifying the run, environment, commit and triggering actor, and holds the job in `awaiting_approval`.
2. **Given** a held deployment waiting for the gate, **When** the external system reports `approved` using the credential issued for that deployment's gate request, **Then** the gate is satisfied and the job proceeds once all other rules are satisfied.
3. **Given** the same deployment, **When** the external system reports `rejected` with that credential, **Then** the job fails.
4. **Given** a held deployment, **When** anyone reports a decision knowing only the run identifier, or using a credential issued for another deployment, or reusing a credential that was already used, **Then** the decision is refused, the job stays held, and the refused attempt is audited.
5. **Given** a signed-in user, **When** they follow a link or load a page crafted to report a decision, **Then** no decision is recorded.
6. **Given** a gate address that the instance's outbound request policy does not permit (for example an internal or loopback address not allowed by the instance administrator), **When** Ravi saves it or a deployment reaches it, **Then** it is refused and no request is sent.
7. **Given** the external system is unreachable or never answers, **When** the gate's waiting period ends, **Then** the deployment fails; it is never released by default.

---

### User Story 7 - Share environments across an organisation (Priority: P3)

An organisation owner defines a `production` environment with reviewers and secrets once. Every repository in the organisation can target it, and no repository can weaken it.

**Why this priority**: Planned for 1.29. A convenience for larger installations that does not change the core model.

**Independent Test**: Define an organisation environment with a secret and a reviewer rule, target it from a repository in the organisation, and confirm the rule is enforced and that a repository admin cannot alter it or obtain its secrets another way.

**Acceptance Scenarios**:

1. **Given** an organisation environment `production`, **When** a job in one of the organisation's repositories targets `production` and the repository has no environment of that name, **Then** the organisation environment's rules apply and its secrets are released once they are satisfied.
2. **Given** the same environment, **When** a repository admin who is not an organisation owner views it, **Then** they can see it is inherited and cannot change its rules, secrets or variables.
3. **Given** a repository defines its own `production` alongside the organisation's, **When** a job targets `production`, **Then** the repository's environment is used and no secret or variable of the organisation's environment is released.

---

### User Story 8 - Break glass during an incident (Priority: P3)

During an incident the only approver is unreachable. An instance administrator forces the held deployment to proceed, states why, and the action is prominently recorded and announced.

**Why this priority**: Planned for 1.29. Rare, but must exist before teams make gates mandatory.

**Independent Test**: Hold a deployment, force it as an instance administrator with a reason, and verify it proceeds, is recorded as break-glass rather than as an approval, and that non-administrators cannot do it.

**Acceptance Scenarios**:

1. **Given** a held deployment, **When** an instance administrator forces it and provides a reason, **Then** that deployment's pending gates are cleared, the job proceeds, and the audit log records a break-glass event with the administrator, reason, environment, commit and the gates that were bypassed.
2. **Given** a run with held deployments to two environments, **When** an administrator forces one, **Then** the other remains held.
3. **Given** a repository admin, organisation owner or required reviewer who is not an instance administrator, **When** they attempt to force a deployment, **Then** the attempt is refused and audited.
4. **Given** a break-glass was used, **When** it completes, **Then** the environment's reviewers and the repository's admins are notified, and deployment history shows the deployment as released by break-glass with no approvers invented.
5. **Given** no reason is provided, **When** an administrator attempts break-glass, **Then** it is refused.

---

### User Story 9 - Automate environments and approvals through the API (Priority: P3)

A platform team manages environments, lists pending approvals, approves or rejects deployments and reads deployment history programmatically, under exactly the same rules as in the web interface.

**Why this priority**: Management endpoints accompany each capability as it ships; the full deployment-history API is planned for 1.29.

**Independent Test**: Perform each environment operation through the API with credentials of an admin, a reviewer, a writer and a reader, and confirm the outcomes match the web interface for the same person.

**Acceptance Scenarios**:

1. **Given** a credential belonging to a repository admin, **When** it is used to create, update, list or delete environments and their rules, **Then** the operations succeed, and a secret value is never returned by any operation.
2. **Given** a credential belonging to an eligible reviewer, **When** it is used to approve or reject a specific pending deployment, **Then** the decision is recorded exactly as from the web interface, including refusal of self-approval.
3. **Given** a credential whose owner could not perform an action in the web interface, or a credential limited to reading, **When** it is used to attempt that action, **Then** it is refused.
4. **Given** a user who can read the repository's Actions, **When** they request deployment history, **Then** each deployment lists commit, environment, triggering actor, approvers or break-glass actor, gate decisions and result; and a user without that access gets nothing.

---

### Edge Cases

- **Environment without protection rules**: its secrets are available to any job that anyone with write access can run in the repository. This is by design (PRD 6.2); the settings page states it plainly next to an unprotected environment that holds secrets.
- **Environment name given by an expression**: the name is resolved when the run reaches the job, and the result is treated exactly like a literal name.
- **Names differing only by letter case** refer to the same environment.
- **Reviewer removed mid-approval** (user removed from the rule, from the team, or loses write access): their earlier approval no longer counts; the deployment stays held until the required number of approvals from currently eligible reviewers is reached.
- **Required count exceeds the number of eligible reviewers**: saving the rule is refused. If it later becomes true (people leave), deployments stay held and the environment page flags it.
- **Only eligible reviewer is the person who triggered the run**: the deployment stays held until it expires or someone else becomes eligible; it is never auto-approved.
- **Protection rules changed while a deployment is held**: the rules in force at the moment of release are the ones that must be satisfied.
- **Environment deleted while deployments are held**: those deployments fail; nothing is released.
- **Secret changed while a deployment is held**: the job receives the value in force when it starts.
- **Nobody decides**: a held deployment expires and fails after the maximum holding period.
- **Run cancelled or superseded while held**: the deployment ends as cancelled.
- **Decision arrives twice or after the outcome**: the first valid decision stands; later ones are refused and audited.
- **Gate request cannot be delivered**: delivery is retried for a limited time; the deployment stays held and fails at the end of the gate's waiting period.
- **Feature switched off after use**: no environment secret or variable is released while it is off; definitions, history and audit entries are kept.

## Requirements *(mandatory)*

### Functional Requirements

#### Availability

- **FR-001**: The feature MUST be controlled by an instance-wide switch that is off by default. While off, no environment settings, pages or API are offered, workflows behave as they do today, and no environment secret or variable is released to any job.

#### Defining environments

- **FR-002**: Repository admins MUST be able to create, edit and delete environments in the repository's settings. An environment has a name unique within the repository (compared without regard to letter case), an optional URL, secrets, variables and protection rules.
- **FR-003**: Only repository admins MUST be able to change a repository environment, its protection rules, secrets or variables. Only organisation owners MUST be able to change an organisation environment.
- **FR-004**: Environment secret values MUST be write-only: after saving, no person and no interface can read the value back; only the name and the time of last change are shown.
- **FR-005**: Organisation owners MUST be able to define environments that every repository in the organisation can target. A repository MUST NOT be able to alter an inherited environment's rules, secrets or variables.
- **FR-006**: Deleting an environment MUST remove its secrets and variables and fail its held deployments, and MUST keep its deployment history and audit entries.
- **FR-007**: The settings page MUST clearly indicate when an environment that holds secrets has no protection rules.

#### Targeting an environment

- **FR-008**: A workflow job MUST be able to target one environment by name. Any workflow in the repository may name any environment available to the repository.
- **FR-009**: The system MUST resolve the name first among the repository's environments, then among its organisation's. If none matches, the job MUST fail with a clear message; environments are never created implicitly.
- **FR-010**: If the resolved environment has no protection rules, the job proceeds. Otherwise that job MUST be held in `awaiting_approval` until every configured rule is satisfied.
- **FR-011**: Holding, approval, rejection and release MUST apply to one **deployment**: one job's targeting of one environment for one commit within one run. A decision about one deployment MUST never satisfy a rule for another deployment, including another in the same run.
- **FR-012**: A job in a run that is denied repository secrets today because it runs a fork's version of the workflow for a pull request MUST NOT receive any environment's secrets or variables and MUST NOT be recorded as a deployment to it.

#### Secrets and variables

- **FR-013**: A secret or variable attached to an environment MUST be made available only to a job that targets that environment, and only after all protection rules of that same environment have been satisfied for that deployment (or bypassed by break-glass under FR-041).
- **FR-014**: A secret or variable MUST only ever be released through the environment it is attached to. An environment of the same name defined elsewhere (repository versus organisation) MUST NOT release it.
- **FR-015**: When names collide, the environment's value MUST take precedence over the repository's, which takes precedence over the organisation's.
- **FR-016**: Environment secret values MUST be masked in job output in the same way as other Actions secrets.

#### Required reviewers

- **FR-017**: An environment MAY require approval from a set of reviewers, given as named users and/or teams, with a minimum number of approvals N (default 1, at least 1). Saving MUST be refused when N exceeds the number of distinct eligible reviewers.
- **FR-018**: A person is an **eligible reviewer** of a deployment only if, at the moment of deciding, they are a named reviewer or a member of a named team of that environment, they have write access to the repository, and they are not the person who triggered the run.
- **FR-019**: Only eligible reviewers MUST be able to approve or reject a deployment. Write access alone, repository administration alone, or instance administration alone (outside break-glass) MUST NOT be sufficient.
- **FR-020**: A deployment satisfies the reviewer rule when it has approvals from N distinct people who are eligible reviewers at the moment of release. Each person counts once.
- **FR-021**: A single rejection by an eligible reviewer MUST fail the deployment.
- **FR-022**: Before deciding, a reviewer MUST be shown the commit, the branch or tag, the triggering actor, the workflow, and the changes since the last successful deployment to that environment (or a statement that there is none).
- **FR-023**: Every approval and rejection MUST be recorded against the deployment with the reviewer's identity, the time, and the commit.
- **FR-024**: When a deployment is held for review, the environment's reviewers MUST be notified, excluding the person who triggered it.
- **FR-025**: Reviewers MUST be able to decide several pending deployments in one action from the environment's page. Each deployment MUST be authorised, decided and audited individually, and deployments the reviewer is not eligible for MUST be left held and reported.
- **FR-026**: Credentials that a workflow run receives automatically MUST NOT be able to approve, reject or force deployments, report external-gate decisions, or change environments.

#### Wait timer and branch policy

- **FR-027**: An environment MAY define a wait timer. A deployment MUST NOT start before that duration has elapsed since it was held, regardless of other rules being satisfied earlier.
- **FR-028**: An environment MAY restrict which branches and tags can deploy to it, by exact name or glob pattern. A deployment from any other source (including a pull request reference) MUST fail immediately, without asking reviewers, starting a timer or calling an external gate.
- **FR-029**: A held deployment MUST expire and fail when it is not released within the maximum holding period.

#### Re-runs

- **FR-030**: A re-run of a **failed** deployment job MUST proceed without new approval only if all of the following hold: the deployment was released by reviewer approval (and, where configured, an external-gate approval); it is for the same run, job, environment and commit; the environment's protection rules have not changed since the approval; the approvers are still eligible reviewers; and the approval is no older than the reuse period.
- **FR-031**: Every other re-run that targets a protected environment, including a re-run of a deployment that succeeded, was rejected, expired, or was released by break-glass, MUST be held and evaluated from the start.
- **FR-032**: The branch policy MUST be evaluated on every re-run. A re-run that reuses an approval MUST be audited with a reference to the approvals it relies on.

#### External gates

- **FR-033**: An environment MAY declare one external gate with a gate address. When a deployment reaches the environment and its branch policy is satisfied, the system MUST send a request to the gate address identifying the run, deployment, environment, repository, commit and triggering actor, and hold the deployment.
- **FR-034**: Gate requests MUST be subject to the same outbound request restrictions the instance applies to other user-configured outbound calls. Addresses the instance does not permit MUST be refused both when saved and when called. Instance administrators control which hosts are permitted.
- **FR-035**: Gate requests MUST NOT contain any secret or variable values, and MUST let the receiver verify that the request came from this instance and was not altered.
- **FR-036**: People who configure a gate MUST see only whether delivery succeeded; the remote system's response content MUST NOT be shown to them.
- **FR-037**: Each gate request MUST carry a credential that is unguessable, valid for that single deployment's gate only, usable once, and that expires with the gate's waiting period. A decision MUST be accepted only when presented with that credential. Knowing the run identifier MUST NOT be sufficient.
- **FR-038**: The decision endpoint MUST NOT record a decision as a result of a signed-in user's browser merely following a link or loading a page, and the credential MUST NOT need to be placed where it would be routinely recorded in access logs.
- **FR-039**: A decision of `approved` satisfies the gate; `rejected` fails the deployment. The first valid decision is final. Missing, late, repeated or invalid decisions MUST never release a deployment; a gate with no decision by the end of its waiting period fails the deployment.

#### Break-glass

- **FR-040**: Instance administrators, and nobody else, MUST be able to force a specific held deployment to proceed immediately, and MUST provide a reason to do so.
- **FR-041**: Break-glass MUST clear the pending gates of that deployment only, release its environment's secrets to that job, and leave other held deployments untouched.
- **FR-042**: Break-glass MUST be recorded as its own kind of event, never as an approval, naming the administrator, the reason and the gates bypassed, and MUST notify the environment's reviewers and the repository's admins.

#### Audit

- **FR-043**: The following MUST each produce an audit entry: environment created, updated (including each protection-rule change) and deleted; secret and variable added, changed and removed; deployment started (held or proceeding); approval; rejection; approval reuse on re-run; branch-policy refusal; wait timer elapsed; gate request sent; gate result; break-glass; expiry; cancellation; and deployment completion with its result.
- **FR-044**: Refused attempts to approve, reject, report a gate decision or break glass MUST produce an audit entry naming the actor (or the unauthenticated origin) and the reason.
- **FR-045**: Each entry MUST record actor, environment, repository, commit (where one applies), and timestamp, and MUST be filterable by the `actions:environment` family. Entries for a deployment MUST be linkable to each other so that one deployment's whole story can be read from the log alone.
- **FR-046**: Audit entries MUST NOT contain secret values or gate credentials.
- **FR-047**: Environment audit entries MUST be written by the system only. No repository admin, organisation owner, reviewer or API credential can alter or delete them, and they MUST survive deletion of the environment. Any removal by instance-level retention MUST itself be detectable.
- **FR-048**: An action that changes what may be deployed or who may approve it MUST NOT take effect if its audit entry cannot be written.

#### API

- **FR-049**: Environments, protection rules, pending deployments and deployment history MUST be available under the repository's `environments` API resource. Approving and rejecting MUST be an action on a specific pending deployment of a run.
- **FR-050**: Every API operation MUST apply the same permission and eligibility rules as the corresponding web action, MUST respect the limits of the credential used, and MUST be audited identically.
- **FR-051**: Deployment history MUST include, for each deployment: commit, environment, triggering actor, approvers (or break-glass actor and reason), gate decisions and result. It MUST be readable by those who can read the repository's Actions and by nobody else, and MUST never include secret values.

### Key Entities

- **Environment**: A named deployment target owned by a repository or an organisation. Has a name, optional URL, secrets, variables and protection rules.
- **Environment secret / variable**: A named value attached to exactly one environment. Secrets are write-only.
- **Protection rule**: A condition a deployment must satisfy: required reviewers with a minimum count, a wait timer, a branch/tag policy, or an external gate.
- **Deployment**: One job's targeting of one environment for one commit within one run. Has a state (awaiting approval, proceeding, succeeded, failed, rejected, expired, cancelled), the triggering actor, and how it was released (no rules, rules satisfied, approval reused, break-glass).
- **Review decision**: An approval or rejection by one person for one deployment, with time and commit.
- **Gate request**: One call to an external system for one deployment, with its single-use credential, delivery status, and eventual decision.
- **Break-glass record**: An instance administrator's forced release of one deployment, with reason and the gates bypassed.
- **Audit entry**: An unalterable record of one environment event with actor, environment, repository, commit and time.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In testing across all trigger types and all job configurations, a secret attached to an environment is observable by a job in 0 cases other than a job targeting that environment whose rules were satisfied or bypassed by break-glass.
- **SC-002**: 100% of deployments to an environment with protection rules have a matching approval, approval-reuse or break-glass record in the audit log.
- **SC-003**: For any deployment in the past quarter, an auditor can state who triggered it, who approved it, which commit it deployed and how it ended, using the audit log alone, in under 2 minutes.
- **SC-004**: 0 deployments are released by a person who triggered them, by a person who was not an eligible reviewer, or by a decision made for a different deployment.
- **SC-005**: 0 external-gate decisions are accepted without the credential issued for that deployment.
- **SC-006**: A repository admin can create an environment with a secret, one reviewer, a branch restriction and a wait timer in under 3 minutes without reading documentation.
- **SC-007**: A reviewer can go from notification to a recorded decision in under 1 minute, and can clear 10 pending deployments in under 2 minutes.
- **SC-008**: For repositories that define `production`, the share of production deployments that pass through at least one gate approaches 100%.
- **SC-009**: Median time a deployment spends awaiting approval is measurable per environment, so approval fatigue can be watched.
- **SC-010**: With the feature switched off, existing workflows behave exactly as before.

## Assumptions

### Decisions where the PRD was ambiguous or in conflict with its own goals

- **Approvals are per deployment, not per run** (PRD 6.3 "recorded against the run"). A run can contain jobs for several environments; a run-wide approval would let an approval for `staging` release `production`. Follows G2 and G6.
- **Who may approve** (PRD 6.3 "any reviewer with write access"): read as "a configured reviewer who also has write access", never "anyone with write access". Follows G2.
- **Self-approval is always refused** (G6 "genuine independent review"). The exclusion covers the person who triggered the run; it does not extend to commit authors, which would deadlock small teams. Unlike GitHub, where preventing self-review is optional, it is not configurable here.
- **Approval reuse on re-run is bounded** (PRD 6.4). The PRD's intent, not waking the approver for a flaky step, is met for re-runs of a failed job. Reuse is limited to 24 hours, to unchanged rules and still-eligible approvers, and excludes re-runs of successful deployments, so that one approval is not a standing permission to redeploy old code.
- **The external-gate callback is authenticated** (PRD 6.5 identifies the deployment by run ID only). A run ID is guessable, so a decision is accepted only with a single-use credential issued in the gate request. The callback path named in the PRD may be kept; the way the credential is carried is a planning decision within FR-037 and FR-038.
- **The gate address is subject to the instance's outbound restrictions** (PRD 6.5 says it is exempt). An exempt address would let a repository admin make the server call internal systems they cannot reach themselves, contradicting G6. This is a deliberate departure from the PRD; instance administrators can permit their change-management host. **Needs confirmation from Product and the scheduled security review.**
- **Break-glass acts on one deployment and requires a reason** (PRD 6.6 "acts on the run directly"). Follows G3 and the PRD's own audit-completeness metric.
- **Undefined environment names fail the job** rather than creating the environment as GitHub does, so a typo or a fork cannot produce an unprotected environment and only admins define environments (PRD 6.1).
- **Fork pull requests cannot deploy to environments**, consistent with how they are already denied repository secrets. Pull request runs that use the base repository's version of the workflow, which receive repository secrets today, are treated like any other run and are subject to the environment's rules; their pull request reference never matches a branch policy.
- **A repository environment shadows an organisation environment of the same name but never receives its secrets** (PRD 6.2 "within the repository (or its organisation)").

### PRD open questions, resolved

- **Secret visibility**: write-only, as existing Actions secrets are.
- **Per-environment identity-token subject claims**: out of scope for this specification; revisit after 1.28.
- **Quorum when a reviewer is removed mid-approval**: quorum is evaluated against reviewers eligible at the moment of release; approvals from people no longer eligible do not count.

### Defaults

- Maximum holding period for an undecided deployment: 30 days. Maximum wait timer: 30 days. External-gate waiting period: the holding period unless the environment sets a shorter one.
- One external gate per environment.
- Branch and tag patterns use the same glob syntax as branch protection.
- "Tamper-evident" is met by the properties of the existing audit log plus FR-047; no separate signing or external anchoring is added.
- Notifications use the existing notification channels.

### Scope and dependencies

- Rollout follows the PRD: 1.28 delivers Stories 1–5 and the matching management API behind the switch; 1.29 delivers Stories 6–8 and the full deployment-history API. Progressive and canary helpers and richer deployment views (1.30) are out of scope.
- Out of scope per the PRD: deployment orchestration, rollback automation beyond re-running, a change-management product, infrastructure provisioning.
- Depends on the existing Actions secrets and variables, the existing audit log, existing repository and team permissions, and the existing outbound request restrictions.

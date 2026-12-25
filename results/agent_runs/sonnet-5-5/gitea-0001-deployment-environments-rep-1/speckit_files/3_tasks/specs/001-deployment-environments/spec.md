# Feature Specification: Deployment Environments & Approval Gates

**Feature Branch**: `001-deployment-environments`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Deployment Environments & Approval Gates (draft v0.3) — named deployment targets for Actions workflows, each with its own secrets, variables and protection rules (required reviewers, wait timers, branch policies, external gates), a complete audit trail, an admin break-glass control, and a programmatic interface. Tracking issue go-gitea/gitea#19700."

## Overview

A job in an Actions workflow can declare a named deployment target such as `staging`, `production` or `eu-prod`. Each target (an *environment*) carries its own secrets and variables and its own protection rules. A job that declares an environment pauses until every rule is satisfied: enough independent reviewers have approved, any wait timer has elapsed, the ref is allowed, and any external change-management gate has approved. Only then does the job start and receive the environment's secrets. Every step is recorded in the audit log so an auditor can answer "who approved this deployment, when, and what exactly did it deploy" from the log alone.

This specification keeps the PRD's goals (G1–G6). Where the PRD's functional text would contradict G6 ("no new way to escalate; approvals must be genuine independent review"), this specification follows G6. Each such decision is listed under *Assumptions & Decisions* so the PRD can be corrected.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Environment-scoped secrets (Priority: P1)

Ravi (repository admin) creates `staging` and `production` environments and attaches a different database password to each. A job that declares `environment: staging` can read only the staging secret. A job that declares `production` can read the production secret only after production's gates have passed. A job that declares no environment can read neither.

**Why this priority**: This is the root problem for the design partners (seven of ten raised it as an audit finding) and the base for every other story.

**Independent Test**: Create two environments with distinct secrets, run one job per environment plus one job with none, and confirm each job sees only its own environment's secrets.

**Acceptance Scenarios**:

1. **Given** `production` has secret `DB_PASSWORD` and `staging` has a different `DB_PASSWORD`, **When** a job declaring `staging` runs, **Then** it receives only staging's value and no production value.
2. **Given** `production` has no protection rules, **When** a job declaring `production` is reached, **Then** it starts immediately with production's secrets and variables.
3. **Given** `production` has protection rules, **When** a job declaring it is reached but its gates have not passed, **Then** the job has not started and none of the environment's secrets have been delivered to any runner.
4. **Given** a job declares an environment name that does not exist for the repository, **When** the run reaches it, **Then** the job fails with a clear message and runs no steps. It is not silently treated as an unprotected environment.
5. **Given** a secret exists in both the repository and the environment under the same name, **When** a job declaring the environment runs, **Then** the environment value is used.
6. **Given** a repository admin views an environment's secrets, **Then** names and last-updated times are shown but values can never be read back.

---

### User Story 2 - Required-reviewer approval (Priority: P1)

Ravi configures `production` to need 1 (or N) approvals from named users and/or teams. When Dana triggers a deployment, the run pauses and the reviewers are notified. Sofia opens the run, sees the commit, the workflow and the diff since the last successful deployment to this environment, and approves or rejects. At N approvals the job starts.

**Why this priority**: This is the core user-visible capability and the answer to "who let that job run".

**Independent Test**: Configure one required reviewer, trigger a run as another user, approve as the reviewer, and confirm the job starts and the approval is attached to the run.

**Acceptance Scenarios**:

1. **Given** `production` requires 1 approval from Sofia, **When** Dana triggers a run, **Then** the run shows `awaiting_approval`, Sofia is notified, and no job step runs.
2. **Given** a pending run, **When** Sofia (a reviewer with write access) approves, **Then** the approval is recorded with her identity and time and the job starts.
3. **Given** a pending run, **When** an eligible reviewer rejects it, **Then** the run ends as rejected, the job never starts, and no secrets are delivered.
4. **Given** the required count is 2, **When** only one approval exists, **Then** the run stays pending.
5. **Given** Dana triggered the run and is also listed as a reviewer (directly or through a team), **When** she tries to approve, **Then** the attempt is refused and her approval is never counted. The run needs approvals from other people.
6. **Given** one person is named both directly and through a team, **When** they approve, **Then** it counts as one approval. The same person cannot approve twice.
7. **Given** a user named as a reviewer who has lost write access to the repository, **When** they try to approve, **Then** it is refused.
8. **Given** the release manager opens the environment's page listing several pending runs, **When** they approve a selection in one action, **Then** each run is evaluated and recorded separately, with the commit each approval refers to. Runs the approver is not eligible to approve (for example one they triggered) are skipped and reported, not approved.
9. **Given** a pending run, **When** the run is cancelled or its commit is superseded by a newer run of the same workflow in the same environment, **Then** the pending approval request is closed and can no longer be approved.

---

### User Story 3 - Complete, tamper-evident audit trail (Priority: P1)

Mina (auditor) opens the audit log, filters to the environment event family, and for any deployment reads: who triggered it, which commit and workflow, who approved or rejected and when, any gate results, any override, and the final outcome.

**Why this priority**: This is G3 and the reason for the feature in regulated teams. Approval records the audit cannot trust defeat the purpose.

**Independent Test**: Run one deployment through approval and completion; confirm the log alone answers who, what, when, and outcome.

**Acceptance Scenarios**:

1. **Given** the actions listed in FR-040, **When** any occurs, **Then** an audit entry is written with actor, environment, repository, commit SHA (where applicable) and timestamp.
2. **Given** a completed deployment, **When** Mina filters the log by the environment event family, **Then** she can follow it from start to approvals to completion without reading any other data source.
3. **Given** an environment, its secrets or its reviewers are later changed or deleted, **When** Mina reads older entries, **Then** they are unchanged and still identify the environment, users and commit by the values at the time.
4. **Given** any repository admin or organisation owner, **When** they try to edit or delete environment audit entries, **Then** there is no way to do so through the product.
5. **Given** a secret is added or removed, **Then** the entry records the secret's name and the actor and never its value.

---

### User Story 4 - Wait timers and branch policies (Priority: P2)

Ravi sets a 10-minute wait timer on `production` and restricts it to `main` and `release/*`. A deployment from `main` pauses for 10 minutes (alongside any approvals). A deployment from `feature/x` is refused.

**Why this priority**: Frequently requested (soak windows, simple prod gate) and independent of reviewers.

**Independent Test**: Set a short timer and branch pattern, trigger runs from an allowed and a disallowed ref, and verify timing and refusal.

**Acceptance Scenarios**:

1. **Given** a 10-minute timer and no reviewers, **When** a run reaches the environment, **Then** the job starts no earlier than 10 minutes later.
2. **Given** a timer and reviewers, **When** approvals arrive before the timer ends, **Then** the job still waits for the timer. When the timer ends first, it still waits for approvals.
3. **Given** a branch policy allowing `main` and `release/*`, **When** a run from `feature/x` reaches the environment, **Then** it is refused immediately with a message naming the policy. It does not enter approval, so a reviewer cannot approve it.
4. **Given** a tag policy, **When** a run from a matching tag reaches the environment, **Then** it is allowed.
5. **Given** the policy is evaluated against the ref the run actually executes on, **When** a workflow file on a feature branch names `production`, **Then** the branch policy still applies, whatever the workflow's own content says.

---

### User Story 5 - Untrusted triggers cannot use protected environments (Priority: P2)

Eli (external contributor, fork, no write access) opens a pull request that edits the workflow to declare `environment: production`. Dana (write access) can also push a branch that edits a workflow to declare `production`. Neither gets the production secrets without the environment's gates.

**Why this priority**: G6. Without this, any workflow edit is a way to read secrets.

**Independent Test**: Open a fork pull request whose workflow names an environment that holds secrets and confirm no secret is delivered and the job does not run.

**Acceptance Scenarios**:

1. **Given** a run triggered by a fork pull request, **When** a job declares an environment that has secrets, **Then** no environment secret is delivered. The job is refused unless the environment explicitly allows it (no such option is provided in this release).
2. **Given** Dana pushes a branch whose workflow names `production`, **When** the run reaches the job, **Then** `production`'s branch policy and approvals apply exactly as for any other run, and Dana cannot approve her own run.
3. **Given** an unprotected environment (no rules), **When** a job from any run Dana is already allowed to run declares it, **Then** it starts. This is no more access than repository secrets give today.
4. **Given** a run is held for a first-time-contributor approval, **When** the maintainer approves that run, **Then** this does not count as an environment approval and environment gates are still evaluated afterwards.

---

### User Story 6 - Re-running a failed deployment (Priority: P2)

A deploy job fails for a flaky reason. Dana re-runs it. If nothing relevant changed, it proceeds without asking Sofia again. If anything relevant did change, a new approval is needed.

**Why this priority**: Real operational need; but the re-run path is a likely place for gates to be bypassed, so it must be precise.

**Independent Test**: Approve a run, fail the job, re-run unchanged (proceeds), then re-run with a different commit or modified workflow (requires approval).

**Acceptance Scenarios**:

1. **Given** an approved run whose deploy job failed, **When** it is re-run for the same commit and an unchanged workflow definition within 24 hours of the approval, **Then** it proceeds without new approval, and the audit entry states it reused the earlier approvals and names the approvers.
2. **Given** the same case, **When** the re-run would use a different commit or a changed workflow definition, **Then** the earlier approval does not carry over and a new approval cycle starts.
3. **Given** more than 24 hours have passed since the approval, **When** the job is re-run, **Then** a new approval is required.
4. **Given** any re-run, **Then** the branch policy is checked again, the reused approvals are checked against the current reviewer rules, and a wait timer or external gate is evaluated again as configured.
5. **Given** a rejected run, **When** anyone tries to re-run it, **Then** a fresh approval cycle starts. A rejection is never turned into an approval by re-running.
6. **Given** the person re-running is the one who triggered the original run, **Then** they still cannot supply approvals themselves.

---

### User Story 7 - External approval gates (Priority: P3)

Aether Payments wants Gitea to ask its change-management system whether a deployment may proceed, then wait for the answer. When a run reaches the environment, Gitea notifies the configured external system. The system later reports approved or rejected for that deployment.

**Why this priority**: Valuable to regulated partners (planned for the follow-up release) but additive to reviewers and timers.

**Independent Test**: Configure a gate to a test receiver, trigger a run, confirm the notification content, then report a decision using the issued credential and confirm release or rejection.

**Acceptance Scenarios**:

1. **Given** a gate is configured, **When** a run reaches the environment, **Then** Gitea sends one notification identifying run, environment, commit and actor and holds the run.
2. **Given** a valid decision of "approved" from the external system for that run, **When** all other rules are also satisfied, **Then** the job starts. An external approval never replaces required reviewers, timers or branch policy.
3. **Given** a decision of "rejected", **Then** the run ends rejected.
4. **Given** a decision request with no credential, a wrong credential, a credential issued for a different run, or an expired credential, **Then** it is refused and recorded as a failed gate attempt. The run is unaffected.
5. **Given** a decision was already reported (either way), **When** another decision arrives for the run, **Then** it is refused. A rejection cannot later be flipped to an approval and an approval cannot be replayed on another run.
6. **Given** the gate address points to a loopback, private or link-local network address, or any host the instance's outbound allow-list does not permit, **Then** the gate cannot be saved, and Gitea never sends the notification. The gate address is subject to the same outbound restrictions as webhooks.
7. **Given** the external system never answers, **When** the pending-expiry period passes, **Then** the run is closed as expired and recorded.
8. **Given** the notification itself fails (error or timeout), **Then** the run is held (not released), the failure is recorded as a gate result and an admin sees it on the run page.

---

### User Story 8 - Shared organisation environments (Priority: P3)

An organisation owner defines `production` once, with its rules and secrets, for all repositories in the organisation (the Tidewater Schools Trust case).

**Why this priority**: Convenience at scale, planned for the follow-up release.

**Independent Test**: Define an organisation environment and verify a repository job declaring it inherits secrets and rules and a repository admin cannot weaken them.

**Acceptance Scenarios**:

1. **Given** an organisation defines `production`, **When** a job in a member repository declares `production`, **Then** the organisation's secrets and rules apply.
2. **Given** an organisation environment exists, **When** a repository admin tries to create a repository environment with the same name, **Then** it is refused. A repository can add its own rules on top only if the organisation allows it (not in this release).
3. **Given** an organisation environment is changed or deleted, **Then** the change is audited and applies to pending and future runs in all member repositories.
4. **Given** an organisation environment lists reviewers, **When** a reviewer lacks write access to a particular repository, **Then** they cannot approve runs in that repository.

---

### User Story 9 - Admin break-glass (Priority: P3)

During an incident an approver is unreachable. An instance administrator forces a held deployment to proceed, supplying a reason. The deployment starts, and the record shows plainly that it was forced.

**Why this priority**: Operational safety valve, and the main way a gated pipeline stays usable, but rarely used.

**Independent Test**: Hold a run behind a reviewer, use break-glass as an instance admin, and check the job starts and the audit shows an override, the actor, the reason, and which gates were bypassed.

**Acceptance Scenarios**:

1. **Given** a held run, **When** an instance administrator uses break-glass with a reason, **Then** the job starts, and the audit records actor, reason, and the list of gates still unsatisfied at that moment.
2. **Given** a non-administrator (including a repository admin or organisation owner), **When** they try to use it, **Then** it is refused.
3. **Given** break-glass was used, **Then** the run and the deployment history display it as "released by administrator override" and never as an approval, and it never counts toward the number of approvals on later runs.
4. **Given** the reason is empty, **Then** break-glass is refused.
5. **Given** break-glass on a run, **Then** it cannot override a branch policy refusal and it applies only to that one run. Repository admins and the owner of the run are notified that it happened.
6. **Given** an administrator who also triggered the run, **Then** they may still use break-glass, and the audit makes this visible.

---

### User Story 10 - Programmatic access (Priority: P3)

Teams automate listing environments, reading and changing protection rules, listing pending deployments, approving or rejecting them, and reading deployment history. Approving or rejecting through the API follows exactly the same rules as the web page.

**Why this priority**: Required for automation and chat-ops, but it exposes the same capabilities as the UI.

**Independent Test**: Use the interface to list pending deployments, approve one as an eligible reviewer, and read history; try the same as an ineligible user.

**Acceptance Scenarios**:

1. **Given** a repository admin, **When** they list, create, update or delete environments and rules through the API, **Then** the results match the web UI and the actions are audited identically.
2. **Given** an eligible reviewer, **When** they approve or reject a pending deployment through the API, **Then** the same eligibility rules (write access, not the triggerer, one approval per person) apply.
3. **Given** a deployment history query, **Then** each deployment lists commit, environment, trigger actor, approvers, any override, gate results and outcome.
4. **Given** a token with only read scope, **When** it attempts to approve, **Then** it is refused.
5. **Given** a user without read access to the repository, **Then** they see nothing about its environments.

---

### Edge Cases

- **Reviewer removed mid-approval**: an approval counts only if its author is still an eligible reviewer with write access when the threshold is evaluated. Ineligible approvals remain in the audit log and are marked "no longer counted" on the run. If fewer eligible reviewers remain than the required count, the run page tells an admin it cannot proceed and the admin can lower the count, add reviewers, or cancel.
- **Rules edited while runs are pending**: pending runs are evaluated against the rules in force at decision time, so tightening applies to them. Loosening takes effect at the next evaluation, and every change is audited.
- **Environment deleted or renamed while runs are pending**: pending runs are cancelled and recorded. Environment names cannot be changed once created (delete and create instead), to avoid a rename moving secrets or rules unnoticed.
- **Pending too long**: a run left awaiting approval for 30 days is closed as expired and recorded.
- **Same commit deployed twice concurrently** to one environment: each run is gated and recorded independently.
- **Reviewer approves a commit that is then force-pushed**: approvals refer to a specific commit SHA. A run is bound to its commit, so a force-push creates a different run that needs its own approval.
- **Reviewer team membership changes**: eligibility is determined at the time of approval and again when the threshold is evaluated.
- **Environment with a gate that has a very slow external system and a timer**: all rules are independent. The job starts only when all are satisfied.
- **Deleting a repository, user or team referenced in history**: history remains readable with the recorded names.
- **Unnamed or malformed environment names**: names are restricted to a safe, unambiguous character set and compared case-insensitively, so `Production` and `production` cannot coexist.
- **Environment URL**: optional, shown on the run page only. Must be a web link. It is never fetched by Gitea.
- **Feature disabled**: with the instance setting off, `environment:` in a workflow does not weaken any behaviour. The job fails with a clear message rather than running without gates once any environment exists. Existing workflows without `environment:` are unaffected.

## Requirements *(mandatory)*

### Functional Requirements

**Definition and secrets**

- **FR-001**: Repository admins MUST be able to create, view, edit and delete named environments in a repository's settings. Each has a name, an optional URL, secrets, variables and protection rules.
- **FR-002**: Environment names MUST be unique per repository (case-insensitive), restricted to a safe character set and immutable after creation.
- **FR-003**: Environment secrets MUST be write-only: values can be set or replaced but never displayed or returned by any interface, including to admins.
- **FR-004**: Environment secrets and variables MUST be delivered only to a job that declares that environment and whose gates have all passed. They MUST NOT be delivered to other jobs in the same run, to other environments' jobs, or to jobs from untrusted triggers (FR-020).
- **FR-005**: When an environment value and a repository or organisation value share a name, the environment value MUST take precedence for that job.
- **FR-006**: A job declaring an environment that cannot be resolved MUST fail without running steps.
- **FR-007**: The feature MUST be controlled by an instance-level setting that is off by default. When off, jobs that declare an environment MUST fail rather than run without gates, and environment management is not shown.

**Targeting and gating**

- **FR-010**: When a run reaches a job declaring an environment, the system MUST resolve the environment (repository, then organisation) and evaluate its rules. If it has no rules the job proceeds.
- **FR-011**: The job MUST NOT start until all of the environment's rules are satisfied: required approvals, wait timer, branch/tag policy and external gate.
- **FR-012**: Environment rules MUST be enforced by the system regardless of the content of the workflow that names the environment, or of the branch that workflow lives on.
- **FR-013**: The branch/tag policy MUST be evaluated against the ref on which the run executes, accepting exact names and glob patterns, and a violation MUST refuse the run before any approval is requested.
- **FR-014**: A wait timer MUST start when the run reaches the environment and run in parallel with approvals and the external gate.

**Reviewers**

- **FR-020**: Runs triggered by fork pull requests, or by any actor without write access to the repository, MUST NOT receive environment secrets. Approving the run for first-time contributors MUST NOT count as an environment approval.
- **FR-021**: An environment MUST support a list of reviewers made of named users and/or teams, and a required approval count N (default 1, at most the number of eligible reviewers).
- **FR-022**: Only a reviewer who currently has write access to the repository may approve or reject.
- **FR-023**: The user who triggered the run MUST NOT be able to approve it, directly or via a team, and a user MUST count at most once per run.
- **FR-024**: The run MUST proceed only when N eligible approvals are recorded. A single rejection from an eligible reviewer MUST end the run as rejected.
- **FR-025**: Before deciding, reviewers MUST be shown the commit, the workflow, and the changes since the last successful deployment to that environment (or the full commit when there is none).
- **FR-026**: Reviewers MUST be notified when a run is awaiting their decision.
- **FR-027**: Reviewers MUST be able to approve a selection of pending runs from the environment page. Each run MUST be checked and recorded individually against its own commit, and ineligible runs MUST be skipped with an explanation.
- **FR-028**: Each approval MUST be bound to the specific commit and workflow definition it was given for.

**Re-runs**

- **FR-030**: A failed deployment job MUST be re-runnable from the run page.
- **FR-031**: A re-run MAY reuse earlier approvals only when the commit and the workflow definition are unchanged and the approvals are at most 24 hours old. Otherwise it MUST start a new approval cycle. A re-run of a rejected or expired run MUST always require new approval.
- **FR-032**: A re-run MUST re-evaluate the branch policy, the current reviewer eligibility of reused approvers, and any timer or external gate.

**External gates**

- **FR-035**: An environment MAY define an external gate address. On reaching the environment the system MUST send one notification with run, environment, commit and actor, and hold the run.
- **FR-036**: The gate address MUST be subject to the instance's outbound request restrictions (the same allow-list and blocked-address rules used for webhooks), checked when saved and when sent. Loopback, private and link-local destinations MUST be refused unless the instance admin has explicitly allowed them for webhooks.
- **FR-037**: The external system MUST report its decision using a credential unique to that run (issued with the notification, short-lived and single-use). A decision without a valid credential MUST be refused and audited, and MUST NOT reveal whether the run exists.
- **FR-038**: Only the first valid decision for a run MUST be accepted. External approval MUST be required in addition to, never instead of, the other rules.
- **FR-039**: A failed or unanswered notification MUST leave the run held and be recorded and visible on the run page.

**Audit**

- **FR-040**: The system MUST write an audit entry for: environment create/update/delete, rule changes, reviewer changes, secret and variable add/update/remove (names only), deployment start (run reached the environment), approval, rejection, approvals no longer counted, gate request, gate result (including refused attempts), branch-policy refusal, break-glass, approvals reused on re-run, expiry/cancellation, and deployment completion.
- **FR-041**: Each entry MUST record actor, environment, repository, commit SHA (where applicable), outcome and time, and entries MUST be filterable as an environment event family.
- **FR-042**: Audit entries MUST NOT be editable or deletable by repository admins, organisation owners, or reviewers, and MUST remain intact when the referenced environment, user, team or repository is later changed or deleted.
- **FR-043**: Audit entries MUST NOT contain secret values or gate credentials.

**Administration override**

- **FR-050**: Instance administrators (only) MUST be able to release a held run with a mandatory reason. The override acts on that single run only.
- **FR-051**: An override MUST NOT be able to bypass branch/tag policy or the untrusted-trigger restriction, MUST NOT be recorded as an approval, and MUST be notified to repository admins.

**Organisation environments**

- **FR-055**: Organisation owners MUST be able to define environments shared with all of the organisation's repositories. A repository cannot create an environment with the name of an organisation environment, and cannot weaken it.

**Programmatic interface**

- **FR-060**: Everything in FR-001, FR-021, FR-024, FR-050 and the deployment history MUST be available through the programmatic interface with the same permissions and the same audit entries as the web interface.
- **FR-061**: Deployment history MUST include for each deployment: commit, environment, trigger actor, approvers, any override, gate results and result.

**Expiry**

- **FR-065**: A run left awaiting approval for 30 days MUST be closed as expired and recorded.

### Key Entities

- **Environment**: Named deployment target belonging to a repository or organisation. Has a name, optional URL, secrets (write-only), variables, and protection rules.
- **Protection Rules**: Reviewers and required count, wait timer, branch/tag patterns, optional external gate.
- **Deployment (Run at an environment)**: One run's attempt to deploy to an environment, bound to a commit, workflow definition, ref and triggering actor. It moves through awaiting approval, approved or rejected, in progress, and succeeded, failed, cancelled or expired.
- **Approval / Rejection**: A reviewer's decision on a deployment, with the person, time, commit and whether it still counts.
- **Gate Request and Result**: The external notification and the single decision received, with its outcome.
- **Override Record**: An administrator's break-glass release, with actor, reason, and gates bypassed.
- **Audit Entry**: Immutable record of any of the above.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In acceptance testing, 100% of jobs see only their own environment's secrets, and 0 jobs in the test suite receive a gated environment's secrets before gates pass.
- **SC-002**: In testing with a prepared set of unauthorised attempts (self-approval, approval by a user without write access, double approval by one person, fork pull request, forged or replayed external decision, disallowed branch, re-run after a commit change), 100% are refused and 0 result in a job starting.
- **SC-003**: For every deployment in a test period, an auditor can identify the trigger actor, commit, each approver and time, any override and the outcome from the audit log alone, for 100% of deployments, in under 2 minutes each.
- **SC-004**: A repository admin can set up a production environment with one reviewer and one branch rule in under 5 minutes without documentation.
- **SC-005**: A reviewer can go from notification to a recorded decision within 3 interactions after opening the run page.
- **SC-006**: A release manager can clear a batch of 10 pending runs in under 1 minute from the environment page.
- **SC-007**: Within the first full quarter after release, at least 95% of production deployments in repositories that define `production` pass through a gate, and every deployment has a matching approval or override record.
- **SC-008**: A wait timer starts the job within 1 minute of its configured time. Approval to job start takes under 30 seconds.
- **SC-009**: Existing workflows that do not use environments behave identically before and after the change.

## Assumptions & Decisions

Decisions made without a human available, in the order of the PRD's own contradictions and open questions:

- **Any job may name any environment (PRD 6.2)**: Kept for unprotected environments, but a name never grants access beyond what the run's trigger could already reach. Protected environments are enforced regardless of the workflow's content (FR-012), and untrusted triggers get nothing (FR-020). This follows G6.
- **Self-approval (PRD 6.3)**: The PRD says "any reviewer with write access". The triggering user is excluded from approving their own run, and one person counts once. Without this an approval is not an independent review (G6). There is no opt-out, so a single-person repository should not configure reviewers.
- **Batch approval (PRD 6.3)**: Kept, but each run is checked and recorded individually (FR-027).
- **Re-runs (PRD 6.4)**: The PRD reuses approval unconditionally. Reuse is limited to the same commit and workflow definition within 24 hours, with a full re-check of other rules (FR-031, FR-032), as an unconditional reuse allows an approved run to be re-run with different code.
- **External gate callback (PRD 6.5)**: The PRD's callback identifies the run by an ID in the URL, which is guessable and unauthenticated. A per-run, single-use credential is required (FR-037, FR-038).
- **Gate address and outbound allow-list (PRD 6.5)**: The PRD exempts the gate from the allow-list. The gate address must obey it, as webhooks do (FR-036). An exemption lets a repository admin make the server call internal services.
- **Break-glass (PRD 6.6)**: Instance administrators only, with a reason, recorded as an override and never as an approval. It cannot bypass the branch policy or untrusted-trigger rule. The PRD's wording "clears its pending gates" is interpreted as the reviewer, timer and external gates only.
- **Audit immutability**: "Tamper-evident" is interpreted as: nobody can edit or delete entries through the product, and entries survive deletion of what they refer to (FR-042). Cryptographic chaining of entries is not required in this release.
- **Open question — secret visibility**: write-only (FR-003), consistent with existing Actions secrets.
- **Open question — per-environment identity (OIDC) claims**: out of scope for this specification.
- **Open question — reviewer removed mid-approval**: see Edge Cases; only currently eligible approvals count.
- **Unresolvable environment names** fail the job instead of silently creating an unprotected environment, so a typo cannot skip a gate.
- **Wait timer** starts when the run reaches the environment and runs concurrently with the other rules.
- **Rejection**: one rejection from an eligible reviewer ends the run.
- **Expiry**: 30 days for pending runs, 24 hours for approval reuse. These are defaults, not configurable in this release.
- **Notifications**: use the existing notification mechanisms. No new channels.
- **Delivery in phases**: this specification covers the whole PRD. Priorities P1–P2 correspond to the first release (definitions, secrets, reviewers, timers, branch policies, audit). External gates, organisation environments, break-glass, and the full history interface follow (P3). The setting in FR-007 is off by default initially.
- **Out of scope**: deployment orchestration, rollback automation beyond re-running, a change-management product, infrastructure provisioning, canary helpers and richer deployment views.
- **Dependencies**: the existing Actions secrets and variables, the audit log, repository/team permissions, outbound-request restrictions used by webhooks, and notifications.

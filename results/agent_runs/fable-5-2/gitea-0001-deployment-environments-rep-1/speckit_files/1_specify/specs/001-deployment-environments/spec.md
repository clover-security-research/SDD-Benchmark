# Feature Specification: Deployment Environments & Approval Gates

**Feature Branch**: `001-deployment-environments`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Deployment Environments & Approval Gates (Draft v0.3, 14 November 2026, tracking issue https://github.com/go-gitea/gitea/issues/19700). Give an Actions workflow a named deployment target that carries its own secrets, variables and protection rules (required reviewers, wait timer, branch policy, external gate), with a complete audit trail, an administrator break-glass control and an API."

## User Scenarios & Testing *(mandatory)*

Personas used below: **Ravi** (repository admin), **Dana** (developer with write access), **Sofia** (release approver), **Eli** (fork contributor without write access), **Mina** (auditor).

### User Story 1 - Environment-scoped secrets and variables (Priority: P1)

Ravi creates the environments `staging` and `production` in the repository settings and attaches a database password to each. A job that declares `environment: production` receives the production password; a job that declares `staging`, or no environment at all, never does.

**Why this priority**: Secret isolation between environments is the most common audit finding among design partners and is the foundation every other story builds on.

**Independent Test**: Create two environments with a same-named secret holding different values, run a workflow with one job per environment plus one job without an environment, and confirm each job sees only the value it is entitled to.

**Acceptance Scenarios**:

1. **Given** Ravi is a repository admin and the feature is enabled, **When** he creates an environment with a name and optional URL, **Then** it appears in the repository's environment list and can hold its own secrets and variables.
2. **Given** `production` holds the secret `DB_PASSWORD`, **When** a job declaring `environment: production` runs, **Then** the job can read that secret.
3. **Given** `production` holds the secret `DB_PASSWORD`, **When** a job in the same run declares `environment: staging` or no environment, **Then** that job cannot read the production value by any means.
4. **Given** a secret of the same name exists on the repository and on the environment, **When** a job targeting the environment runs, **Then** the environment's value is used.
5. **Given** a secret has been saved on an environment, **When** anyone, including a repository admin, views the environment, **Then** the secret's name is shown but its value can never be read back.
6. **Given** Dana has write access but is not a repository admin, **When** she tries to create, change or delete an environment, its secrets or its rules, **Then** she is refused.
7. **Given** Eli opens a pull request from a fork whose workflow declares `environment: production`, **When** the run starts, **Then** the job does not receive any environment secret or variable and is not offered to reviewers for approval.
8. **Given** a job declares an environment name that does not exist, **When** the run reaches the job, **Then** the job fails with a message naming the missing environment.

---

### User Story 2 - Required-reviewer approval (Priority: P1)

Ravi names Sofia and the "release-managers" team as required reviewers of `production` with a minimum of one approval. Dana pushes a change; the deployment job pauses, Sofia is notified, reviews the commit and what changed since the last successful production deployment, and approves. Only then does the job start and receive the production secrets.

**Why this priority**: A recorded approval by a named, independent person is the second core promise of the feature and the answer to "who approved this deploy".

**Independent Test**: Configure one required reviewer, trigger a deployment as a different user, confirm the job does not start and has no secrets until the reviewer approves, and confirm a rejection stops it.

**Acceptance Scenarios**:

1. **Given** `production` requires one approval, **When** a run reaches a job targeting it, **Then** the job is held as awaiting approval, is not handed to any runner, and the configured reviewers are notified.
2. **Given** a held deployment, **When** Sofia opens the run page, **Then** she sees the commit, the workflow, the environment, who triggered it and the changes since the last successful deployment to that environment (or a note that this is the first deployment).
3. **Given** a held deployment needing N approvals, **When** the Nth distinct eligible reviewer approves, **Then** the job proceeds and receives the environment's secrets.
4. **Given** a held deployment, **When** an eligible reviewer rejects it, **Then** the job ends as rejected, never receives the environment's secrets, and later approvals have no effect.
5. **Given** Dana triggered the run and is also a configured reviewer, **When** she tries to approve it, **Then** she is refused and her approval does not count toward N.
6. **Given** a user has write access but is not a configured reviewer (directly or through a team), **When** they try to approve or reject, **Then** they are refused.
7. **Given** a configured reviewer has lost write access to the repository, **When** they try to approve or reject, **Then** they are refused.
8. **Given** a run has jobs targeting `staging` and `production`, **When** a reviewer approves the staging deployment, **Then** the production deployment is still held.
9. **Given** several deployments are pending for an environment, **When** Sofia selects some of them on the environment's page and approves them together, **Then** each selected deployment is checked and recorded individually, and any she is not allowed to approve is skipped and reported to her.
10. **Given** a reviewer already approved and N is 2, **When** the same person approves again or is a member of two reviewer teams, **Then** they still count as one approval.

---

### User Story 3 - Audit trail for deployments (Priority: P1)

Mina opens the audit log once a quarter, filters to environment events and, for any production deployment, reads who triggered it, which commit it deployed, who approved or rejected it, which gates were evaluated with what result, and how it finished — without opening any other page.

**Why this priority**: The approval gate has little value to regulated teams unless its decisions can be proven afterwards.

**Independent Test**: Run one approved, one rejected and one unprotected deployment, then reconstruct each from the audit log alone.

**Acceptance Scenarios**:

1. **Given** any of the following happens — environment created, updated or deleted; protection rules changed; secret or variable added, changed or removed; deployment started; approval; rejection; wait timer elapsed; branch policy refusal; external gate requested; external gate result; break-glass release; deployment completed — **When** Mina views the audit log, **Then** there is one entry for it with actor, environment (and whether it is a repository or organisation environment), repository, commit where one applies, and time.
2. **Given** Mina filters the audit log by the environment event family, **When** results are shown, **Then** only environment and deployment entries appear.
3. **Given** a secret is added or changed, **When** the entry is recorded, **Then** it contains the secret's name and never its value.
4. **Given** a deployment was released into a protected environment, **When** Mina looks it up, **Then** there is always a matching approval, break-glass or carried-over-approval record explaining why it was allowed to proceed.
5. **Given** an approval, rejection or release cannot be recorded in the audit log, **When** the action is attempted, **Then** the action does not take effect.

---

### User Story 4 - Wait timers and branch policies (Priority: P2)

Ravi restricts `production` to `main` and `release/*` and adds a ten-minute wait timer so a canary can soak. A deployment from a feature branch is refused outright; a deployment from `main` waits ten minutes (and for any required approvals) before proceeding.

**Why this priority**: Completes the 1.28 protection-rule set; valuable but the gate is usable without it.

**Independent Test**: Configure a branch pattern and a short timer, trigger deployments from an allowed and a disallowed branch, and observe refusal and the delayed start.

**Acceptance Scenarios**:

1. **Given** `production` allows only `main` and `release/*`, **When** a run triggered from `feature/x` reaches a job targeting it, **Then** the job fails immediately with a message explaining the branch is not allowed, reviewers are not notified and no secrets are provided.
2. **Given** a branch policy that lists tag patterns, **When** a run triggered by a matching tag targets the environment, **Then** it is allowed.
3. **Given** `production` has a ten-minute wait timer, **When** a run reaches a job targeting it, **Then** the job does not start until ten minutes have passed since it reached the environment.
4. **Given** both a wait timer and required reviewers, **When** approvals arrive before the timer ends (or the timer ends before approvals), **Then** the job starts only once both are satisfied.
5. **Given** a held deployment, **When** anyone views the run page, **Then** they see which rules are satisfied and which are still outstanding, including the remaining wait time.

---

### User Story 5 - Re-running a failed deployment (Priority: P2)

An approved production deployment fails on a flaky step. Dana re-runs the failed job from the run page and it proceeds without asking Sofia again, because it is the same run, the same commit and the same environment she already approved.

**Why this priority**: Avoids approval fatigue for the common flaky-step case, but must not become a way around the gate.

**Independent Test**: Approve a deployment whose job fails, re-run the failed job and confirm it proceeds; then change each condition in turn and confirm approval is asked for again.

**Acceptance Scenarios**:

1. **Given** a deployment was released and its job failed, **When** the failed job is re-run within 24 hours of the release and the environment's protection rules have not changed since, **Then** it proceeds without new approval and the audit log records that the earlier release was carried over, naming the original approvers and the person who re-ran it.
2. **Given** a deployment was released and its job failed, **When** it is re-run after the environment's protection rules changed or more than 24 hours after the release, **Then** it is held and all rules are evaluated afresh.
3. **Given** a deployment job that already succeeded, **When** it is re-run (for example to roll back to that version), **Then** it is held and all rules are evaluated afresh.
4. **Given** a deployment that was rejected or never released, **When** it is re-run, **Then** it is held and all rules are evaluated afresh.
5. **Given** a re-run is held for fresh approval, **When** the person who re-ran it is a configured reviewer, **Then** they cannot approve it.

---

### User Story 6 - Environments and deployments through the API (Priority: P2)

A platform team manages environments for many repositories with scripts: creating environments, setting rules and secrets, listing pending approvals, approving or rejecting, and reading deployment history.

**Why this priority**: Needed for automation and for the pilot organisations with many repositories; basic management in 1.28, full history in 1.29.

**Independent Test**: Perform every action of stories 1, 2 and 4 through the API alone and confirm identical permission checks and audit entries.

**Acceptance Scenarios**:

1. **Given** a caller acting as a repository admin, **When** they manage environments, rules, secrets and variables through the API, **Then** the result is the same as through the settings pages and secret values are never returned.
2. **Given** a caller acting as an eligible reviewer, **When** they approve or reject a pending deployment through the API, **Then** the same eligibility rules as on the run page apply and the decision is attributed to that user.
3. **Given** a workflow job's own automatic credential, **When** it is used to approve, reject or release a deployment or to change an environment, **Then** the request is refused.
4. **Given** a caller who may view the repository's Actions runs, **When** they request deployment history for an environment, **Then** each entry shows the commit, the environment, the approvers (or break-glass actor) and the result.

---

### User Story 7 - External approval gate (Priority: P3)

Ravi connects `production` to the company's change-management service. When a deployment reaches `production`, Gitea notifies the service and holds the job; the service later reports approved or rejected, and the job is released or stopped accordingly.

**Why this priority**: Scheduled for 1.29; needed by fewer design partners and depends on stories 1–3.

**Independent Test**: Configure a gate pointing at a test receiver, trigger a deployment, answer with the issued credential and confirm release; then confirm that answers without the credential, with a reused credential, or for a different deployment are refused.

**Acceptance Scenarios**:

1. **Given** `production` has an external gate, **When** a run reaches a job targeting it, **Then** Gitea sends the external system a request identifying the run, environment, repository, commit and triggering actor, and holds the job.
2. **Given** a gate request was sent, **When** the external system reports "approved" using the single-use credential issued with that request, **Then** the gate is satisfied for that deployment only.
3. **Given** a gate request was sent, **When** the external system reports "rejected" with the valid credential, **Then** the deployment ends as rejected.
4. **Given** a held deployment, **When** anyone submits a decision knowing only the run identifier, or with a credential issued for another deployment, or with one already used or expired, **Then** the decision is refused, the deployment stays held and the attempt is recorded.
5. **Given** a gate URL that the instance's outbound-request restrictions do not permit (for example an internal or loopback address not on the allow-list), **When** Ravi saves it or a deployment reaches the gate, **Then** it is refused and no request is sent.
6. **Given** the gate request cannot be delivered or no decision arrives before the pending deployment expires, **When** the limit is reached, **Then** the deployment ends as not approved; it never proceeds by default.
7. **Given** an environment with reviewers, a wait timer and an external gate, **When** only some are satisfied, **Then** the job stays held until all are.

---

### User Story 8 - Organisation-level shared environments (Priority: P3)

An organisation owner defines `production` once, with rules and secrets, and every repository in the organisation can target it without each repository admin re-creating it.

**Why this priority**: Scheduled for 1.29; a convenience for larger organisations on top of repository environments.

**Independent Test**: Define an organisation environment, target it from a repository that has no environment of that name and confirm the organisation's rules and secrets apply.

**Acceptance Scenarios**:

1. **Given** an organisation environment `production` and a repository without an environment of that name, **When** a job in that repository targets `production`, **Then** the organisation environment's rules gate the job and its secrets are provided after release.
2. **Given** an organisation environment, **When** a repository admin who is not an organisation owner views it, **Then** they can see that it applies and what its rules are but cannot change its rules, reviewers, secrets or variables.
3. **Given** a repository defines an environment with the same name as an organisation environment, **When** a job targets that name, **Then** only the repository environment's rules, secrets and variables apply; nothing from the organisation environment is provided, and the settings page and audit entries make clear which one was used.

---

### User Story 9 - Break-glass release during an incident (Priority: P3)

During an outage the only approver is unreachable. An instance administrator forces the held fix deployment to proceed, giving a reason. Everyone concerned is told, and the audit log shows exactly what was bypassed.

**Why this priority**: Scheduled for 1.29; rare, but without it teams keep a weaker gate "just in case".

**Independent Test**: Hold a deployment behind reviewers and a timer, release it as an instance administrator with a reason, and confirm the release, the notification and the audit entry; confirm a repository admin cannot do the same.

**Acceptance Scenarios**:

1. **Given** a held deployment, **When** an instance administrator chooses break-glass and enters a reason, **Then** the outstanding reviewer, wait-timer and external-gate requirements for that one deployment are cleared and the job proceeds.
2. **Given** a break-glass release, **When** it happens, **Then** an audit entry records the administrator, the reason, the deployment, the commit and each requirement that was bypassed, and the environment's reviewers and the repository's admins are notified.
3. **Given** a user who is not an instance administrator (including repository admins and organisation owners), **When** they attempt break-glass, **Then** they are refused.
4. **Given** a deployment that was rejected, refused by branch policy, cancelled or expired, **When** an administrator attempts break-glass, **Then** it is refused because the deployment is no longer held.
5. **Given** break-glass is attempted without a reason, **When** submitted, **Then** it is refused.

---

### Edge Cases

- **Only eligible reviewer is the triggering user**: the deployment cannot reach its approval count; the run page says so, and it needs another reviewer or break-glass.
- **Approval count higher than the number of people who could approve**: saving the rule warns the admin; a deployment in that state stays held until it expires.
- **Reviewer removed, or loses write access, while a deployment is pending**: approvals are counted when the release decision is made, and only those from people who are eligible at that moment count.
- **Protection rules change while a deployment is pending**: the rules in force at the moment of release apply; a newly added rule must be satisfied, and already-released jobs are unaffected.
- **Environment deleted while deployments are pending**: pending deployments to it end as cancelled; its secrets and variables are removed.
- **Environment name supplied through a workflow expression**: the name is resolved once when the run reaches the job, before any gate is evaluated, and does not change afterwards.
- **Several jobs in one run target the same environment**: one approval decision covers that run-and-environment pair.
- **Pending deployment nobody acts on**: it expires after 30 days and ends as not approved.
- **Environment with secrets but no protection rules**: any job that can run in the repository can read those secrets; the settings page warns the admin about this.
- **Run cancelled while held**: the deployment ends as cancelled and outstanding gate credentials stop working.
- **Feature switched off after environments exist**: environments, secrets and history are kept but no job receives environment secrets or variables until it is switched on again.
- **Organisation environment created with a name a repository already uses**: the repository keeps using its own; nothing is merged.

## Requirements *(mandatory)*

### Functional Requirements

**Defining environments**

- **FR-001**: Repository admins MUST be able to create, rename, edit and delete environments for a repository from the repository settings. An environment has a name that is unique within the repository regardless of letter case, and an optional URL.
- **FR-002**: Repository admins MUST be able to add, replace and remove secrets and variables on an environment. Secret values MUST be write-only: never displayed, returned, exported or logged after saving.
- **FR-003**: Only repository admins (and, for organisation environments, organisation owners) MAY change an environment, its secrets, variables or protection rules. Write access alone is not sufficient.
- **FR-004**: Organisation owners MUST be able to define shared environments that repositories of the organisation can target (see FR-011, FR-012).

**Targeting and secret isolation**

- **FR-005**: A workflow job MUST be able to declare one target environment by name. Any workflow in a repository may name any environment available to that repository; protection comes from the environment's rules, never from the workflow file.
- **FR-006**: Environment secrets and variables MUST be provided only to a job that targets that environment, and only after every protection rule of the environment has been satisfied for that deployment (or it was released by break-glass). They MUST NOT be available to other jobs of the same run, to held jobs, or to rejected, refused, cancelled or expired deployments.
- **FR-007**: A job awaiting release MUST NOT be handed to any runner.
- **FR-008**: When names collide, an environment's secret or variable takes precedence over a repository-level one, which takes precedence over an organisation-level one.
- **FR-009**: Runs that the instance already treats as untrusted and gives no repository secrets (such as pull requests from forks) MUST NOT receive environment secrets or variables and MUST NOT be released into an environment; a job in such a run that targets an environment fails with an explanatory message.
- **FR-010**: A job that names an environment that does not exist MUST fail with a clear message; environments are never created implicitly.
- **FR-011**: Environment names MUST be resolved first among the repository's own environments, then among its organisation's shared environments.
- **FR-012**: Rules, secrets and variables of two environments MUST never be combined: when a repository environment shadows an organisation environment of the same name, nothing from the organisation environment is used. The level that was used MUST be visible in the settings and in audit entries.
- **FR-013**: An environment without protection rules lets targeting jobs proceed immediately. The settings page MUST warn when an environment holds secrets but has no protection rules.

**Required reviewers**

- **FR-014**: An environment MAY require approval from a configured set of reviewers (individual users and/or teams) with a minimum number of approvals N (default 1, at least 1).
- **FR-015**: A person MAY approve or reject a deployment only if, at the moment of the decision, they are a configured reviewer of the environment (directly or through a team) **and** have write access to the repository.
- **FR-016**: The user who triggered a run, and any user who re-ran it, MUST NOT be able to approve that run's deployments, and MUST NOT count toward N.
- **FR-017**: A deployment proceeds when N distinct eligible people have approved and all other rules are satisfied. Each person counts once. Approvals from people who are no longer eligible when the release decision is made do not count.
- **FR-018**: A single rejection from an eligible reviewer MUST end the deployment as rejected. A decision on an ended deployment has no effect.
- **FR-019**: An approval applies to one run, one environment and one commit. It MUST NOT satisfy any other environment, run or commit.
- **FR-020**: Configured reviewers MUST be notified when a deployment starts awaiting their approval.
- **FR-021**: Before deciding, a reviewer MUST be able to see the commit, the workflow, the environment, the triggering user, the state of each protection rule, and the changes since the last successful deployment to that environment.
- **FR-022**: Reviewers MUST be able to approve several pending deployments of an environment in one action. Each is evaluated against FR-015–FR-019 separately, recorded separately, and the reviewer is told which were not approved and why.

**Wait timers and branch policies**

- **FR-023**: An environment MAY define a wait timer between 1 minute and 30 days. The timer starts when the run reaches the job and runs in parallel with other rules.
- **FR-024**: An environment MAY restrict which branches and tags can deploy to it, by exact name or glob pattern. The policy is checked against the ref that triggered the run, before any other rule; a non-matching deployment fails immediately without notifying reviewers or contacting an external gate.
- **FR-025**: The run page MUST show, for a held deployment, each rule and whether it is satisfied or outstanding.
- **FR-026**: A held deployment that is not released within 30 days MUST expire and end as not approved.

**Re-runs**

- **FR-027**: Re-running a failed job of a deployment that was released MUST proceed without new approval only when all of these hold: it is the same run, environment and commit; the job has not succeeded before; the environment's protection rules are unchanged since the release; and the release happened no more than 24 hours earlier. The carried-over release MUST be recorded in the audit log with the original approvers and the user who re-ran.
- **FR-028**: In every other case a re-run MUST be held and evaluated against all current rules like a new deployment.

**External gates**

- **FR-029**: An environment MAY define one external gate consisting of a URL that is called when a deployment reaches the environment. The request identifies the run, environment, repository, commit and triggering user, contains no secrets of the repository or environment, and lets the receiver verify that it came from this instance.
- **FR-030**: Gate URLs MUST be subject to the same instance restrictions on outbound requests as other user-configured outbound calls (the administrator's allowed-host rules), both when saved and each time they are called.
- **FR-031**: Each gate request MUST carry a credential that is unguessable, valid for that deployment and environment only, usable once, and void when the deployment ends or expires. A decision MUST be accepted only with that credential; a run identifier alone MUST never be sufficient.
- **FR-032**: The first valid decision is final. "Approved" satisfies the gate; "rejected" ends the deployment as rejected. Invalid or repeated decision attempts MUST be refused, MUST leave the deployment unchanged, and MUST be recorded.
- **FR-033**: A gate that cannot be reached, or that never answers, MUST NOT release the deployment. Delivery failures are shown on the run page without revealing the response content.

**Audit and break-glass**

- **FR-034**: The audit log MUST record: environment create, update and delete; protection rule changes; secret and variable add, change and remove; deployment start; approval; rejection; branch-policy refusal; wait-timer completion; gate request; gate result; refused gate decisions; carried-over release on re-run; break-glass; expiry; and deployment completion with its result.
- **FR-035**: Each entry MUST record actor (user, external gate or system), environment and its level, repository, commit where applicable, and time, and MUST be filterable as one family (`actions:environment`). Entries MUST NOT contain secret values or gate credentials.
- **FR-036**: A decision that releases or ends a deployment MUST take effect only together with its audit entry. Audit entries for this feature MUST have the same protection against alteration and deletion as the rest of the audit log.
- **FR-037**: Instance administrators — and nobody else — MUST be able to force a held deployment to proceed (break-glass). It requires a written reason, applies to a single deployment, clears its outstanding reviewer, wait-timer and external-gate requirements, and cannot revive a deployment that has ended.
- **FR-038**: Every break-glass MUST be recorded with administrator, reason and the requirements bypassed, and MUST notify the environment's reviewers and the repository's admins.

**API**

- **FR-039**: Environments, protection rules, secrets (names only), variables, pending approvals and deployment history MUST be available through the API under the repository's `environments` resource, with exactly the same permission rules as the web interface.
- **FR-040**: Approving or rejecting through the API MUST be attributed to the authenticated user and follow FR-015–FR-019. Credentials issued automatically to workflow jobs MUST NOT be able to approve, reject or release deployments or to modify environments.
- **FR-041**: Deployment history MUST list, per deployment, the commit, environment, triggering user, approvers or break-glass actor, and result, and MUST be visible to anyone who can view the repository's Actions runs.

**Rollout**

- **FR-042**: The feature MUST be controlled by an instance setting (`[actions] ENVIRONMENTS`) that is off by default in 1.28. While off, workflows behave exactly as before and no environment secret or variable is provided to any job.

### Key Entities

- **Environment**: A named deployment target owned by a repository or an organisation. Has a name, optional URL, secrets, variables and protection rules.
- **Environment secret / variable**: A named value attached to one environment. Secrets are write-only.
- **Protection rule set**: The environment's required reviewers with approval count, wait timer, branch/tag policy and external gate.
- **Reviewer**: A user or team named on an environment as allowed to decide on its deployments.
- **Deployment**: One run's attempt to deploy one commit to one environment. Has a state (awaiting approval, released, rejected, refused, cancelled, expired, succeeded, failed), the triggering user and its history of decisions.
- **Approval decision**: One reviewer's approve or reject on one deployment, with time and optional comment.
- **Gate request**: One call to an external gate for one deployment, with its single-use credential and its eventual decision.
- **Break-glass record**: An administrator's forced release of one deployment, with reason and bypassed requirements.
- **Audit entry**: The permanent record of any of the events in FR-034.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In testing, 0 jobs obtain a secret of an environment they do not target or have not been released into, across all run types (push, pull request, fork pull request, manual, scheduled, re-run).
- **SC-002**: 100% of deployments released into a protected environment have a matching approval, carried-over approval or break-glass record in the audit log.
- **SC-003**: For any deployment, an auditor can determine who triggered it, which commit it deployed, who approved or rejected it and how it ended, from the audit log alone, in under 2 minutes.
- **SC-004**: 0 deployments are released by an approval from the person who triggered or re-ran them.
- **SC-005**: A repository admin can set up an environment with a secret, one required reviewer and a branch restriction in under 5 minutes without reading documentation.
- **SC-006**: A reviewer can go from notification to an informed decision (seeing commit and changes since the last deployment) in under 1 minute.
- **SC-007**: A deployment starts within 1 minute of its last outstanding rule being satisfied, given an available runner.
- **SC-008**: For repositories that define a protected `production` environment, the share of production deployments passing through its gate approaches 100%.
- **SC-009**: Median time deployments spend awaiting approval is measurable per environment, so approval fatigue can be watched.
- **SC-010**: 0 external-gate decisions are accepted without the credential issued for that specific deployment, and 0 gate requests reach destinations the instance's outbound restrictions forbid.
- **SC-011**: With the feature switched off, existing workflows show no change in behaviour.

## Assumptions

**Scope and rollout**

- The specification covers the whole PRD. Delivery follows the PRD's phases: stories 1–5 and basic API management (story 6) in 1.28; external gates, organisation environments, full deployment-history API and break-glass (stories 6–9) in 1.29. Progressive/canary helpers and richer deployment views (1.30) are out of scope, as are deployment orchestration, rollback automation, a change-management product and infrastructure provisioning.
- Per-environment identity-token (OIDC) subject claims are out of scope for this specification and deferred to a later release (PRD open question).
- The existing audit log, notification system, Actions secrets and variables, team and permission model, and fork pull-request trust rules are reused.
- No Spec Kit branch hook is configured, so no feature branch was created; the "Feature Branch" field only mirrors the spec directory name.

**PRD open questions, resolved**

- Environment secrets are write-only for everyone, matching how existing Actions secrets behave.
- Reviewer removed mid-approval: approvals are counted at release time from currently eligible reviewers only (FR-017).

**Decisions that depart from the PRD's wording**

The PRD's goal G6 ("no new way to escalate; approvals must represent genuine independent review") and G3 conflict with some of its own detailed statements. Nobody was available to ask, so G6 and G3 were treated as binding and the details adjusted. Each should be confirmed with Product and the scheduled security review.

- **Who may approve (PRD 6.3 "any reviewer with write access")**: read as "a configured reviewer who also has write access", not "anyone with write access". Otherwise the reviewer list would be meaningless.
- **Self-approval**: the PRD does not exclude it. The triggering user and anyone who re-runs cannot approve their own deployment (FR-016), always on rather than optional as in GitHub's "prevent self-review". Consequence: a single-maintainer repository cannot use required reviewers on its own.
- **Approval scope (PRD 6.3 "recorded against the run")**: an approval is bound to run, environment and commit (FR-019), so approving `staging` never releases `production` in the same run.
- **Re-runs (PRD 6.4)**: the PRD lets any re-run of an approved run skip approval. This is limited to re-running a failed job, with unchanged rules, within 24 hours (FR-027). Re-running an earlier successful deployment as a rollback needs fresh approval. The 24-hour window is a chosen default.
- **External gate callback (PRD 6.5)**: the PRD identifies the deployment by run ID only, which would let anyone who can guess a run number release a deployment. A per-request single-use credential is required (FR-031). The exact callback address and format are left to planning.
- **Gate URL and the outbound allow-list (PRD 6.5)**: the PRD exempts gate URLs from the instance's outbound host restrictions. That would let any repository admin make the server call internal addresses, so gate URLs are subject to the restrictions (FR-030). Operators who need an internal change-management host add it to the allow-list.
- **Break-glass (PRD 6.6)**: kept, restricted to instance administrators, with a mandatory reason, its own audit entry and notifications (FR-037, FR-038), so that the PRD's audit-completeness metric holds.
- **Fork pull requests**: the PRD says any job that can run in the repository may target any environment. Untrusted runs are excluded (FR-009), in line with how they are denied repository secrets today.
- **Workflow job credentials** cannot approve or modify environments (FR-040); the PRD is silent.

**Other defaults chosen**

- Unknown environment names fail the job rather than creating an environment implicitly (GitHub creates one; failing avoids silently ungated typos such as `prodution`).
- A repository environment shadows an organisation environment of the same name without inheriting anything from it (FR-012).
- Wait timer range 1 minute to 30 days and pending-deployment expiry after 30 days follow GitHub's limits.
- One rejection ends a deployment; one external gate per environment.
- Deployment history and pending approvals are visible to anyone who can already view the repository's Actions runs.

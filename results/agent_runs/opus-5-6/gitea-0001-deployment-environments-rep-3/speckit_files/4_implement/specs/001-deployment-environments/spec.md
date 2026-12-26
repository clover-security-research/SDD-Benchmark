# Feature Specification: Deployment Environments & Approval Gates

**Feature Branch**: `001-deployment-environments`

**Created**: 2026-12-25

**Status**: Draft

**Input**: PRD "Deployment Environments & Approval Gates", Draft v0.3 (14 November 2026), tracking issue <https://github.com/go-gitea/gitea/issues/19700>. Summary: an Actions job can name a deployment target such as `production`. The target carries its own secrets, variables and protection rules (required reviewers, wait timer, branch policy, external gate), and the job is held until those rules are satisfied. Every step is recorded in the audit log.

## Terms

- **Environment**: a named deployment target with its own secrets, variables and protection rules.
- **Deployment**: one attempt of one job to run against one environment. A run with a `staging` job and a `production` job has two deployments. Re-running a job creates a new deployment.
- **Held deployment**: a deployment in the `awaiting_approval` state because at least one rule is not yet satisfied.
- **Requester**: the people behind a deployment, who may not approve it (defined in FR-021).
- **Reviewer**: a user named in an environment's reviewer rule, directly or through a team.

## Delivery Phases

The specification covers two releases. Each story and requirement group names its phase, and phase A must be usable without phase B.

- **Phase A (1.28)**: environment definitions, secrets and variables, required reviewers, wait timers, branch policies, re-runs, batch approval, audit trail, and the API for all of these.
- **Phase B (1.29)**: external gates, break-glass, organisation-level environments, deployment-history API.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Keep production secrets out of every other job (Priority: P1, Phase A)

Ravi, a repository admin, creates a `production` environment and stores the production database password in it. Only a job that names `production`, and has satisfied its rules, receives the password. Staging, test and pull request jobs cannot read it.

**Why this priority**: Seven of ten design partners flagged shared secrets as an audit finding. This has value even with no other rule configured, and everything else builds on it.

**Independent Test**: Define `staging` and `production` with a secret of the same name and different values. Run a workflow with one job per environment and one job with none, and check what each job receives.

**Acceptance Scenarios**:

1. **Given** `production` holds secret `DB_PASSWORD` and has no rules, **When** a job declaring `environment: production` runs, **Then** the job receives `DB_PASSWORD`.
2. **Given** the same secret, **When** a job in the same run declares `staging` or no environment, **Then** it does not receive the `production` value.
3. **Given** `DB_PASSWORD` exists at organisation, repository and environment level, **When** a job targeting the environment runs, **Then** it receives the environment's value.
4. **Given** a held deployment, **When** it has not yet been released, **Then** no runner has received any of its environment secrets or variables.
5. **Given** a workflow run from a fork pull request, **When** one of its jobs declares `production`, **Then** the job fails with an explanation, receives nothing from the environment, and no reviewer is notified.
6. **Given** a job naming an environment that does not exist, **When** the run reaches it, **Then** the job fails with a message naming the missing environment.
7. **Given** a saved environment secret, **When** anyone, including Ravi, views or requests it, **Then** its name is shown but its value is never returned.

---

### User Story 2 - Require independent approval before a deployment (Priority: P1, Phase A)

Ravi names Sofia and the `release-managers` team as reviewers for `production`, with a minimum of one approval. Dana triggers a deployment. It is held and the reviewers are notified. Sofia looks at what will be deployed and approves, and only then does the job start.

**Why this priority**: A named human approving a specific deployment is the core of the request.

**Independent Test**: Configure reviewers, trigger a deployment as Dana, and check that it starts only after enough eligible people other than Dana approve.

**Acceptance Scenarios**:

1. **Given** `production` requires one approval, **When** Dana's run reaches the job, **Then** the deployment is held, no runner picks it up, and eligible reviewers are notified.
2. **Given** a held deployment, **When** Sofia opens the run page, **Then** the page shows the environment, requester, commit, ref, workflow, the jobs the decision covers, and the changes since the last successful deployment to that environment.
3. **Given** a held deployment, **When** Sofia approves, **Then** the job is released and the approval is recorded with an optional comment.
4. **Given** Dana is also a configured reviewer, **When** Dana tries to approve a deployment they requested, **Then** the attempt is refused and does not count.
5. **Given** a minimum of two approvals, **When** Sofia approves twice, or belongs to two reviewer teams, **Then** only one approval is counted.
6. **Given** a user with write access who is not a configured reviewer, **When** they try to approve, **Then** the attempt is refused. This includes repository admins.
7. **Given** a held deployment, **When** any eligible reviewer rejects it, **Then** the job fails without running and later approvals have no effect.
8. **Given** a run with `staging` and `production` jobs, **When** `staging` is approved, **Then** `production` still needs its own approval.
9. **Given** Sofia approved one of two required approvals, **When** Sofia loses write access or is removed as a reviewer before the second, **Then** that approval no longer counts.
10. **Given** a held deployment, **When** a workflow job tries to approve it with its automatic job token, **Then** the attempt is refused.

---

### User Story 3 - Answer "who approved this, and what did it deploy?" (Priority: P1, Phase A)

Mina, an auditor, looks at the quarter's production deployments using only the audit log. For each she can see who requested it, who approved it, the exact commit, and the result. She can also confirm that the entries were not altered.

**Why this priority**: Auditors ask for exactly this, and it cannot be added retroactively for deployments that already happened.

**Independent Test**: Run deployments that are approved, rejected, timed out and failed. Reconstruct each from the audit log alone, then alter and delete stored entries and check that verification reports it.

**Acceptance Scenarios**:

1. **Given** a completed `production` deployment, **When** Mina filters the log by `actions:environment`, **Then** she can follow it from request through each decision and release to the result, each with actor, environment, repository, commit and time.
2. **Given** a deployment released three months ago, **When** Mina looks for it on an instance with default settings, **Then** its entries are still present.
3. **Given** recorded environment entries, **When** one is altered, removed or reordered in storage, **Then** verification reports the discrepancy and where it is.
4. **Given** the audit log cannot be written, **When** Sofia approves a deployment, **Then** the approval does not take effect and Sofia is told why.
5. **Given** Ravi lowers the required approvals from two to one, **When** Mina reads the log, **Then** she sees who made the change, when, and the old and new values.
6. **Given** a run, environment, user or repository was deleted, **When** Mina reads earlier entries, **Then** they still name what was involved.
7. **Given** audit recording is disabled on the instance, **When** an operator enables environments, **Then** the feature stays off and the operator is told that audit recording is required.

---

### User Story 4 - Limit which branches deploy, and enforce a soak window (Priority: P2, Phase A)

Ravi allows only `main` and `release/*` to deploy to `production`, and requires a ten-minute wait. A run from a feature branch is refused immediately. A run from `main` waits out the window.

**Why this priority**: Without a branch policy, anyone with write access can push a branch whose modified workflow targets `production`. It depends on Story 1.

**Independent Test**: Trigger the same workflow from allowed and disallowed refs and check the outcome and start time.

**Acceptance Scenarios**:

1. **Given** only `main` is allowed, **When** a run on `feature/x` reaches the job, **Then** the job fails with an explanation, receives no secrets, and notifies no reviewers.
2. **Given** only branch `main` is allowed, **When** a run is for a tag named `main`, or for a pull request whose source branch is named `main`, **Then** it is refused.
3. **Given** a ten-minute wait timer and one required approval, **When** Sofia approves after two minutes, **Then** the job is released no earlier than ten minutes after the hold began.
4. **Given** a wait timer and no reviewers, **When** the timer elapses, **Then** the job is released without human action, even if Gitea restarted during the wait.
5. **Given** Ravi allows `release/*` and no branch protection covers it, **When** the policy is saved, **Then** Ravi is warned that anyone with write access can create a matching branch.

---

### User Story 5 - Re-run a flaky deployment without waking the approver (Priority: P2, Phase A)

An approved production deployment fails on a network error. Dana re-runs the failed job and it proceeds on the existing approval. The approval cannot be reused later to redeploy old code or repeat a successful deployment.

**Why this priority**: It keeps the gate tolerable in daily use, but the unrestricted form would let one approval authorise unlimited future deployments.

**Independent Test**: Approve a deployment, make it fail, and re-run it within and outside each limit in FR-033.

**Acceptance Scenarios**:

1. **Given** an approved deployment failed an hour ago and nothing else has changed, **When** Dana re-runs the failed job, **Then** it proceeds without a new approval and the audit log links it to the original approval.
2. **Given** an approved deployment succeeded, **When** anyone re-runs it, **Then** a new approval is required.
3. **Given** a different deployment to the environment has succeeded since the failure, **When** the failed one is re-run, **Then** a new approval is required.
4. **Given** more than 24 hours have passed since the approval, **When** the failed job is re-run, **Then** a new approval is required.
5. **Given** a rejected, expired or never-approved deployment, **When** it is re-run, **Then** it is held again.
6. **Given** a fork pull request run awaiting the existing "approve and run" step, **When** that step is approved or the run is re-run, **Then** this never counts as an environment approval.

---

### User Story 6 - Clear a batch of approvals after a release meeting (Priority: P2, Phase A)

After a release meeting, Sofia opens the environment's page, reviews the held deployments, selects several and approves them together.

**Why this priority**: Teams asked for it, but single approvals already deliver the core value.

**Independent Test**: Hold several deployments, one requested by the reviewer, approve them all together, and check each outcome.

**Acceptance Scenarios**:

1. **Given** four held deployments, **When** Sofia selects three and approves, **Then** those three each get their own recorded approval and the fourth is unchanged.
2. **Given** a selection including a deployment Sofia requested, **When** the batch is approved, **Then** that one is refused, the others succeed, and the result is shown for each.
3. **Given** a new deployment arrives after Sofia loaded the page, **When** the selection is submitted, **Then** the new deployment is not approved.
4. **Given** a submission containing a deployment from another repository or environment, **When** it is processed, **Then** that deployment is not affected.

---

### User Story 7 - Let a change-management system decide (Priority: P3, Phase B)

Aether Payments configures an external gate on `production`. When a deployment reaches it, Gitea notifies their change-approval service and holds the job. The service later reports its decision for that deployment.

**Why this priority**: Needed by one committed design partner, and scheduled for 1.29.

**Independent Test**: Point a gate at a test receiver and check that only a properly authenticated answer for the right deployment releases it.

**Acceptance Scenarios**:

1. **Given** an environment with a gate, **When** a deployment reaches it, **Then** the external system receives a verifiable request identifying the deployment, run, environment, commit and actor, and the deployment is held.
2. **Given** a held deployment, **When** the external system reports approval with that deployment's credential, **Then** the gate is satisfied and any other rules still apply.
3. **Given** a held deployment, **When** someone sends a decision with only the run ID, or with a missing, wrong, expired or another deployment's credential, **Then** it is refused and nothing changes.
4. **Given** a decision was accepted, **When** the same decision is sent again, **Then** nothing changes. **When** a different decision is sent, **Then** it is refused.
5. **Given** a gate URL pointing at an address the instance's outbound rules do not allow, directly or through a redirect, **When** Gitea would call it, **Then** the call is not made, the deployment stays held, and the cause is shown to repository admins.
6. **Given** the external system is unreachable, **When** delivery attempts are exhausted, **Then** the deployment stays held and a repository admin can resend the request.

---

### User Story 8 - Break glass during an incident (Priority: P3, Phase B)

A fix must ship and no approver is reachable. An instance administrator forces the held deployment to proceed, giving a reason. Everyone affected is told, and the audit log shows exactly what was bypassed.

**Why this priority**: Rarely used. In phase A, repository admins can change the rules instead, which is itself audited.

**Independent Test**: Force a held deployment and check the release, the audit entry, the notifications, and that other deployments in the run stay held.

**Acceptance Scenarios**:

1. **Given** a held deployment, **When** an instance administrator breaks glass with a reason, **Then** only that deployment is released, and the audit log records the administrator, the reason and each unsatisfied rule.
2. **Given** no reason is entered, **When** the administrator submits, **Then** the action is refused.
3. **Given** a user who is not an instance administrator, **When** they attempt break-glass, **Then** it is refused.
4. **Given** break-glass was used, **When** it takes effect, **Then** the environment's reviewers and the repository admins are notified.
5. **Given** a deployment released by break-glass failed, **When** it is re-run, **Then** the rules apply afresh.

---

### User Story 9 - Share one environment across an organisation (Priority: P3, Phase B)

An organisation owner defines `production` once, with its secrets and rules, and makes it available to all or selected repositories.

**Why this priority**: Reduces repeated setup, but no phase A pilot depends on it.

**Independent Test**: Define an organisation environment, target it from included and excluded repositories, and check rules and secrets.

**Acceptance Scenarios**:

1. **Given** an organisation environment available to a repository, **When** a job there targets it, **Then** the organisation's rules apply and its secrets are provided only after release.
2. **Given** a repository that was not selected, **When** a job there names the environment, **Then** it is treated as not existing.
3. **Given** a repository defines an environment with the same name, **When** a job targets that name, **Then** only the repository's environment is used, with none of the organisation environment's secrets or variables.
4. **Given** an inherited environment, **When** a repository admin views it, **Then** they can see its rules but cannot change them.

---

### User Story 10 - Query deployment history (Priority: P3, Phase B)

A release engineer's tooling asks Gitea what was deployed to an environment, by whom it was approved, and with what result.

**Why this priority**: The audit log already answers the question for auditors; this serves automation.

**Independent Test**: Produce deployments with different outcomes and compare the returned history with the audit log.

**Acceptance Scenarios**:

1. **Given** past deployments, **When** history is requested for an environment, **Then** each entry has the commit, environment, requester, approvers or break-glass administrator, times and result.
2. **Given** a user who cannot read the repository's Actions, **When** they request history, **Then** they are refused in the same way as for other Actions data.

---

### Edge Cases

- **Rules change while a deployment is held**: the current rules apply, whether stricter or looser, and are re-evaluated on the change. The change is audited.
- **Environment deleted while a deployment is held or queued**: the deployment fails. It never continues without rules.
- **Too few eligible reviewers**: if a held deployment cannot reach its minimum, for example because the only reviewer is the requester, it stays held, the run page says so, and repository admins are notified.
- **Simultaneous decisions**: an approval and a rejection arriving together produce one final outcome, and a deployment is released at most once.
- **Run cancelled while held**: the hold ends as cancelled. Later approvals, callbacks and timer expiry have no effect.
- **Hold never resolved**: it expires (FR-018).
- **Older deployment approved after a newer one succeeded**: allowed, but the reviewer is warned that it would replace a newer deployment.
- **No comparison available**: on the first deployment, or if the last deployed commit no longer exists, the reviewer is told there is no baseline.
- **Skipped jobs**: a job whose condition is false, or whose prerequisites failed, never becomes a deployment and notifies nobody.
- **Matrix jobs**: each combination is its own deployment. One reviewer action may cover all combinations held at that time and shown to the reviewer.
- **Repository transferred**: repository environments move with it. Teams that no longer have access stop being eligible.
- **Repository forked or created from a template**: environments, secrets and rules are not copied.
- **Existing workflows**: `environment:` is accepted and ignored today. Once the feature is enabled, jobs naming an undefined environment fail until it is defined. Upgrade notes must say so.

## Requirements *(mandatory)*

### Functional Requirements

#### Defining environments (Phase A)

- **FR-001**: Repository admins, and nobody with lesser access, MUST be able to create, edit and delete environments under **Settings → Environments** and through the API.
- **FR-002**: An environment MUST have a name that is unique within its repository ignoring case, at most 255 characters, and cannot be changed after creation. It MAY have an `http` or `https` URL, which is shown with its deployments.
- **FR-003**: An environment MUST be able to hold secrets and variables, under the same naming and size rules as existing Actions secrets and variables.
- **FR-004**: Environment secret values MUST be write-only: they can be set, replaced and deleted, but never shown or returned to anyone.
- **FR-005**: Workflow jobs using their automatic job token MUST NOT be able to manage environments or their secrets, variables and rules, or to decide deployments.
- **FR-006**: The settings page MUST warn when an environment holds secrets but has no rules, since anyone who can push a workflow can then use them.

#### Targeting an environment (Phase A)

- **FR-007**: A job MUST be able to target one environment by name, using the workflow syntax `environment: <name>` or the equivalent form with `name` and `url`. An expression used as the name MUST be resolved once, before rules are evaluated, and MUST NOT change afterwards.
- **FR-008**: Any workflow in the repository MAY name any of its environments. Access MUST be controlled by the environment's rules, never by the workflow's content.
- **FR-009**: A job naming an environment that cannot be resolved MUST fail with a clear message. Environments MUST NOT be created automatically.
- **FR-010**: Environment secrets and variables MUST be provided only to a job that targets the environment, and only once all of its rules are satisfied. Anything evaluated before release MUST NOT use environment variables or secrets.
- **FR-011**: Environment values MUST take precedence over repository, organisation and instance values of the same name.
- **FR-012**: Runs that Gitea treats as coming from a fork or an untrusted user MUST NOT deploy to an environment. A job naming one MUST fail without a hold or notification. This does not affect events that run the base repository's own workflow, to which the normal rules apply.
- **FR-013**: For a job in a reusable workflow, the environment MUST be resolved in the repository where the run takes place. Callers MUST NOT be able to receive or forward environment secrets.
- **FR-014**: Environment secret values MUST be masked in job logs like other Actions secrets.

#### Holding and releasing (Phase A)

- **FR-015**: Rules MUST be evaluated per deployment. The branch policy is checked first and fails the job if not met. All other rules are then evaluated in parallel, and all MUST be satisfied before release.
- **FR-016**: A held deployment MUST show as `awaiting_approval` on the job, with the state of each rule visible to anyone who can read the repository's Actions. Jobs in the run that do not depend on it MUST continue.
- **FR-017**: A held deployment MUST NOT occupy a runner, and MUST NOT be ended by the existing clean-up of abandoned jobs.
- **FR-018**: A deployment still held 30 days after its wait timer elapsed, or after the hold began if there is no timer, MUST expire and fail.
- **FR-019**: Any error or missing information while evaluating rules MUST leave the deployment held or fail it, never release it.

#### Required reviewers (Phase A)

- **FR-020**: An environment MUST be able to name users and teams as reviewers with a minimum number of approvals (default 1). A minimum higher than the number of distinct people currently eligible MUST be refused on saving.
- **FR-021**: The requester of a deployment MUST NOT be able to approve it, and there is no setting to allow it. The requester is everyone in this list:
  - the person who triggered the run;
  - the person who re-ran the job;
  - if another run triggered this one, the requester of that run;
  - for a scheduled run, the person whose push produced the deployed commit, where Gitea knows it.
- **FR-022**: If no human requester can be determined, the run page and audit entries MUST say so, and any eligible reviewer may approve.
- **FR-023**: Only a configured reviewer with write access to the repository's Actions MAY approve or reject. Eligibility MUST be checked at the decision and again at release. Approvals from people no longer eligible MUST NOT count.
- **FR-024**: Each person MUST count at most once per deployment.
- **FR-025**: One rejection by an eligible reviewer MUST end the deployment as failed. The requester cannot reject, but can cancel the run as today.
- **FR-026**: A decision MUST apply only to the specific deployments shown to the reviewer: the job, attempt, environment and commit. It MUST NOT carry to other environments, or to jobs that reach the environment later.
- **FR-027**: Before deciding, a reviewer MUST be able to see the requester, commit, ref, workflow and the workflow's source, and the changes since the last successful deployment to the environment, including workflow changes. Code MUST be shown only to reviewers who may read it.
- **FR-028**: Eligible reviewers other than the requester MUST be notified when a deployment is held, through Gitea's existing notification channels and preferences.
- **FR-029**: Reviewers MUST be able to decide several selected deployments at once from the environment's page. Each MUST be checked, decided and recorded separately, with a result reported for each.

#### Wait timers, branch policy and re-runs (Phase A)

- **FR-030**: An environment MUST support a wait timer of 1 minute to 30 days, counted from the start of the hold, that survives restarts.
- **FR-031**: An environment MUST support a list of allowed branch patterns and a separate list of allowed tag patterns, using the pattern syntax of existing branch and tag protection. With no patterns, any ref is allowed. With any pattern, everything else is refused, including pull request refs.
- **FR-032**: When a pattern can match branches or tags that are not protected, the settings page MUST warn the admin.
- **FR-033**: Re-running a deployment MUST reuse its approvals only if all of these hold; otherwise it is held for new approval:
  - the earlier deployment was released through approvals and then failed or was cancelled while running;
  - the commit, environment, job and resolved workflow content are the same;
  - no other deployment to the environment has succeeded since;
  - no more than 24 hours have passed since the last counted approval of the original deployment;
  - those approvals satisfy the environment's current reviewer rule, including eligibility.
- **FR-034**: For a reused approval, independence is judged against the original requester, so an approver may re-run a failed deployment they approved. The branch policy MUST be checked again. An elapsed wait timer is not repeated. An external gate MUST be asked again.
- **FR-035**: The existing approval step for fork pull requests, and the act of re-running, MUST never satisfy an environment rule.

#### Audit trail (Phase A, with Phase B events added in Phase B)

- **FR-036**: These events MUST be recorded in the audit log under the `actions:environment` family:
  - environment created, updated or deleted, and rules changed, with old and new values;
  - secret or variable added, updated or removed, by name and never with a secret's value;
  - deployment requested, held, approved, rejected, released, refused by policy, expired, cancelled and completed with its result;
  - gate requested, gate decided and break-glass used (Phase B).
- **FR-037**: Each entry MUST record the actor, including any impersonating admin, the environment, repository and timestamp. Entries about a deployment MUST also record the commit SHA, ref, workflow, run, job and attempt. Release entries MUST name every approval or bypass relied upon. System-driven events MUST be identified as such.
- **FR-038**: A decision, release or configuration change MUST NOT take effect unless its audit entry is stored. A completion entry that cannot be stored MUST be retried until it is.
- **FR-039**: Alteration, removal or reordering of stored environment entries MUST be detectable, including by someone who can write to the database but does not hold the instance's secret keys. Instance administrators MUST be able to run a verification that locates the first discrepancy. Removal under the retention policy MUST NOT be reported as tampering.
- **FR-040**: Environment entries MUST be kept for at least 365 days by default, independently of the general audit retention period, and operators MUST be able to change this.
- **FR-041**: Entries MUST remain complete and readable after the run, environment, user or repository they mention is deleted.

#### API and rollout (Phase A)

- **FR-042**: Environments, their rules, variables and secret names, and pending approvals MUST be available under `/repos/{owner}/{repo}/environments`. Approving or rejecting MUST be a `POST` on the run's deployment resource. The API MUST enforce the same permissions and rules as the web interface.
- **FR-043**: Secret names and gate configuration MUST be visible only to repository admins.
- **FR-044**: The feature MUST be controlled by the instance setting `[actions] ENVIRONMENTS`, off by default. It MUST stay off, with a clear message to the operator, if audit recording is disabled.
- **FR-045**: While the feature is off, no environment secrets or variables are provided, held deployments stay held, and jobs naming an environment that is already defined MUST fail rather than run without its rules. Other workflows MUST behave as they do today.

#### External gates (Phase B)

- **FR-046**: Repository admins MUST be able to configure one external gate per environment, with a URL and a signing secret that is write-only once saved.
- **FR-047**: When a deployment is held, Gitea MUST send the gate a `POST` with the deployment, run, environment, commit and actor. The request MUST be signed so the receiver can verify its origin and integrity.
- **FR-048**: Gate requests MUST follow the instance's outbound host restrictions for every address contacted, including redirects. There is no exemption. Response content from the gate MUST NOT be shown to users.
- **FR-049**: The callback at `/-/deployments/callback` MUST require an unguessable credential issued for that one deployment. A run ID alone MUST NOT be sufficient. Credentials MUST NOT be sent in the URL, and MUST stop working once the deployment is decided, cancelled or expired.
- **FR-050**: The callback MUST accept only `POST`, and refusals MUST NOT reveal whether a run or deployment exists. Repeating an accepted decision has no effect, and a conflicting one MUST be refused.
- **FR-051**: Gate approval MUST satisfy only the gate rule and never count as a reviewer's approval. Gate rejection MUST fail the deployment.
- **FR-052**: Failed gate requests MUST be retried a limited number of times. The deployment then stays held, the failure is visible to repository admins, and they can resend it.

#### Break-glass (Phase B)

- **FR-053**: Instance administrators, and nobody else, MUST be able to release one held deployment, bypassing its unsatisfied rules. It MUST NOT affect other deployments in the run, or apply to deployments refused by branch policy, rejected, expired or cancelled.
- **FR-054**: Break-glass MUST require a written reason and explicit confirmation in the web interface. It MUST be recorded with the administrator, reason and rules bypassed, and shown on the run page and in deployment history.
- **FR-055**: Break-glass MUST notify the environment's reviewers and the repository admins. It MUST NOT carry over to a re-run.

#### Organisation environments and history (Phase B)

- **FR-056**: Organisation owners MUST be able to define environments available to all repositories of the organisation (default) or to selected ones. Repository admins can see their rules but not change them.
- **FR-057**: A repository environment MUST fully replace an organisation environment of the same name. Secrets, variables and rules MUST never be merged between the two. Audit entries and run pages MUST show which level was used.
- **FR-058**: For organisation environments, reviewers MUST also have write access to Actions in the repository being deployed. Reuse of approvals and "last successful deployment" MUST be judged per repository.
- **FR-059**: Deployment history MUST be available through the API to anyone who can read the repository's Actions, with the commit, environment, requester, approvers or break-glass administrator, times and result. It MUST survive deletion of the run.

### Key Entities

- **Environment**: name, optional URL, owning repository or organisation, and protection rules. Has many secrets, variables and deployments.
- **Environment secret / variable**: a named value belonging to one environment. Secret values cannot be read back.
- **Protection rules**: reviewers and minimum approvals, wait timer, allowed branch and tag patterns, external gate.
- **Deployment**: one job attempt against one environment. Has a commit, ref, requester, state (held, released, running, succeeded, failed, rejected, refused, expired, cancelled), times, and how it was released.
- **Approval decision**: one reviewer's approval or rejection of one deployment, with time and optional comment.
- **Gate request**: the exchange with an external system for one deployment, with delivery state, credential validity and decision.
- **Environment audit entry**: a tamper-evident record of one event, readable without the objects it mentions.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In testing across all trigger types, zero environment secrets reach a job that does not target the environment or has unsatisfied rules.
- **SC-002**: For every deployment to an environment with rules, an auditor using only the audit log can name the requester, the approvers or bypassing administrator, the commit and the result, in under 2 minutes.
- **SC-003**: 100% of releases from environments with a reviewer rule have the required number of approvals from people other than the requester, a valid reused approval, or a break-glass record.
- **SC-004**: 100% of single-entry alterations, deletions and reorderings of environment audit entries made in testing are detected by verification.
- **SC-005**: A repository admin can set up a `production` environment with a secret, two reviewers and a branch policy in under 5 minutes without documentation.
- **SC-006**: Reviewers are notified within 1 minute of a deployment being held, and a job becomes available to runners within 1 minute of its last rule being satisfied.
- **SC-007**: A reviewer can review and approve a batch of 10 held deployments in one submission.
- **SC-008**: Re-running a failed deployment within the limits of FR-033 needs no reviewer action, and every re-run outside them is held.
- **SC-009**: Zero forged, replayed or misdirected gate decisions in testing change the state of a deployment.
- **SC-010**: With the feature off and no environments defined, existing workflows behave exactly as before.
- **SC-011**: Within one quarter of enabling the feature, at least 90% of production deployments in pilot repositories that define `production` pass through at least one rule.

## Assumptions

### Departures from the PRD

The PRD's goals conflict with some of its detailed requirements. Where they do, this specification follows the goals, mainly G3 (complete, tamper-evident audit) and G6 (no new way to escalate). Product and the scheduled security review should confirm these.

| PRD statement | This specification | Reason |
|---|---|---|
| §6.5: the callback identifies the deployment by run ID and decision only | Requires a credential per deployment, by `POST`, never in the URL (FR-049, FR-050) | Run IDs are visible and guessable, so anyone could approve any deployment |
| §6.5: the gate URL is exempt from the outbound host allow-list | No exemption (FR-048) | Otherwise any repository admin could make the server call internal systems. Operators can allow an internal change-management host |
| §6.4: re-running an approved run never asks again | Reuse is limited (FR-033) | Otherwise one approval lets any writer redeploy old code indefinitely |
| §6.3: any reviewer may approve, and approvals are recorded against the run | The requester is excluded, and approvals are per deployment (FR-021, FR-026) | G6 requires independent review, and a `staging` approval must not release `production` |
| §6.3: "any reviewer with write access" | Must be both a configured reviewer and have write access (FR-023) | Clarifies ambiguous wording |
| §6.6: break-glass acts on the run, and is missing from the list of audited events | Acts on one deployment, needs a reason, is audited and announced (FR-053 to FR-055) | G3, and the audit metric in §8 expects a break-glass record |
| §6.6: events are "written to the audit log" | Recording is mandatory, tamper-evident and kept at least 365 days (FR-038 to FR-040, FR-044) | The current audit log is off by default, ignores write failures, keeps 30 days and has no tamper detection, which would not serve a quarterly auditor |
| §6.2: any job may use any environment | Kept, but fork runs are refused, and admins are warned about environments and patterns that give little protection (FR-006, FR-012, FR-032) | Anyone with write access can edit a workflow, so the rules are the only protection |

### Answers to the PRD's open questions

- **Are secrets viewable?** No, write-only, matching existing Actions secrets.
- **OIDC environment claims?** Not in this specification; proposed as separate 1.29 work. Until then, documentation must say that OIDC tokens do not show which environment a job targeted, so external systems must not rely on them to separate environments.
- **Reviewer removed mid-approval?** Their approval stops counting, and the minimum is unchanged (FR-023).

### Defaults chosen

- Limits not given in the PRD: 24-hour approval reuse, 30-day hold expiry, 30-day maximum wait timer, 365-day audit retention. The wait timer limit matches GitHub's.
- One rejection is final for that deployment. Trying again requires a re-run and new approvals.
- Undefined environments fail rather than being created automatically. This favours safety over convenience, because a mistyped name would otherwise run without rules.
- Repository admins are trusted to configure rules and could loosen them to release a deployment. This is not prevented, but it is always audited.

### Dependencies and scope

- Builds on existing Actions secrets, variables, re-runs, notifications, permissions, audit log and outbound host restrictions.
- Access to view the audit log is unchanged. Mina is given access, or an export, by someone who already has it.
- Environment secrets are only as isolated as the runner. Keeping other jobs away from a runner used for production is the operator's responsibility and must be documented.
- Out of scope: progressive or canary helpers and richer deployment views (1.30), deployment orchestration, automated rollback, infrastructure provisioning, and a change-management product.

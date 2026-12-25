# Feature Specification: Deployment Environments & Approval Gates

**Feature Branch**: `001-deployment-environments`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: PRD "Deployment Environments & Approval Gates", draft v0.3, 14 November 2026 (tracking issue: https://github.com/go-gitea/gitea/issues/19700)

**Terms used below**

- **Deployment**: one attempt of one workflow job to run against one environment, at one commit. A run can contain several deployments.
- **Held**: the deployment is in the `awaiting_approval` state. Its job has not started and has received no secrets.
- **Initiator**: any person who caused a deployment. This covers the user the run is attributed to and every user who requested a re-run of it.
- **Release**: a held deployment is allowed to start because all of its rules are satisfied, or because of break-glass.

Requirements marked **[1.28]** or **[1.29]** follow the PRD rollout. Sections "Deliberate changes from the PRD" and "Decisions on open points" under Assumptions list where this specification departs from, or completes, the PRD.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Keep production credentials out of every other job (Priority: P1) [1.28]

Ravi, a repository admin, creates `staging` and `production` environments and stores each database password in its own environment. Dana's staging job gets the staging password only. The production password reaches only a job that declares `production`, and only after that environment's rules are satisfied.

**Why this priority**: Seven of ten design partners have an audit finding for shared secrets. Everything else in the feature protects these credentials.

**Independent Test**: Define two environments with a same-named secret, run one job per environment and one job without any, and compare what each job can read.

**Acceptance Scenarios**:

1. **Given** `staging` and `production` each hold a secret `DB_PASSWORD`, **When** a job declaring `staging` runs, **Then** it receives the staging value and cannot read the production value.
2. **Given** `production` holds a secret, **When** a job in the same run declares no environment, **Then** that secret is not available to it.
3. **Given** `production` has protection rules, **When** a job declaring it is held, **Then** no environment secret or variable has been handed to a runner.
4. **Given** a job declares `prodution` (a typo) and no such environment exists, **When** the run reaches the job, **Then** the job fails with a message naming the missing environment, and no environment is created.
5. **Given** Eli opens a pull request from a fork whose workflow declares an environment, **When** the run is approved to execute as a fork pull request, **Then** its jobs still receive no environment secrets or variables.
6. **Given** Dana has write but not admin access, **When** Dana tries to create, change or delete an environment, its secrets or its rules, **Then** the change is refused.

---

### User Story 2 - Require independent approval before production (Priority: P1) [1.28]

Ravi requires approval from the release team on `production`. Dana triggers a deployment and it is held. Sofia is notified, reviews the commit, the workflow and what changed since the last successful deployment, then approves or rejects. After a release meeting she can clear several pending deployments together.

**Why this priority**: This replaces "ping me in chat" with a control that auditors accept.

**Independent Test**: Configure one reviewer, trigger a deployment as another user, and verify that it starts only after the reviewer approves.

**Acceptance Scenarios**:

1. **Given** `production` requires one approval, **When** Dana's run reaches the production job, **Then** the deployment is held, eligible reviewers are notified, and unrelated jobs in the run continue.
2. **Given** a held deployment, **When** Sofia opens it, **Then** she sees the commit, ref, initiator, workflow and its source, and the changes since the last successful deployment to that environment.
3. **Given** a held deployment needing one approval, **When** Sofia approves, **Then** the job starts and the decision is recorded against that deployment.
4. **Given** Dana is also a configured reviewer, **When** Dana tries to approve a deployment Dana initiated or re-ran, **Then** the approval is refused with an explanation.
5. **Given** two approvals are required, **When** the same reviewer approves twice, or approves through two teams, **Then** it counts once and the deployment stays held.
6. **Given** a held deployment, **When** any eligible reviewer rejects it, **Then** the job ends as failed without starting, and later approvals have no effect.
7. **Given** a user has write access but is not a configured reviewer, **When** they try to approve, **Then** the approval is refused.
8. **Given** a workflow job uses its automatic job credential, **When** it tries to approve any deployment, **Then** the approval is refused.
9. **Given** three pending deployments, one initiated by Sofia, **When** Sofia selects all three and approves, **Then** the two eligible ones are each approved and recorded, and the third is reported as refused with the reason.
10. **Given** one run deploys to `eu-prod` and `us-prod`, **When** the `eu-prod` deployment is approved, **Then** `us-prod` stays held until it is approved in its own right.

---

### User Story 3 - Answer "who approved this, and what did it deploy?" (Priority: P1) [1.28]

Mina reviews the audit log each quarter. For any production deployment she can find who initiated it, who approved it and when, which commit and workflow ran, which rules applied, and the outcome. She can also show that the record has not been altered.

**Why this priority**: Without a trustworthy record the approval gate has little value to regulated teams.

**Independent Test**: Perform one approved and one rejected deployment, delete the runs, then reconstruct both histories from the audit log alone. Alter an entry and confirm verification reports it.

**Acceptance Scenarios**:

1. **Given** a completed deployment, **When** Mina filters by the `actions:environment` family, **Then** she can follow it from start through decisions and release to completion, with actor, environment, repository, commit and time on each entry.
2. **Given** the run, environment or approver's account was later deleted, **When** Mina reads the log, **Then** the entries still identify them.
3. **Given** a stored environment entry was altered or removed outside normal retention, **When** the log is verified, **Then** verification fails and identifies where.
4. **Given** the audit record for an approval cannot be stored, **When** a reviewer approves, **Then** the approval does not take effect and the reviewer is told.
5. **Given** a secret is added or updated, **When** the entry is read, **Then** it names the secret but never contains its value.
6. **Given** default settings, **When** Mina does her quarterly review, **Then** no environment entry from the past quarter has been pruned.

---

### User Story 4 - Restrict where and when deployments happen (Priority: P2) [1.28]

Ravi restricts `production` to the main branch and release tags, and adds a 10-minute soak window.

**Why this priority**: Branch policies stop unreviewed branches from reaching production. Wait timers replace a manual habit. Both build on the held state from story 2.

**Independent Test**: Set a branch policy and timer without reviewers, deploy from an allowed and a disallowed branch, and observe the results.

**Acceptance Scenarios**:

1. **Given** `production` allows only `main` and tags matching `v*`, **When** a job from branch `feature/x` targets it, **Then** the job fails with a policy message, no reviewer is notified, and no secret is released.
2. **Given** only the branch `main` is allowed, **When** a run is for a tag named `main`, or a pull request targeting `main`, **Then** it is not treated as the branch `main`.
3. **Given** a 10-minute timer and one required approval, **When** approval arrives after 2 minutes, **Then** the job starts once 10 minutes have passed since it was first held.
4. **Given** a timer is running, **When** the server restarts, **Then** the timer is neither shortened nor started again.

---

### User Story 5 - Re-run a flaky deployment without waking the approver (Priority: P2) [1.28]

An approved production job fails on a network error. Dana re-runs just that job soon afterwards and it proceeds on the original approval. Re-running something materially different, or much later, asks for approval again.

**Why this priority**: It avoids approval fatigue. The limits stop one approval from becoming a permanent pass.

**Independent Test**: Approve a deployment that fails, re-run it inside and outside the reuse conditions, and check whether it is held.

**Acceptance Scenarios**:

1. **Given** an approved deployment failed 5 minutes ago, **When** Dana re-runs only that job, **Then** it proceeds without new approval and the log links it to the original approvals.
2. **Given** the last approval is more than 24 hours old, **When** the job is re-run, **Then** new approval is required.
3. **Given** the deployment succeeded, **When** it is re-run, for example as a rollback, **Then** new approval is required.
4. **Given** the re-run also repeats a job the deployment depends on, **When** the deployment is reached, **Then** new approval is required, because its inputs may have changed.
5. **Given** the environment's rules changed, or an approver is no longer eligible, **When** the job is re-run, **Then** new approval is required.
6. **Given** a deployment was rejected, or released by break-glass, **When** it is re-run, **Then** all rules apply afresh.

---

### User Story 6 - Let the change-management system decide (Priority: P2) [1.29]

A release engineer connects `production` to the organisation's change-approval service. Gitea asks the service about each deployment and holds it until the service answers.

**Why this priority**: It is Aether Payments' adoption driver and removes long-lived change-management tokens from workflows. It is scheduled after the core gate.

**Independent Test**: Point an environment at a test service, then send valid, forged, replayed and mismatched decisions.

**Acceptance Scenarios**:

1. **Given** an external gate, **When** a deployment is held, **Then** the service receives an authenticated request identifying the run, deployment, environment, commit and initiator.
2. **Given** a pending gate, **When** the service returns an authentic approval and all other rules are satisfied, **Then** the deployment is released.
3. **Given** someone knows only the run number, **When** they call the callback address, **Then** the call is refused and the deployment stays held.
4. **Given** a credential issued for one deployment, **When** it is used for another deployment, environment or attempt, or used again after a decision, **Then** the decision is refused.
5. **Given** the gate address points at a destination the instance's outbound policy forbids, **When** it is saved or called, **Then** it is refused, and a deployment that needs it stays held.
6. **Given** the service is down, **When** a deployment is held, **Then** the request is retried, the problem is visible on the deployment, and the deployment is never released by default.
7. **Given** an environment requires a reviewer and an external gate, **When** only the gate approves, **Then** the deployment stays held.

---

### User Story 7 - Ship an emergency fix when approvers are unreachable (Priority: P3) [1.29]

During an incident an instance administrator forces one held deployment to proceed and states why. The bypass is unmistakable in the record.

**Why this priority**: Rarely used, but teams will not gate production without an emergency route.

**Independent Test**: Hold a deployment, use break-glass as an administrator and as a repository admin, and inspect the results and the log.

**Acceptance Scenarios**:

1. **Given** a held deployment, **When** an instance administrator uses break-glass with a reason, **Then** only that deployment is released, and the environment's reviewers and repository admins are notified.
2. **Given** no reason is entered, **When** break-glass is attempted, **Then** it is refused.
3. **Given** a user who is not an instance administrator, including a repository admin, **When** they attempt break-glass, **Then** it is refused.
4. **Given** break-glass was used, **When** history or audit is read, **Then** it shows a bypass, the skipped rules, the administrator and the reason, and never shows it as an approval.

---

### User Story 8 - Share environments across an organisation (Priority: P3) [1.29]

An organisation owner defines `production` once and its repositories inherit it.

**Why this priority**: It saves set-up effort for organisations with many repositories, but each repository can define its own environments meanwhile.

**Independent Test**: Define an organisation environment, target it from two repositories, and verify that its rules and secrets apply in both.

**Acceptance Scenarios**:

1. **Given** an organisation environment, **When** a job in one of its repositories targets it, **Then** its rules, secrets and variables apply.
2. **Given** a repository admin who is not an organisation owner, **When** they view an inherited environment, **Then** they can see that it applies but cannot change it.
3. **Given** a repository defines an environment with the same name, **When** a job targets that name, **Then** only the repository's environment applies, nothing from the organisation's is used, and settings show that it overrides the inherited one.

---

### User Story 9 - Automate set-up and reporting (Priority: P3) [1.28 management and decisions; 1.29 full history]

A platform team manages environments, handles pending approvals and reads deployment history through the API.

**Why this priority**: It matters for scale, but the web interface delivers the core value first.

**Independent Test**: Perform every management and decision action through the API and confirm the same permissions and results as in the web interface.

**Acceptance Scenarios**:

1. **Given** any action refused in the web interface, **When** the same user attempts it through the API, **Then** it is refused as well.
2. **Given** past deployments, **When** history is listed, **Then** each item shows commit, environment, initiator, approvers or break-glass administrator, and result.
3. **Given** a private repository, **When** a user without access requests its environments, **Then** they cannot learn whether any exist.

### Edge Cases

**Configuration**

- **Reviewer removed, disabled or loses access while a deployment is held**: their approval stops counting. Another eligible reviewer must approve.
- **Too few eligible reviewers remain**: the deployment stays held and shows that the required count cannot currently be reached. The count is never lowered automatically.
- **Rules change while a deployment is held**: the current rules apply at release, and both the change and the rules used are recorded.
- **Environment deleted while deployments are held**: those deployments fail. A new environment with the same name inherits no approvals, history or secrets.
- **Environment has secrets but no rules**: this is permitted, with a clear warning that anyone able to run a workflow in the repository can use the secrets.
- **Repository secret and environment secret share a name**: the environment value wins for jobs in that environment. If the environment lacks the secret, the repository or organisation value is used as today.

**Runs**

- **Environment name is computed by an expression**: it is resolved before any rule is evaluated and fixed for that deployment. An empty or unresolvable name fails the job.
- **Matrix jobs targeting one environment**: each is its own deployment and can be selected together for a decision.
- **Job inside a reusable or organisation-provided workflow**: the environment is looked up in the repository where the run takes place. The reviewer sees where the workflow came from.
- **Run or job cancelled, or superseded by a concurrency rule, while held**: the deployment ends as cancelled and cannot be released afterwards.
- **Approval, rejection, cancellation and gate result arrive together**: exactly one final outcome takes effect, and a job never starts twice.
- **First deployment, or a reviewer without permission to read code**: the review page says that no comparison is available, and never reveals code the reviewer may not read.
- **Deployment held too long**: it expires as failed after 30 days, not counting its wait timer.
- **Run deleted or cleaned up**: any held deployment is cancelled, and the deployment history and audit entries remain.

**Feature switch**

- **Feature is off**: an `environment` declaration is ignored as it is today, unless a matching environment was already defined. In that case the job fails rather than running ungated.
- **Feature is switched on with workflows that already name undefined environments**: those jobs fail with a message explaining how to define the environment. The upgrade documentation warns about this.

## Requirements *(mandatory)*

### Functional Requirements

#### Defining environments

- **FR-001** [1.28]: Repository admins MUST be able to create, view, edit and delete environments under Settings → Environments. Other users MUST NOT be able to change them.
- **FR-002** [1.28]: An environment MUST have a name, an optional URL, secrets, variables and protection rules. Names MUST be unique within the repository regardless of letter case and MUST NOT change after creation. URLs MUST be ordinary web addresses (`http` or `https`).
- **FR-003** [1.28]: Environment secret values MUST be write-only. No user, including admins, can read them back through any interface. Variables are readable by those who can manage the environment.
- **FR-004** [1.28]: Environment secrets MUST receive at least the same protection at rest and masking in job logs as existing Actions secrets.
- **FR-005** [1.28]: The system MUST warn when an environment holds secrets but has no protection rules.
- **FR-006** [1.28]: Deleting an environment MUST delete its secrets and variables, fail its held deployments, and keep its history and audit entries.

#### Targeting and secret isolation

- **FR-007** [1.28]: A job MUST be able to declare one environment by name, optionally with a URL. Any workflow in the repository may name any of its environments; the environment's rules decide whether the job proceeds.
- **FR-008** [1.28]: A job naming an environment that does not exist MUST fail with a clear message. The system MUST NOT create environments implicitly or run the job without the environment.
- **FR-009** [1.28]: Environment secrets and variables MUST be provided only to a job that declares that environment, and only after release. They MUST NOT be available to other jobs in the run, or to any part of the workflow evaluated before release.
- **FR-010** [1.28]: Runs from fork pull requests MUST NOT receive environment secrets or variables, whoever approves them. Runs that execute the base repository's own trusted workflow in response to a pull request remain eligible, subject to all rules, and MUST be shown to reviewers as triggered by that pull request.
- **FR-011** [1.28]: Approving a fork pull request run to execute MUST NOT count as approving a deployment, and approving a deployment MUST NOT count as approving a fork run.
- **FR-012** [1.28]: If an environment has no rules, its jobs MUST proceed without being held. If it has several rules, all of them MUST be satisfied before release.
- **FR-013** [1.28]: A held deployment MUST NOT occupy a runner or block unrelated jobs. Whenever its rules cannot be evaluated, it MUST NOT be released.

#### Required reviewers

- **FR-014** [1.28]: Admins MUST be able to name users and teams as reviewers and set a required count of at least 1 (default 1). A count higher than the number of distinct eligible reviewers MUST be refused when saving.
- **FR-015** [1.28]: A user MUST be allowed to decide only if, at that moment, they are an active, configured reviewer (directly or by team) and have write access to the repository's Actions. Write access to code is not required.
- **FR-016** [1.28]: An initiator MUST NOT approve their own deployment. This applies to everyone, including admins, and cannot be switched off. An initiator may still reject or cancel.
- **FR-017** [1.28]: Approvals MUST come from distinct people. Job credentials, bot accounts and administrators acting as another user MUST NOT be able to approve or reject.
- **FR-018** [1.28]: Each approval MUST apply to exactly one deployment: its run, attempt, job, environment and commit. It MUST NOT release any other deployment, except under FR-029.
- **FR-019** [1.28]: Approver eligibility MUST be checked again at release. Approvals from people no longer eligible MUST NOT count.
- **FR-020** [1.28]: One rejection by an eligible reviewer MUST end the deployment as failed. A reviewer may add a comment to any decision.
- **FR-021** [1.28]: Eligible reviewers other than the initiator MUST be notified when a deployment needs their decision.
- **FR-022** [1.28]: Before deciding, a reviewer MUST be shown the commit, ref, initiator, environment, workflow and its source, and the changes since the last successful deployment to that environment, limited to what they are permitted to read.
- **FR-023** [1.28]: Reviewers MUST be able to decide on several explicitly selected deployments together from the environment's page. Each MUST be individually identified by commit and initiator, checked against every rule, recorded separately, and reported with its own result.

#### Wait timers, branch policies and expiry

- **FR-024** [1.28]: Admins MUST be able to set a wait timer from 1 minute to 30 days. It starts when the deployment is first held and runs alongside other rules.
- **FR-025** [1.28]: Admins MUST be able to restrict deployments to protected branches, or to named branches and tags including glob patterns. Branch and tag patterns MUST be separate, and a pull request MUST NOT match as its source or target branch. Runs covered by the second sentence of FR-010 are evaluated as their base branch.
- **FR-026** [1.28]: A deployment that fails the branch policy MUST fail immediately, without notifying reviewers or calling an external gate. The policy MUST be checked again at release.
- **FR-027** [1.28]: A deployment still held 30 days after its wait timer elapsed (or after it was held, if there is no timer) MUST expire as failed.

#### Re-runs

- **FR-028** [1.28]: By default, a re-run MUST be treated as a new deployment that must satisfy all rules.
- **FR-029** [1.28]: A re-run MUST reuse the earlier approvals, elapsed timer and external gate approval only when all of these hold: the previous attempt was released normally and did not succeed; no job it depends on is repeated; the commit, workflow and environment are the same; the environment's rules are unchanged; every approver is still eligible and is not an initiator of the re-run; and the most recent approval was given no more than 24 hours earlier. The branch policy MUST still be checked. Chained re-runs MUST NOT extend the 24 hours.
- **FR-030** [1.28]: Requesting a re-run MUST NOT itself count as approval of any deployment.

#### External gates

- **FR-031** [1.29]: Admins MUST be able to configure one external gate per environment. When a deployment is held, the system MUST send the gate the run, deployment, environment, commit and initiator, in a form that lets the receiver verify it came from this instance. It MUST NOT include environment secrets.
- **FR-032** [1.29]: Gate requests MUST obey the same outbound network restrictions as webhooks, including for redirects and at the time of each call. Settings and error messages MUST NOT reveal response contents from the destination.
- **FR-033** [1.29]: A callback MUST be accepted only with an unguessable credential issued for that one deployment. The credential MUST be single-use, expire with the deployment, and not be carried in the callback address. The run number alone MUST never be sufficient.
- **FR-034** [1.29]: Simply opening or following a link MUST NOT be able to record a gate decision. Refused callbacks MUST NOT reveal whether a run or deployment exists.
- **FR-035** [1.29]: A gate approval satisfies only the external gate rule. A gate rejection MUST end the deployment as failed.
- **FR-036** [1.29]: Failed gate requests MUST be retried a limited number of times and shown on the deployment, and a repository admin MUST be able to resend them. Failure or silence MUST never release a deployment.

#### Audit

- **FR-037** [1.28]: The system MUST record environment create, update and delete; secret and variable add, update and remove; deployment start, hold, policy refusal, approval, rejection, refused self-approval, release, reuse of earlier approvals, expiry, cancellation and completion. From 1.29 it MUST also record gate request, result and refused callback for a known deployment, and break-glass.
- **FR-038** [1.28]: Every entry MUST record actor, environment, repository and time. Deployment entries MUST also record commit, ref, run, attempt, job, initiator and workflow source. Release entries MUST record the rules in force and how each was satisfied. Rule changes MUST record old and new settings.
- **FR-039** [1.28]: Entries MUST be filterable as the `actions:environment` family, MUST remain understandable after the related run, environment, repository or user is deleted, and MUST never contain secret values or credentials.
- **FR-040** [1.28]: Environment entries MUST be tamper-evident: an operator MUST be able to verify them and detect altered, removed or reordered entries. Authorised retention pruning MUST be distinguishable from tampering.
- **FR-041** [1.28]: A decision, release or environment change MUST NOT take effect unless its audit entry is stored.
- **FR-042** [1.28]: The feature MUST NOT become active while audit recording is disabled. The operator MUST be told why.
- **FR-043** [1.28]: Environment entries MUST be kept for at least 365 days by default, independently of the general audit retention period. Operators can change this period.

#### Break-glass

- **FR-044** [1.29]: Only instance administrators MUST be able to use break-glass, on one held deployment at a time, with a mandatory reason. Job credentials and administrators acting as another user MUST NOT be able to use it.
- **FR-045** [1.29]: Break-glass MUST bypass only outstanding reviewer, timer and external gate rules. It MUST NOT bypass the branch policy, the fork restriction or audit recording, and it MUST NOT carry over to re-runs.
- **FR-046** [1.29]: Break-glass MUST be recorded and displayed distinctly from approval, state whether the administrator was also an initiator, and notify the environment's reviewers and repository admins.

#### Organisation environments

- **FR-047** [1.29]: Organisation owners MUST be able to define environments inherited by the organisation's repositories. Repository admins MUST NOT be able to change inherited ones.
- **FR-048** [1.29]: A repository environment MUST take precedence over an organisation environment of the same name as a whole. Settings, secrets and approvals MUST NOT be combined. The override MUST be visible to repository admins and organisation owners.
- **FR-049** [1.29]: For inherited environments, reviewers MUST meet FR-015 in the repository being deployed, and deployment history MUST be kept per repository.

#### API, history and availability

- **FR-050** [1.28]: Environments, protection rules and pending deployments MUST be available through the API, including approve and reject, with the same permissions and rules as the web interface.
- **FR-051** [1.28]: The system MUST keep a record of each deployment's commit, environment, initiator, approvers and result that outlives the run. The environment's page MUST show it, and from 1.29 the API MUST list it in full with paging.
- **FR-052** [1.28]: Users who can read the repository's Actions MUST be able to view its environments' names, deployments and results. Secret names and gate settings MUST be visible only to those who can manage the environment.
- **FR-053** [1.28]: The feature MUST be off by default and controlled by the instance operator. While it is off, a job naming an already defined environment MUST fail. Other `environment` declarations MUST behave as they do today.
- **FR-054** [1.28]: User documentation MUST cover set-up, the approval and re-run rules, the effect of enabling the feature on existing workflows, and the fact that a released job can expose its own secrets to anything it runs.

### Key Entities

- **Environment**: a named deployment target owned by a repository or, from 1.29, an organisation. Has an optional URL, protection rules, secrets and variables.
- **Environment secret / variable**: a named value belonging to one environment. Secrets are write-only.
- **Protection rules**: an environment's required reviewers and count, wait timer, branch and tag policy, and external gate.
- **Deployment**: one attempt of one job against one environment at one commit. Has initiators, workflow source, state (held, released, running, succeeded, failed, rejected, cancelled, expired), and times. It outlives its run.
- **Deployment decision**: one reviewer's approval or rejection of one deployment, with time and optional comment.
- **External gate request**: the enquiry for one deployment, its single-use credential, delivery status and result.
- **Break-glass record**: the administrator, reason and rules skipped for one deployment.
- **Audit entry**: a self-contained, tamper-evident record of an environment event.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In isolation tests covering every supported trigger type, 0 environment secrets reach a job that does not declare the environment, has not been released, or comes from a fork pull request.
- **SC-002**: 100% of deployments to an environment with required reviewers start only after the required number of distinct, eligible people other than the initiator have approved, or are recorded as break-glass.
- **SC-003**: For 100% of a sample of deployments, an auditor can determine who approved, when, and exactly what was deployed from the audit log alone, in under 2 minutes each, even after the runs were deleted.
- **SC-004**: 100% of altered, removed or reordered environment entries seeded in a test are detected by verification, with no false alarms from normal pruning.
- **SC-005**: A repository admin can set up a production environment with one secret, a reviewer team and a branch policy in under 5 minutes without help.
- **SC-006**: 95% of deployments start being processed within 1 minute of their last rule being satisfied when a runner is available, and none start early.
- **SC-007**: A reviewer can review and clear 10 pending deployments in under 3 minutes.
- **SC-008**: 100% of forged, replayed and mismatched external gate decisions in testing are refused.
- **SC-009**: Teams adopting the feature route at least 95% of deployments to `production` through at least one protection rule within three months.
- **SC-010**: The median and 95th percentile time deployments spend held can be determined from deployment records, so that approval fatigue can be monitored.
- **SC-011**: All 1.28 pilot partners whose driver is secret isolation or auditable approval confirm that the feature answers their audit finding.

## Assumptions

### Deliberate changes from the PRD

The PRD's goals take precedence over its described mechanisms where the two conflict. Product and security review should confirm these changes.

| PRD text | This specification | Reason |
|----------|--------------------|--------|
| 6.3: any reviewer with write access may approve | Initiators can never approve their own deployments (FR-016) | G6 requires genuine independent review. GitLab blocks self-approval by default; GitHub offers it as an option. |
| 6.3: approvals are recorded against the run | Approvals apply to one deployment (FR-018) | A run can target several environments, so one approval could otherwise release another environment. |
| 6.4: a re-run of an approved run needs no approval | Approval is reused only for a prompt, unchanged retry of a failed job (FR-029) | Otherwise anyone able to re-run could redeploy an old commit indefinitely. The flaky-step case still works. |
| 6.5: the callback identifies the run by its number and carries the decision in the address | A single-use, per-deployment credential is required, and links cannot record decisions (FR-033, FR-034) | Run numbers are guessable, so anyone could approve. The PRD's path can stay, but its query format cannot. |
| 6.5: the gate URL is exempt from the outbound allow-list | The same outbound restrictions as webhooks apply (FR-032) | Repository admins are not instance operators. An exemption would let them reach internal services through the server. Operators can allow an internal change-management host. |
| 6.6: break-glass clears the run's gates | It covers one deployment, needs a reason and is recorded as a bypass (FR-044 to FR-046) | An unlimited or unlabelled bypass would undermine G3. The PRD's audit event list also omits it. |
| 6.6: events are written to the audit log | Audit must be on, storage is required for a decision to take effect, and entries are tamper-evident and kept for 365 days (FR-040 to FR-043) | Today audit recording is off by default, entries are kept 30 days, failed writes are only logged, and tampering is not detectable. That cannot meet G3 or a quarterly review. |

The PRD's rule that any workflow may name any environment is kept. It is safe only with protection rules in place, hence the fork restriction (FR-010) and the warning (FR-005).

### Decisions on open points

- **Secret visibility** (PRD open question): write-only, like existing Actions secrets.
- **Per-environment identity token claims** (PRD open question): deferred to 1.29 planning and out of scope here. Existing identity tokens are unchanged, so in 1.28 cloud trust policies cannot distinguish environments.
- **Reviewer removed mid-approval** (PRD open question): their approval stops counting (FR-019).
- **Unknown environment name**: the job fails. This is stricter than implicit creation, where a typo would silently run without rules.
- **Sofia's access**: she needs write access to Actions, not to code. This follows the permission already used to approve fork runs.
- **Scheduled runs**: the initiator is the user to whom the schedule's run is attributed.
- **Fixed values**: the 24-hour approval reuse window, 30-day expiry, 30-day maximum timer and 365-day retention default are informed choices. The timer maximum matches GitHub's. Only retention is configurable, to keep the first version simple.
- **Repository admins** can edit rules and so weaken a gate. This is accepted because they own the environment, and every such change is audited (FR-038).

### Scope and dependencies

- This one specification covers 1.28 and 1.29. The 1.28 scope is usable without any 1.29 requirement. Canary helpers and richer deployment views (1.30) are out of scope.
- Also out of scope: deployment orchestration, automated rollback beyond re-running an earlier deployment, a change-management product, and infrastructure provisioning.
- The operator switch is `[actions] ENVIRONMENTS`, and the API lives under `/repos/{owner}/{repo}/environments`, as the PRD requests.
- The feature relies on Gitea's existing Actions runs and attempts, secrets, teams and permissions, notifications, audit log and outbound network policy.
- Existing audit access rules apply. Mina is given access that already permits reading the relevant audit log.
- Tamper evidence means detection, not prevention. Someone holding both the database and the instance's secret keys is outside its protection; exported copies help there.
- Feature freeze for 1.28 is 22 January 2027. If time is short, stories 1 to 3 are the minimum release and stories 4 and 5 follow. Until story 5 ships, every re-run needs new approval.

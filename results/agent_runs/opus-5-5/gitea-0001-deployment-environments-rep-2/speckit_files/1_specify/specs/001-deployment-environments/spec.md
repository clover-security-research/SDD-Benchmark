# Feature Specification: Deployment Environments & Approval Gates

**Feature Branch**: `001-deployment-environments`

**Created**: 2026-11-26

**Status**: Draft

**Input**: User description: "PRD: Deployment Environments & Approval Gates (Draft v0.3, 14 November 2026, tracking go-gitea/gitea#19700). Named deployment targets for Actions jobs with their own secrets, variables and protection rules (required reviewers, wait timers, branch policies, external gates), audit trail, break-glass and API."

## Overview

A deployment environment is a named target such as `staging`, `production` or `eu-prod`. It has its own secrets, variables and protection rules. A job that names an environment waits until the environment's rules pass. Only then does it run and receive that environment's secrets.

The PRD's goal **G6 ("No new way to escalate; approvals must represent genuine independent review")** takes priority over the rest of the PRD. Several PRD sections, if built as written, would break G1 (secrets only after gates pass), G3 (tamper-evident audit) or G6. This spec deliberately changes those parts. Each change is listed under **Deviations from the PRD** below, and the requirements are written to the changed behaviour.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Environment-scoped secrets (Priority: P1)

Ravi (repository admin) creates `staging` and `production` environments and adds a database password to each. Dana's deploy workflow has a `deploy-staging` job targeting `staging` and a `deploy-prod` job targeting `production`. Each job sees only its own environment's secrets. Jobs that target no environment see neither.

**Why this priority**: Seven of ten design partners flagged shared secrets as an audit finding. This is the base every other story builds on.

**Independent Test**: Create two environments with a secret of the same name and different values. Run a workflow with three jobs (no environment, `staging`, `production`; no protection rules) and check that each job receives only the value it should.

**Acceptance Scenarios**:

1. **Given** `production` has secret `DB_PASSWORD`, **When** a job without `environment:` runs, **Then** `DB_PASSWORD` from `production` is not available to it.
2. **Given** `staging` and `production` both define `DB_PASSWORD`, **When** the `staging` job runs, **Then** it receives the `staging` value only.
3. **Given** an environment secret and a repository secret share a name, **When** a job targeting that environment runs, **Then** the environment value takes precedence over the repository value, which takes precedence over the organisation value.
4. **Given** a workflow names `environment: prod` and no such environment exists, **When** the run reaches that job, **Then** the job fails with a clear "environment not found" message, and no environment is created implicitly.
5. **Given** Ravi saved an environment secret, **When** anyone, Ravi included, views environment settings or calls the API, **Then** the secret's name is shown but its value never is.

---

### User Story 2 - Required-reviewer approval with independent review (Priority: P1)

Ravi sets `production` to require 1 approval from Sofia or the `release-approvers` team. Dana pushes to `main` and the run reaches `deploy-prod`. The job pauses as "awaiting approval" and Sofia is notified. On the run page Sofia sees the commit, the workflow definition as it will run, and what changed since the last successful `production` deployment. She approves and the job runs. Dana cannot approve her own deployment, even if she is also listed as a reviewer.

**Why this priority**: Auditable human approval is the second most requested capability (G2) and the main reason teams want environments.

**Independent Test**: Configure one required reviewer and trigger a run. Check that the job holds and that the triggering user cannot approve. A different configured reviewer approves, and then the job runs with its secrets.

**Acceptance Scenarios**:

1. **Given** `production` requires 1 reviewer from {Sofia, team `release-approvers`}, **When** a run reaches a `production` job, **Then** the job is held as awaiting approval, no runner receives it, no environment secret is released, and every configured reviewer (team members included) is notified.
2. **Given** the held run was triggered by Dana and Dana is a member of `release-approvers`, **When** Dana tries to approve, **Then** the approval is refused with an explanation, and nothing is counted.
3. **Given** a user with write access who is **not** a configured reviewer, **When** they try to approve, **Then** the approval is refused.
4. **Given** N = 2, **When** Sofia approves, **Then** the job stays held. **When** a second distinct eligible reviewer approves, **Then** the job proceeds.
5. **Given** a held run, **When** any eligible reviewer rejects with a comment, **Then** the deployment is rejected, the job and jobs that depend on it do not run, and the rejection is recorded.
6. **Given** Sofia approved and was then removed from the reviewer list (or her team membership or repository access was revoked) before quorum was reached, **When** the approval count is evaluated, **Then** her approval no longer counts.
7. **Given** a release manager selects five held runs on the environment page, **When** they approve them as a batch, **Then** each run is checked on its own (eligibility, self-review, branch policy), runs that fail a check are reported and left held, and each approval is recorded as a separate audit entry naming its own run and commit.

---

### User Story 3 - Complete audit trail for auditors (Priority: P1)

Once a quarter Mina (auditor) filters the audit log by the `actions:environment` family. Each production deployment has entries showing who triggered it, which commit and workflow it deployed, which gates it passed, who approved it and when (or who forced it through with break-glass, and why), and how it finished.

**Why this priority**: G3 is a stated compliance need ("who approved this deploy and when") and a pilot driver for two design partners.

**Independent Test**: With audit recording enabled, run one approved deployment, one rejected deployment and one environment configuration change. Then answer "who approved deployment X and what commit did it deploy" from the audit log alone.

**Acceptance Scenarios**:

1. **Given** audit recording is enabled, **When** an environment is created, updated or deleted, a protection rule changes, or a secret or variable is added, changed or removed, **Then** an entry records the actor, repository (or organisation), environment, what changed and the time. Secret values are never included.
2. **Given** a deployment, **When** it is requested, held, approved, rejected, gate-requested, gate-decided, bypassed, expired, started and completed, **Then** each step has an entry with actor (user, external gate or system), environment, repository, run, commit SHA and time.
3. **Given** an audit entry exists, **When** any user through Gitea's UI or API (repository and organisation admins included) tries to edit or delete it, **Then** that is not possible. Entries leave the log only through the instance's configured retention policy.
4. **Given** deployment history in the repository, **When** Mina or an admin opens it, **Then** each deployment lists environment, commit, workflow, triggering user, approvers or bypasser, and result. This history does not depend on audit-log retention.

---

### User Story 4 - Branch and tag policies (Priority: P2)

Ravi restricts `production` to `main` and tags matching `v*`. Dana pushes a branch `feature/x` whose workflow targets `production`. The job does not run and no `production` secrets are released.

**Why this priority**: Without branch policies, anyone with write access can push a branch that targets `production` and change what the job does (see Deviation D1). Approval alone still depends on the reviewer catching that.

**Independent Test**: Configure a branch policy. Trigger the same workflow from an allowed branch and from a disallowed branch, and check the outcomes.

**Acceptance Scenarios**:

1. **Given** `production` allows `main` and tags `v*`, **When** a run from `feature/x` reaches a `production` job, **Then** the job fails immediately with "branch not allowed for environment", is never offered for approval, and receives no secrets.
2. **Given** a pull request from branch `main` of a fork, or a pull request into `main`, **When** its run reaches a `production` job, **Then** the policy is checked against the pull request's own ref, not the base branch or the fork's branch name, so the job is not allowed.
3. **Given** a tag `v1.2.0` is pushed, **When** the tag's run reaches a `production` job, **Then** it is allowed by the `v*` tag rule. A branch named `v1.2.0` is not matched by a tag rule.

---

### User Story 5 - Wait timer / soak window (Priority: P2)

Halvorsen Robotics sets a 10-minute wait timer on `production`. After approval, the deployment waits 10 minutes from when the job reached the environment before it starts.

**Why this priority**: Pilot driver for 1.28. Simple once holding exists.

**Independent Test**: Set a short wait timer with no reviewers. Check that the job starts no earlier than the timer and shortly after it expires.

**Acceptance Scenarios**:

1. **Given** a 10-minute wait timer and no other rules, **When** a run reaches the environment, **Then** the job is held and starts within 1 minute after the timer expires.
2. **Given** a wait timer and required reviewers, **When** approval comes in before the timer expires, **Then** the job still waits for the timer. **When** the timer expires first, **Then** the job still waits for approval.
3. **Given** a held run, **When** a user with write access cancels it during the wait, **Then** it is cancelled and recorded.

---

### User Story 6 - Re-running a deployment (Priority: P2)

A deploy step fails because of a flaky network call. Dana re-runs the failed job. A re-run is a new deployment: it goes through the environment's rules again, and the approvers see that it re-runs an earlier approved deployment of the same commit.

**Why this priority**: Re-runs are common. Their behaviour must be defined because the PRD's version would let one approval cover deployments nobody reviewed (Deviation D3).

**Acceptance Scenarios**:

1. **Given** a deployment to `production` was approved and failed, **When** Dana re-runs it, **Then** it is held again for the environment's rules. The approval prompt shows that it is a re-run of an approved attempt of the same commit and workflow, and links to it.
2. **Given** the environment's rules changed between the original run and the re-run, **When** the re-run reaches the environment, **Then** the current rules apply.
3. **Given** an environment with no protection rules, **When** a job is re-run, **Then** it proceeds immediately as before.

---

### User Story 7 - External change-management gate (Priority: P3, release 1.29)

Aether Payments configures `production` with an external gate. When a run reaches `production`, Gitea notifies their change-approval service. The service later reports approve or reject through an authenticated callback, and Gitea releases or rejects the deployment.

**Why this priority**: Pilot driver for 1.29. Depends on holding, audit and approval.

**Independent Test**: Point an environment's gate at a test receiver. Check that the notification arrives and is signed. Check that forged, replayed, stale or wrong-run callbacks are rejected, and that a valid callback releases the job.

**Acceptance Scenarios**:

1. **Given** an environment with an external gate, **When** a run reaches it, **Then** Gitea sends a signed notification with run, environment, repository, commit, workflow and triggering actor, plus a single-use callback credential that is valid only for this deployment attempt.
2. **Given** a callback that names a run ID but lacks a valid credential for that deployment attempt, **When** it is received, **Then** it is rejected, the deployment is unchanged, and the rejected attempt is logged.
3. **Given** a valid callback was already used, **When** it is sent again, or sent after the deployment was decided, cancelled or expired, **Then** it has no effect.
4. **Given** the gate URL resolves to a host the instance's outbound allow-list does not permit (loopback or internal addresses included), **When** an admin saves it or Gitea tries to call it, **Then** the save is refused or the call is blocked, and the gate fails closed (the deployment stays held or is rejected, never released).
5. **Given** the external system does not answer before the deployment expires, **When** expiry is reached, **Then** the deployment is rejected as expired and recorded.
6. **Given** the gate approves but required reviewers have not, **When** evaluated, **Then** the job remains held. All gates must pass.

---

### User Story 8 - Organisation shared environments (Priority: P3, release 1.29)

Tidewater Schools Trust's organisation owners define a `production` environment once, with reviewers and a branch policy. All repositories in the organisation inherit it.

**Acceptance Scenarios**:

1. **Given** an organisation environment `production` and no repository environment with that name, **When** a repository job targets `production`, **Then** the organisation environment's rules and secrets apply.
2. **Given** an organisation environment, **When** a repository admin who is not an organisation owner tries to change its rules or secrets, **Then** that is refused.
3. **Given** both an organisation and a repository environment named `production`, **When** a job targets `production`, **Then** the repository environment is used, but the organisation's protection rules still apply in addition to the repository's (a repository cannot weaken an organisation's rules by shadowing them).
4. **Given** an organisation limits a shared environment to selected repositories, **When** another repository targets it, **Then** it is treated as not found.

---

### User Story 9 - Break-glass by instance administrator (Priority: P3, release 1.29)

During an incident no approver is reachable. An instance administrator force-releases a held deployment so a fix can ship.

**Acceptance Scenarios**:

1. **Given** a held deployment, **When** an instance administrator uses break-glass, **Then** they must enter a justification, the deployment proceeds, and each gate that was still pending is marked "bypassed by <admin>" rather than deleted or marked approved.
2. **Given** a break-glass was used, **When** it completes, **Then** an audit entry records admin, justification, run, environment, commit and the bypassed gates. Repository admins and the environment's reviewers are notified.
3. **Given** a repository admin who is not an instance administrator, **When** they look for break-glass, **Then** it is unavailable to them.
4. **Given** a deployment from a disallowed branch (branch policy failed), **When** an admin looks at break-glass, **Then** it is not offered: break-glass bypasses pending gates only, not branch policy.

---

### User Story 10 - API access (Priority: P3; deployment-history API in 1.29)

Automation and tooling list environments, rules, pending deployments and deployment history, and reviewers approve or reject through the API. The same permission rules apply as in the UI.

**Acceptance Scenarios**:

1. **Given** a personal access token of an eligible reviewer with the repository write scope, **When** it approves a pending deployment through the API, **Then** the same checks as the UI apply (eligibility, self-review, per-run checks) and the result is audited as that user.
2. **Given** a workflow's automatic job token, **When** it calls any endpoint that approves, rejects or bypasses a deployment, or changes environments, rules, secrets or variables, **Then** the request is refused.
3. **Given** a user with read access, **When** they list environments, **Then** they see names, URLs and rule summaries, but never secret values and never the gate's credentials.

---

### Edge Cases

- **Fork pull requests (Eli)**: A run from a fork or an untrusted user never receives environment secrets, whatever environment it names. Approving the run under the existing fork-run approval is not an environment approval. Jobs from fork runs that target a protected environment are rejected. Branch policy treats them as their pull-request ref (see User Story 4).
- **Workflow changed on a branch**: Dana changes the workflow on an allowed branch so the `production` job prints secrets. The reviewer sees the workflow definition and the changes to it since the last successful deployment before approving. Branch policies limit which branches can deploy at all.
- **Environment name in expressions**: If the environment name comes from an expression, it is resolved before any check. The resolved name is what is checked, displayed and audited.
- **Case**: Environment names are unique within their scope regardless of case, and are matched case-insensitively. `Production` resolves to `production`.
- **Environment deleted or renamed while a deployment is held**: The held deployment is rejected as "environment no longer exists" and recorded. Its secrets are never released.
- **Rules tightened while held**: Rules are re-checked when the deployment is about to be released. If the reviewer count or the branch policy got stricter, the deployment waits for or fails on the new rules.
- **Multiple jobs in one run targeting the same environment**: One approval covers all jobs of that run attempt that target that environment. The approval prompt lists them all. Jobs targeting different environments need separate approvals.
- **Concurrent deployments**: Each held run is decided on its own. Approving one does not approve the others (batch approval is a convenience that runs the same per-run checks).
- **Pending deployment never decided**: Held deployments expire after 30 days by default (configurable by the instance) and are rejected as expired.
- **Reviewer lost access**: Reviewers who lose read access to the repository are no longer eligible, and approvals they gave before quorum stop counting (User Story 2.6).
- **Configured reviewers not enough**: If fewer eligible reviewers exist than N (for example, the triggering user is the only one), the environment settings page warns, and the held run says that it cannot be approved without break-glass or a configuration change.
- **Audit recording disabled**: The feature still works. Deployment history is still kept in the repository. The environment settings page and the admin dashboard warn that audit recording is disabled, or that retention is shorter than 90 days, so G3 is not met.
- **External gate unreachable or slow**: Failed notifications are retried a limited number of times. If they keep failing, the deployment stays held until it expires. It is never released by default.
- **Runner picks up job while held**: Not possible. Held jobs are never offered to runners, and secrets are only put into the job when a runner picks it up after the gates passed.

## Requirements *(mandatory)*

### Functional Requirements

**Feature flag and scope**

- **FR-001**: The feature MUST be off unless the instance enables it (`[actions] ENVIRONMENTS`, default `false` in 1.28). While off, `environment:` in workflows MUST keep its current behaviour, and no environment settings, pages or API endpoints are exposed.

**Defining environments**

- **FR-002**: Repository admins MUST be able to create, edit and delete environments under repository Settings → Environments, each with a name, an optional URL, secrets, variables and protection rules. Users with write access or less MUST NOT be able to change environments, their rules, secrets or variables.
- **FR-003**: Environment names MUST be unique within their scope regardless of case, at most 255 characters, and limited to letters, digits, `-`, `_` and `.`.
- **FR-004**: Environment secrets MUST be write-only: once saved, no user, API or page shows a value. They can only be replaced or deleted.
- **FR-005**: (1.29) Organisation owners MUST be able to define organisation environments, optionally limited to selected repositories. Only organisation owners can change them.

**Targeting and secret isolation**

- **FR-006**: When a job names an environment, the system MUST look it up in the repository, then the organisation. If none exists, the job MUST fail with a clear message and no environment MUST be created implicitly.
- **FR-007**: A job MUST receive an environment's secrets and variables only if it names that environment, all of that environment's protection rules have passed for that job's run attempt, and the run is not from a fork or untrusted user. Jobs that name no environment, or a different one, MUST NOT receive them.
- **FR-008**: When names collide, environment values MUST override repository values, which override organisation values.
- **FR-009**: A job targeting an environment with rules that have not passed MUST NOT be handed to any runner.
- **FR-010**: Environment secret values MUST be masked in job logs the same way repository secrets are.

**Branch policy**

- **FR-011**: Repository admins MUST be able to restrict an environment to branches and/or tags by exact name or glob, with branch rules and tag rules kept separate.
- **FR-012**: Branch policy MUST be checked against the ref that the run's workflow definition and code come from. For pull-request runs this is the pull-request ref, never the base branch or the head branch name. A disallowed run MUST fail at once, without being offered for approval.

**Required reviewers**

- **FR-013**: Repository admins MUST be able to configure up to 10 reviewers (users and/or teams with at least read access to the repository) and a minimum approval count N (default 1, at most the number of configured entries).
- **FR-014**: When a deployment is held for reviewers, every configured reviewer (team members included) MUST be notified through the usual notification channels.
- **FR-015**: Only configured reviewers who currently have at least read access MUST be able to approve or reject. Write access alone MUST NOT allow it.
- **FR-016**: The user who triggered the run attempt MUST NOT be able to approve it. This rule is always on and MUST NOT be configurable (G6). Each approval MUST come from a distinct user. Approving through two team memberships counts once.
- **FR-017**: Approvals MUST be bound to one run attempt, one environment, one commit and one workflow definition. Approvals from users who have stopped being eligible MUST NOT count. Eligibility and rules MUST be re-checked when the deployment is about to be released.
- **FR-018**: Any single eligible rejection MUST reject the deployment. Jobs that depend on it MUST NOT run.
- **FR-019**: Before deciding, a reviewer MUST be shown the commit, the triggering user, the workflow definition that will run, all jobs in the run targeting the environment, and the changes (code and workflow) since the last successful deployment to that environment. If there is none, it MUST say so.
- **FR-020**: Reviewers MUST be able to add an optional comment to an approval and a required comment to a rejection.
- **FR-021**: Reviewers MUST be able to approve or reject several held deployments from the environment page at once. Each one MUST be checked and recorded individually, and the result MUST report which succeeded and which did not, with reasons.

**Wait timer**

- **FR-022**: Repository admins MUST be able to set a wait timer between 1 minute and 30 days. The job MUST NOT start before the timer has elapsed, counted from when the job reached the environment, and SHOULD start within 1 minute after all rules pass.

**Re-runs and expiry**

- **FR-023**: A re-run (of a job or of a whole run) that targets a protected environment MUST be a new deployment and MUST pass all of the environment's current rules again. The prompt MUST link to the earlier deployment attempt and its approvals.
- **FR-024**: Held deployments MUST expire after an instance-configurable period (default 30 days), be rejected as expired, and be recorded.
- **FR-025**: Users with write access MUST be able to cancel held deployments. Cancellations MUST be recorded.

**External gate (1.29)**

- **FR-026**: Repository admins MUST be able to configure an external gate with a URL and a signing secret. The secret is write-only, like FR-004.
- **FR-027**: Gate notifications MUST be sent through the instance's normal outbound controls, the same host allow-list and proxy settings as webhooks. Targets that are not allowed MUST be refused on save and blocked at call time. A blocked or failing gate MUST NOT release a deployment.
- **FR-028**: Each notification MUST be signed and MUST carry a single-use callback credential that is valid only for that deployment attempt until it is decided or expires. A run ID alone MUST NOT be accepted as authorisation.
- **FR-029**: Callbacks MUST be rejected, and the attempt logged, when the credential is missing, invalid, used, expired, or meant for another run, environment or attempt. A valid callback MUST record the decision as a gate decision. It never counts as a reviewer approval.

**Break-glass (1.29)**

- **FR-030**: Only instance administrators MUST be able to use break-glass, on one held deployment at a time, with a required justification.
- **FR-031**: Break-glass MUST bypass pending reviewer, wait-timer and external-gate rules only. It MUST NOT bypass branch policy, environment existence or the fork restriction. Bypassed gates MUST be kept and marked as bypassed (with the admin and the justification), not deleted or marked approved.
- **FR-032**: Each break-glass use MUST notify the repository's admins and the environment's reviewers.

**Audit and history**

- **FR-033**: The system MUST write audit entries in the `actions:environment` family for: environment create/update/delete, rule changes, secret and variable add/update/remove (names only), deployment requested, held, approved, rejected, cancelled, expired, gate requested, gate decided, gate callback rejected, break-glass, started and completed. Each entry MUST include actor, repository or organisation, environment, run and attempt, commit SHA (for deployment events) and time.
- **FR-034**: Audit entries MUST NOT contain secret values or gate credentials.
- **FR-035**: No user or token MUST be able to change or delete audit entries through Gitea's UI or API. Entries are removed only by the instance's configured retention.
- **FR-036**: Each repository MUST keep a deployment history that is independent of audit retention: environment, commit, workflow, triggering user, approvers or break-glass admin with justification, gate results and result.
- **FR-037**: When environments are in use and audit recording is disabled or retention is under 90 days, the admin and environment settings pages MUST warn about it.

**API**

- **FR-038**: The API MUST let users list and manage environments and their rules (manage needs repository admin), list held deployments, and approve or reject them (eligible reviewers only). (1.29) It MUST also offer deployment history. The same rules as the UI apply.
- **FR-039**: A workflow's automatic job token MUST NOT be able to approve, reject, bypass or cancel deployments, or change environments, rules, secrets or variables.

### Deviations from the PRD

Each deviation below is a decision taken under G1/G3/G6. It should be confirmed in the scheduled security review (Dilan Abeywardena).

- **D1 – Any workflow may target any environment (PRD 6.2).** Kept as a naming rule, but secrets are released only after rules pass (FR-007), branch policy uses the run's own ref (FR-012), and fork and untrusted runs never receive environment secrets (Edge Cases). As written, anyone with write access could push a branch whose workflow targets `production` and reads its secrets. That is an escalation G6 forbids. Ravi is advised to put a branch policy on every protected environment, and the settings page warns when an environment with secrets has no branch policy.
- **D2 – "Any reviewer with write access may approve" (PRD 6.3).** Changed to "only configured reviewers, never the triggering user" (FR-015, FR-016). Write access alone would let Dana approve her own deployment, which is not "genuine independent review" (G6). Reviewers only need read access, so Sofia does not need write access.
- **D3 – Re-runs skip approval (PRD 6.4).** Changed: re-runs go through the rules again (FR-023). A re-run can happen days later, after reviewer or rule changes, and is triggered by someone who may not have triggered the original. An earlier approval would otherwise release production secrets for a deployment nobody approved. The prompt links to the earlier approved attempt so re-approval is quick.
- **D4 – Unauthenticated callback with run ID only (PRD 6.5).** Changed to per-attempt, single-use, signed callback credentials (FR-028, FR-029). Run IDs are sequential and visible to anyone who can see the repository, so anyone could approve a production deployment.
- **D5 – Gate URL bypasses the outbound allow-list (PRD 6.5).** Changed: the gate uses the same outbound controls as webhooks (FR-027). Repository admins are not necessarily trusted with the instance's internal network. Skipping the allow-list would let any repository admin make Gitea send requests into internal services (server-side request forgery). Instances that need internal gates add their change-management host to the allow-list.
- **D6 – Break-glass "clears" pending gates (PRD 6.6).** Changed: gates are marked bypassed and kept with justification, and break-glass cannot bypass branch policy or the fork restriction (FR-031). Clearing them would remove the evidence G3 relies on.
- **D7 – Batch approval (PRD 6.3).** Kept, but each run is checked and audited on its own (FR-021), so batch approval cannot be used to skip a per-run check.

### Key Entities

- **Environment**: Named deployment target owned by a repository or an organisation. Has a name, an optional URL, protection rules, secrets and variables. Organisation environments can be limited to selected repositories.
- **Protection rules**: Belong to an environment. Required reviewers (users/teams) and minimum count N, wait timer, branch/tag policy, external gate (URL and signing secret).
- **Environment secret / variable**: A value scoped to one environment. Secrets are write-only.
- **Deployment**: One run attempt's use of an environment. Records run, attempt, jobs, commit, workflow, ref, triggering user and status (held, approved, rejected, cancelled, expired, bypassed, running, succeeded, failed). Links to the attempt it re-runs, if any.
- **Deployment decision**: An approval, rejection, gate decision or break-glass on a deployment. Records actor (user, external gate or admin), time, comment or justification, and whether it still counts.
- **Gate request**: A notification sent to an external gate for one deployment. Records its single-use callback credential, delivery attempts and outcome.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In acceptance testing, 0 of the tested paths (no-environment job, other-environment job, fork run, disallowed branch, held, rejected, expired) expose an environment secret to a job.
- **SC-002**: In acceptance testing, 0 of the tested paths allow a deployment to proceed on the approval of its triggering user, of a non-reviewer with write access, of a workflow job token, or of a forged, replayed or wrong-run gate callback.
- **SC-003**: For 100% of completed deployments to protected environments, an auditor can find from the audit log alone who triggered it, which commit and workflow it deployed, and who approved or bypassed it, with times.
- **SC-004**: A repository admin can set up a `production` environment with one secret, one reviewer and a branch policy in under 5 minutes, without documentation, on first try.
- **SC-005**: An approver can open the approval prompt from a notification and make an informed decision (commit, workflow, changes visible on one page) in under 2 minutes.
- **SC-006**: Wait-timer jobs start within 1 minute after the timer and all other rules have passed, in 95% of cases.
- **SC-007**: Among pilot repositories that define `production`, the share of production deployments that pass through at least one gate approaches 100% within one release cycle after enablement.
- **SC-008**: Median time in "awaiting approval" is reported per environment so approval fatigue can be watched. No pilot reports more than a 20% increase in median deployment lead time attributable to the gate.

## Assumptions

- **Phasing** follows the PRD: 1.28 covers User Stories 1–6 and the 1.28 parts of 10 behind the feature flag. 1.29 adds external gates, organisation environments, the deployment-history API and break-glass. 1.30 items (canary helpers, richer views) are out of scope for this spec.
- **Open question: secret visibility** → write-only for everyone, matching existing Gitea Actions secrets (FR-004).
- **Open question: per-environment identity token claims** → deferred to 1.29. In 1.28 the environment name is not added to the workflow's identity token.
- **Open question: quorum when a reviewer is removed** → approvals by users who are no longer eligible stop counting until the deployment is released. Approvals already used to release a deployment remain valid history (FR-017).
- **Self-approval** is always forbidden for the triggering user. For a re-run, the user who triggered that attempt is the triggering user.
- **Rejection semantics** follow common practice (GitHub): one rejection from an eligible reviewer rejects the deployment.
- **Expiry default** of 30 days and **maximum wait timer** of 30 days follow GitHub's limits. The 10-reviewer limit also matches GitHub.
- **Unknown environment names fail the job** rather than auto-creating an environment as GitHub does. Auto-creation would let anyone with write access create environments, which FR-002 reserves for admins.
- **Tamper-evident** means no user, admin role or token can change or delete audit entries through Gitea. Protection against someone with direct database or server access is out of scope. Audit recording is off by default in Gitea, with a 30-day default retention. Operators who need G3 must enable it and set retention to at least their audit period (FR-037 warns).
- **Notifications** use Gitea's existing notification channels (web and email per user settings). No new channel is added.
- Existing fork pull-request run approval stays as it is, separate from environment approval.
- **Non-goals** from the PRD apply: no deployment orchestration, no rollback automation beyond re-running, no change-management product, no infrastructure provisioning.
- **Prior art**: GitHub Actions environments (required reviewers, prevent self-review, wait timer up to 30 days, deployment branch/tag policies, custom deployment protection rules) and GitLab protected environments with deployment approvals. This spec follows them, except for D1/D3 hardening and auto-creation.

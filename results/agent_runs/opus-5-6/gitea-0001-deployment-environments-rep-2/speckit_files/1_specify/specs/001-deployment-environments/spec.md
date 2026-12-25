# Feature Specification: Deployment Environments & Approval Gates

**Feature Branch**: `001-deployment-environments`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: PRD "Deployment Environments & Approval Gates", Draft v0.3, 14 November 2026 (Mara Lindqvist, Product). Tracking issue: https://github.com/go-gitea/gitea/issues/19700

**Delivery phases**: Every story and requirement group is labelled **[1.28]** or **[1.29]**, following the PRD rollout plan. 1.28 is the first shippable increment and must be complete and safe without anything from 1.29.

**Where this spec differs from the PRD**: Some PRD mechanisms contradict the PRD's own goals G1, G3 or G6. The goals win here. Every such change is listed under [Deviations from the PRD](#deviations-from-the-prd) for product and security review.

## User Scenarios & Testing *(mandatory)*

Personas: **Ravi** (repository admin), **Dana** (developer with write access), **Sofia** (release approver), **Eli** (fork contributor without write access), **Mina** (auditor).

Terms: a **deployment** is one attempt of one job to run against one environment. A deployment is **held** (shown as `awaiting_approval`) while protection rules are unsatisfied, **released** when they are all satisfied, and **refused** when a rule can never be satisfied.

### User Story 1 - Production secrets exist only for the production job (Priority: P1) [1.28]

Ravi creates `staging` and `production` environments and gives each its own database password. A job that declares an environment receives that environment's secrets and variables. No other job can read them.

**Why this priority**: Secret isolation is the foundation for every other rule, and seven of ten design partners reported its absence as an audit finding.

**Independent Test**: Create two environments holding a secret with the same name and different values. Run one workflow with a job for each environment and one job for neither, and check what each job receives.

**Acceptance Scenarios**:

1. **Given** `production` holds secret `DB_PASSWORD` and has no protection rules, **When** a job declaring `environment: production` runs, **Then** it receives the production value and the value is masked in its logs.
2. **Given** the same repository, **When** a job declaring `staging`, or no environment, runs, **Then** it cannot read the production value.
3. **Given** `DB_PASSWORD` also exists at repository and organisation level, **When** a job runs against `production`, **Then** the environment's value takes precedence.
4. **Given** a secret has been saved, **When** any user, including Ravi, opens the environment's settings or queries it through the API, **Then** they see its name and dates but never its value.
5. **Given** a pull request from Eli's fork changes a workflow to declare `environment: production`, **When** the run executes, even after a maintainer approves the fork run, **Then** the deployment is refused and no environment secret or variable is provided.
6. **Given** Dana does not administer the repository, **When** Dana tries to view or change environment settings, **Then** access is denied.

---

### User Story 2 - A named, independent reviewer approves a deployment (Priority: P1) [1.28]

Ravi requires approval from Sofia or the `release` team for `production`. When Dana's run reaches the production job, the job is held and reviewers are notified. Sofia looks at what will be deployed, approves, and the job runs.

**Why this priority**: This is the core control auditors ask for, and it is what makes production secrets safe from a single developer.

**Independent Test**: Require one reviewer, trigger a run as a developer, and confirm that only an eligible second person can release it.

**Acceptance Scenarios**:

1. **Given** `production` requires one approval, **When** Dana's run reaches the production job, **Then** the job is held, no runner is assigned, no environment secret or variable leaves the server, and eligible reviewers are notified.
2. **Given** the held deployment, **When** Sofia opens it, **Then** Sofia sees the environment, commit, branch or tag, who triggered it, the workflow definition that will run, and the changes since the last successful deployment to that environment.
3. **Given** Sofia is an eligible reviewer, **When** Sofia approves, **Then** the deployment is released once all other rules are also satisfied.
4. **Given** Dana is both a configured reviewer and the person who triggered the run, **When** Dana tries to approve, **Then** the approval is refused with an explanation.
5. **Given** two approvals are required, **When** Sofia approves twice, or is listed both by name and through a team, **Then** only one approval is counted.
6. **Given** a user has write access but is not a configured reviewer, **When** they try to approve in the UI or the API, **Then** the attempt is refused.
7. **Given** one run contains jobs for `staging` and `production`, **When** the staging deployment is approved, **Then** the production deployment remains held.
8. **Given** a held deployment, **When** any configured reviewer rejects it, **Then** the job ends as rejected, never receives secrets, and dependent jobs treat it as failed.
9. **Given** a workflow job holds an automatic job token, **When** it tries to approve a deployment, **Then** the attempt is refused.

---

### User Story 3 - An auditor can prove who approved what (Priority: P1) [1.28]

Mina reads the audit log once a quarter and answers "who approved this deployment, when, and what exactly did it deploy" without opening any other page.

**Why this priority**: Approvals without a dependable record do not solve the stated audit problem.

**Independent Test**: Perform a full deployment lifecycle, delete the run, and reconstruct the lifecycle from the audit log alone. Then alter one stored entry and confirm that verification reports it.

**Acceptance Scenarios**:

1. **Given** a completed production deployment, **When** Mina filters by the `actions:environment` family, **Then** Mina finds the start, each approval, the release and the completion, each with actor, environment, repository, commit and time.
2. **Given** an entry was changed or removed outside normal retention, **When** log integrity is verified, **Then** verification fails and identifies where the record stops being trustworthy.
3. **Given** the audit record of an approval or release cannot be stored, **When** the action is attempted, **Then** the action does not take effect and the deployment remains held.
4. **Given** a run, environment or repository has been deleted, **When** Mina reads the log, **Then** the earlier entries still identify it by name and commit.
5. **Given** an approval took place 90 days ago on an instance with default settings, **When** Mina does the quarterly review, **Then** the entry is still present.

---

### User Story 4 - Only release branches can deploy, after a soak period (Priority: P2) [1.28]

Ravi limits `production` to `main` and tags matching `v*`, with a 10-minute wait. Runs from other branches are refused immediately, and allowed runs wait out the timer.

**Why this priority**: The branch policy limits who can attempt a production deployment. Timers replace a manual process.

**Independent Test**: Trigger the same workflow from an allowed branch, a disallowed branch and an allowed tag, and observe refusal, hold and release times.

**Acceptance Scenarios**:

1. **Given** only `main` is allowed, **When** Dana runs the workflow from `feature/x`, **Then** the deployment is refused with the reason and no reviewer is notified.
2. **Given** only the branch `main` is allowed, **When** a run comes from a tag named `main` or from a pull request into `main`, **Then** it is refused.
3. **Given** a 10-minute timer and one required approval, **When** Sofia approves after 2 minutes, **Then** the job is released no earlier than 10 minutes after it was first held.
4. **Given** a 48-hour timer, **When** 24 hours pass, **Then** the deployment is still held and has not been cancelled as abandoned.
5. **Given** the server restarts during a wait, **When** it returns, **Then** the original deadline still applies.

---

### User Story 5 - Retry a flaky deployment without waking the approver (Priority: P2) [1.28]

An approved deployment fails on a network error. Dana re-runs it soon afterwards and it proceeds on the existing approval, because exactly the same thing is being deployed.

**Why this priority**: Repeated approvals for one decision cause approval fatigue. Unlimited reuse would turn one approval into a permanent pass, so the boundary matters.

**Independent Test**: Re-run an approved, failed deployment inside and outside each reuse condition and check whether a new approval is requested.

**Acceptance Scenarios**:

1. **Given** a deployment was approved 10 minutes ago and failed, **When** Dana re-runs it, **Then** it proceeds without a new approval or a new wait, and the log links it to the original approval.
2. **Given** the approval is more than 24 hours old, **When** the job is re-run, **Then** a new approval is required.
3. **Given** the earlier deployment succeeded, or another deployment to the environment has since succeeded, **When** the earlier job is re-run, **Then** a new approval is required.
4. **Given** the protection rules changed or a counted approver lost eligibility, **When** the job is re-run, **Then** a new approval is required.
5. **Given** the deployment was rejected, expired or released by break-glass, **When** it is re-run, **Then** all rules apply from the beginning.

---

### User Story 6 - Clear a batch after a release meeting (Priority: P3) [1.28]

Sofia opens the environment's page, reviews the held deployments, selects several and approves them together.

**Why this priority**: This saves time for release managers, but each deployment can already be approved individually.

**Independent Test**: Hold several deployments, including one Sofia may not approve, and submit them as one batch.

**Acceptance Scenarios**:

1. **Given** five held deployments, **When** Sofia selects three and approves, **Then** exactly those three are approved, each with its own audit entry.
2. **Given** a selection includes one deployment that Sofia triggered, **When** Sofia approves the batch, **Then** that one is refused with a reason and the others are approved.
3. **Given** a selected deployment was cancelled in the meantime, **When** the batch is submitted, **Then** that item is reported as no longer pending and is not revived.

---

### User Story 7 - Automate environments through the API (Priority: P3) [1.28, history in 1.29]

Ravi manages environments from scripts, and Sofia's release tool lists and decides pending deployments through the API.

**Why this priority**: Required for larger organisations, but the web interface delivers the core value alone.

**Independent Test**: Create an environment, trigger a deployment and approve it using only the API, then repeat each call as users who lack permission.

**Acceptance Scenarios**:

1. **Given** Ravi's credentials, **When** Ravi creates, reads, updates and deletes an environment through the API, **Then** results match the web interface and no secret value is ever returned.
2. **Given** a user who is not allowed to perform an action in the web interface, **When** they call the matching API operation, **Then** it is refused.
3. **Given** [1.29] past deployments, **When** a permitted user requests the history, **Then** each entry contains commit, environment, approvers and result.

---

### User Story 8 - A change-management system decides (Priority: P2) [1.29]

Ravi connects `production` to the company's change-approval service. Gitea tells the service about each deployment and waits. The service reports its decision, and nobody else can forge it.

**Why this priority**: This is the main driver for Aether Payments, planned for the second phase.

**Independent Test**: Connect a stub service, and send valid, forged, replayed and mismatched decisions.

**Acceptance Scenarios**:

1. **Given** a configured gate, **When** a deployment reaches the environment, **Then** the service receives a verifiable request identifying the deployment, run, environment, commit and actor, and the deployment is held.
2. **Given** the held deployment, **When** the service returns an authenticated approval for it, **Then** the gate is satisfied, but required reviewers and timers still apply.
3. **Given** a person knows the run number and the callback address, **When** they send a decision without valid credentials, **Then** it is refused, logged and has no effect.
4. **Given** a decision was already accepted, **When** it is replayed or used for another environment, deployment or attempt, **Then** it has no effect.
5. **Given** the gate address is one the instance's outbound network policy forbids, **When** it is saved or called, **Then** the call is not made and Ravi sees why.
6. **Given** the service is unreachable, **When** delivery retries are exhausted, **Then** the deployment stays held and the failure is visible.

---

### User Story 9 - Break-glass during an incident (Priority: P2) [1.29]

Production is down and no approver is reachable. An instance administrator forces one held deployment through, stating a reason. The bypass is conspicuous afterwards.

**Why this priority**: Needed for incidents, but it weakens every other control unless it is narrow and fully recorded.

**Independent Test**: Force a held deployment as an instance administrator and as a repository admin, then inspect the outcome, log and notifications.

**Acceptance Scenarios**:

1. **Given** a held deployment, **When** an instance administrator confirms break-glass with a reason, **Then** only that deployment is released, and the log records the administrator, reason and every rule bypassed.
2. **Given** the same deployment, **When** a repository admin or reviewer attempts break-glass, or an administrator omits the reason, **Then** it is refused.
3. **Given** break-glass was used, **When** anyone views the deployment, **Then** it is labelled as bypassed and not as approved, and the repository admins and configured reviewers have been notified.
4. **Given** a deployment was refused by branch policy or because it came from a fork, **When** an administrator tries break-glass, **Then** it is not available.

---

### User Story 10 - Share an environment across an organisation (Priority: P3) [1.29]

An organisation owner defines `production` once and chooses which repositories may use it.

**Why this priority**: Reduces duplication, while repository environments already deliver the capability.

**Independent Test**: Share an environment with one of two repositories and try to use or alter it from both.

**Acceptance Scenarios**:

1. **Given** an organisation environment shared with repository A only, **When** jobs in A and B declare it, **Then** A is subject to its rules and B's job fails as if the environment does not exist.
2. **Given** a repository admin of A who is not an organisation owner, **When** they try to change its rules or secrets, **Then** they are refused.
3. **Given** A also defines its own `production`, **When** a job declares it, **Then** only the repository's definition applies and no organisation environment secret is provided.

### Edge Cases

**Resolving the environment**

- The environment does not exist, or its name evaluates to empty: the job fails with a clear message. It never runs ungated, and an environment is never created implicitly.
- The name is computed by an expression: it is resolved before rules are evaluated, reviewers see the resolved name, and it cannot change afterwards.
- `Production` and `production` refer to the same environment.
- Several jobs, or a matrix, target the same environment: each is its own deployment. Those held together in one run are shown together and can be decided in one action.

**Changes while a deployment is held**

- A reviewer loses access, leaves the team, is deactivated or is removed: their approval stops counting until eligibility returns. The log keeps the original entry.
- Too few eligible reviewers remain to reach N: the deployment stays held and shows that the rule cannot currently be satisfied. N is never lowered automatically.
- Rules are changed: the current rules apply at release, and any decision made under earlier rules is still checked against them.
- The environment is deleted, or the repository is transferred, archived or deleted: its held deployments are cancelled.
- The branch or tag is deleted or moved: the recorded commit is unchanged, and the deployment page flags the move.
- A newer commit is deployed first: reviewers of the older deployment are warned that it would roll the environment back.
- Approval, rejection, cancellation and expiry happen simultaneously: exactly one final outcome is recorded, and a job never starts after a rejection or cancellation takes effect.

**Other**

- No previous successful deployment exists, or its commit is no longer available: the reviewer is told this instead of being shown an empty comparison.
- A held deployment gets no decision: it expires as described in FR-026.
- The feature is switched off while environments exist: definitions are kept, held deployments stay held, and `environment:` returns to its current, ignored behaviour without environment secrets. Administrators are warned that rules are no longer enforced.

## Requirements *(mandatory)*

### Functional Requirements

#### Defining environments [1.28]

- **FR-001**: Instance administrators MUST be able to enable or disable the feature, and it MUST be disabled by default. While disabled, existing workflows MUST behave as they do today.
- **FR-002**: Repository admins, and nobody with lesser access, MUST be able to create, edit and delete environments under Settings → Environments.
- **FR-003**: An environment MUST have a name that is unique in its repository regardless of letter case, an optional URL restricted to web addresses, secrets, variables and protection rules. The name MUST NOT be changeable after creation.
- **FR-004**: Secret values MUST be write-only for everyone and MUST receive at least the same protection at rest and log masking as existing Actions secrets.
- **FR-005**: The settings page MUST warn when an environment holding secrets has neither required reviewers nor a branch policy, because anyone who can push a workflow can then read those secrets.
- **FR-006**: Forking, templating or migrating a repository MUST NOT copy its environments, secrets or variables. Deleting an environment or repository MUST delete its environment secrets and variables.

#### Targeting an environment and receiving secrets [1.28]

- **FR-007**: A job MUST be able to declare an environment by name, or by name and URL, including through expressions available before the job starts. A job whose environment cannot be resolved MUST fail without running.
- **FR-008**: Any workflow in the repository MAY name any environment, but naming one MUST NOT grant access by itself. Secrets and variables MUST be provided only to a job that declared the environment, and only after every protection rule has been satisfied for that specific deployment.
- **FR-009**: No environment secret or variable may be sent to a runner, or used in evaluating any workflow expression, before release. A held deployment MUST NOT be assignable to a runner.
- **FR-010**: Environment values MUST take precedence over repository, organisation and instance values with the same name.
- **FR-011**: Runs triggered by a pull request from a fork MUST be refused by every environment. Approving or re-running a fork run through the existing fork-approval step MUST NOT count as an environment approval.
- **FR-012**: Runs that use the base repository's trusted workflow in response to a pull request MUST be evaluated against the base branch, and MUST be identified to reviewers as triggered from a pull request.
- **FR-013**: Jobs inside reusable or centrally provided workflows MUST resolve environments in the repository where the run takes place and pass the same rules. Environment secrets MUST reach a job in a called workflow only if every caller passes them on under the existing secret-passing rules.

#### Protection rules in general [1.28]

- **FR-014**: All rules on an environment MUST be satisfied before release. They MUST be evaluated independently, and the wait timer and reviewer approval MUST run concurrently.
- **FR-015**: All rules MUST be re-evaluated against the environment's current configuration at the moment of release. Any error or uncertainty in evaluation MUST leave the deployment held.
- **FR-016**: Each decision MUST apply to exactly one deployment, identified by run, attempt, job, environment and commit. It MUST NOT satisfy a rule for any other deployment, except for the re-runs described in FR-027.
- **FR-017**: Jobs unrelated to a held job MUST continue normally. The run MUST be shown as `awaiting_approval` when held deployments are the only thing it is waiting for.

#### Required reviewers [1.28]

- **FR-018**: An environment MUST be able to name users and teams as reviewers and require N approvals (default 1, minimum 1). Saving MUST be refused if fewer than N distinct eligible people are configured.
- **FR-019**: To approve, a person MUST be a configured reviewer, directly or through a current team membership, AND have write access to the repository's Actions at the time of the decision and at release. Being a repository or instance administrator MUST NOT be sufficient.
- **FR-020**: The following people MUST NOT be able to approve a deployment: whoever triggered the run, whoever triggered the current attempt, and the author or committer of the deployed commit where they match a user account. There is no setting to disable this.
- **FR-021**: Each person MUST count at most once towards N. Decisions MUST NOT be accepted from automatic job tokens or from an administrator impersonating a reviewer.
- **FR-022**: One rejection by any configured reviewer MUST end the deployment, including a rejection by someone who is not permitted to approve it. A reviewer who has approved MUST still be able to reject before release. Both decisions MAY carry a comment.
- **FR-023**: Before deciding, a reviewer MUST be able to see the resolved environment, commit, branch or tag, who triggered it, the workflow definition that will run, and the changes since the last successful deployment to that environment, including workflow changes.
- **FR-024**: Eligible reviewers MUST be notified through Gitea's existing notification channels when a deployment is held. Notifications MUST NOT disclose repository information to people who can no longer read the repository.
- **FR-025**: Reviewers MUST be able to decide several explicitly selected deployments at once from the environment page. Each MUST be authorised, recorded and reported individually, exactly as if decided alone.

#### Wait timers, expiry, branches and re-runs [1.28]

- **FR-026**: A wait timer MUST accept 1 minute to 30 days, start when the deployment is first held, and survive restarts. Held deployments MUST be exempt from the existing abandoned-job cancellation, and MUST expire without running 30 days after their wait timer ends, or 30 days after being held if there is no timer.
- **FR-027**: A re-run MAY reuse the earlier approvals, elapsed timer and gate result only if ALL of these hold: it is the same run, job, environment and commit; the earlier attempt was released by satisfying its rules and then failed or was cancelled; the most recent counted approval, or the release if no approval was required, is no more than 24 hours old; the environment's rules are unchanged; every counted approver is still eligible; and no other deployment to the environment has succeeded since. Otherwise every rule MUST start afresh.
- **FR-028**: Reuse MUST always originate from the original decision, so successive re-runs cannot extend the 24 hours. The branch policy MUST be evaluated again on every re-run.
- **FR-029**: A branch policy MUST accept exact names and glob patterns, configured separately for branches and tags. A run whose ref does not match MUST be refused immediately without notifying reviewers. Pull request refs MUST NOT match a branch pattern.

#### Audit trail [1.28, extended with each later capability]

- **FR-030**: The system MUST record these events in the audit log, filterable as the `actions:environment` family: environment create, update and delete; secret and variable add, update and remove; deployment start, hold, approval, rejection, release, refusal, cancellation, expiry and completion; refused approval attempts; and, in 1.29, gate request, gate result, refused gate callback and break-glass.
- **FR-031**: Every entry MUST record actor, environment, repository and time. Deployment entries MUST also record commit, branch or tag, workflow, run, attempt and job. Release entries MUST list every counted approver and how each rule was met. Rule changes MUST record old and new settings. Secret and variable values and gate credentials MUST never be recorded.
- **FR-032**: Actions taken by the system, such as an elapsed timer, MUST be attributed to the system and not to a person.
- **FR-033**: Recording MUST be a precondition: if the entry for a settings change, decision or release cannot be stored, the action MUST NOT take effect.
- **FR-034**: The feature MUST NOT be able to operate with audit recording switched off. Because recording is off by default today, an instance configured with the feature on and recording off MUST refuse to start with a message naming both settings.
- **FR-035**: Environment entries MUST be tamper-evident: an administrator MUST be able to verify them and detect any altered, inserted, reordered or missing entry. Removal by retention MUST itself be recorded so that it is distinguishable from tampering. Exports MUST contain what is needed to verify them later against the live log.
- **FR-036**: Environment entries MUST be kept for at least 400 days by default, independently of the general audit retention of 30 days. Administrators MAY configure another period. If the general period is longer, it applies.
- **FR-037**: Entries MUST remain complete and readable after the run, environment, repository or user they refer to is deleted. No user interface or API may edit or individually delete entries.

#### API [1.28 unless noted]

- **FR-038**: Environments, protection rules and pending approvals MUST be available under `/repos/{owner}/{repo}/environments`, and a pending deployment MUST be approved or rejected by a `POST` to the run's deployment resource. Every operation MUST enforce the same rules as the web interface.
- **FR-039**: A decision submitted through the API MUST name the specific deployment or deployments it covers, not only the run.
- **FR-040**: [1.29] Deployment history MUST be available through the API with commit, environment, approvers or break-glass administrator, and result, and MUST remain available after the run is deleted. The environment page MUST show basic history from 1.28.

#### External gates [1.29]

- **FR-041**: An environment MUST be able to declare one external gate. When a deployment is held, the system MUST send the gate a request identifying the deployment, run, attempt, environment, commit and actor, which the receiver can verify came from this instance.
- **FR-042**: A gate decision MUST be accepted only with proof that it comes from the configured gate and applies to that specific held deployment. Proof MUST be unguessable, usable once, invalid after the deployment ends, and never displayed to repository users or logged. A run number alone MUST NOT suffice.
- **FR-043**: Following a link MUST NOT be able to submit a gate decision. Refused callbacks MUST NOT reveal whether a run or deployment exists.
- **FR-044**: Gate requests MUST obey the instance's outbound network policy for webhooks, including for redirects and on every delivery. Repository users MUST see only delivery status, not response content.
- **FR-045**: Failed deliveries MUST be retried a limited number of times. Failure, timeout or an unrecognised reply MUST leave the deployment held, and a repository admin MUST be able to resend the request.
- **FR-046**: A gate approval MUST satisfy only the gate rule and never count as a reviewer. A gate rejection MUST end the deployment.

#### Break-glass [1.29]

- **FR-047**: Only an instance administrator acting as themselves, not through impersonation or an automatic job token, MUST be able to force a held deployment to proceed. It MUST require a written reason and explicit confirmation, and affect only that deployment.
- **FR-048**: Break-glass MUST NOT be recorded or displayed as an approval, MUST NOT carry over to re-runs, and MUST NOT release a deployment refused by FR-011 or FR-029.
- **FR-049**: Repository admins and the environment's reviewers MUST be notified of every break-glass use, including who, why and which rules were bypassed.

#### Organisation environments [1.29]

- **FR-050**: Organisation owners MUST be able to define environments and explicitly select which repositories may use them. The default MUST be none.
- **FR-051**: Only organisation owners MUST be able to change an organisation environment or its secrets. FR-019 and FR-020 apply to its deployments in each repository.
- **FR-052**: When a repository and its organisation define the same name, the repository's definition MUST be used alone. The two MUST never be merged, and the audit log MUST state which was used.

### Key Entities

- **Environment**: A named deployment target owned by a repository or, from 1.29, an organisation. Has an optional URL, secrets, variables and protection rules.
- **Environment secret / variable**: A named value belonging to exactly one environment. Secrets are write-only.
- **Protection rules**: Required reviewers with a count, wait duration, branch and tag patterns and, from 1.29, an external gate.
- **Deployment**: One attempt of one job against one environment at one commit. Has a state (held, released, running, or an outcome: succeeded, failed, rejected, refused, cancelled, expired) and outlives its run.
- **Decision**: An approval or rejection by one person on one deployment, with time and optional comment. Never edited after it is made.
- **Gate request** [1.29]: The question sent to an external system about one deployment, and its answer.
- **Break-glass record** [1.29]: Administrator, reason and bypassed rules for one deployment.
- **Audit entry**: A tamper-evident record of an environment event, independent of the lifetime of whatever it describes.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In testing across all trigger types, 0 jobs obtain an environment's secrets without declaring it and satisfying all of its rules.
- **SC-002**: 0 deployments are released on the approval of someone who triggered or authored them, or by fewer than N distinct eligible people.
- **SC-003**: 100% of deployments to environments with required reviewers have matching approvals or a break-glass record in the audit log.
- **SC-004**: An auditor who has not used the feature can name the approver, time and commit of any deployment from the last 12 months in under 2 minutes, using only the audit log.
- **SC-005**: 100% of single-entry alterations and deletions made to stored environment entries in testing are detected by verification.
- **SC-006**: A repository admin can set up a protected production environment with one secret, one reviewer and a branch rule in under 5 minutes, without documentation.
- **SC-007**: 95% of deployments become available to a runner within 30 seconds of their last rule being satisfied, and none is ever released early.
- **SC-008**: A reviewer can review and decide 10 held deployments from one page in under 5 minutes.
- **SC-009**: At least 90% of re-runs of failed deployments within 24 hours of approval, where nothing has changed, proceed without contacting an approver.
- **SC-010**: Within one quarter of adoption, at least 95% of production deployments in pilot repositories pass through at least one protection rule.
- **SC-011**: With the feature disabled, 100% of existing Actions workflows behave as before.
- **SC-012**: [1.29] 100% of forged, replayed and misdirected gate decisions in testing are refused.

## Assumptions

### Deviations from the PRD

These need confirmation by Product and by the scheduled security review. The spec stands as written until then.

| PRD section | PRD text | This specification | Reason |
|---|---|---|---|
| 6.2 | Any job may use any environment, as with repository secrets | Any job may name one, but fork runs are refused and admins are warned about unprotected secrets (FR-005, FR-008, FR-011) | G1, G6: a developer can edit a workflow on any branch, so naming an environment cannot be authorisation |
| 6.3 | A reviewer with write access may approve; self-approval is not mentioned | The person who triggered or authored the deployment cannot approve it, and one person counts once (FR-020, FR-021) | G6 requires "genuine independent review" |
| 6.3 | Approvals are recorded against the run | Approvals apply to one deployment (FR-016) | A run can target several environments, so approving staging would release production |
| 6.4 | A re-run of an approved run never needs approval | Reuse is limited to 24 hours and to unchanged conditions (FR-027) | An unlimited pass would let anyone redeploy an old commit later, without review |
| 6.5 | The callback is identified by run ID in the address | The callback must be authenticated and is valid once for one deployment (FR-042, FR-043) | Run IDs are guessable, so anyone could approve a deployment |
| 6.5 | The gate URL bypasses the outbound allow-list | Gate calls follow the webhook network policy (FR-044) | G6: a repository admin could otherwise make the server call internal systems. Operators can allow-list a real internal gate |
| 6.6 | Break-glass clears the gates; the listed audit events omit it | A reason, an audit entry and notifications are mandatory (FR-047 to FR-049) | G3, and the PRD's own audit completeness metric |
| 6.6 | Events go to the audit log | Recording is mandatory, tamper-evident and kept for 400 days (FR-033 to FR-036) | Today recording is off by default, best-effort and pruned after 30 days, which cannot support a quarterly audit |

### Resolved open questions

- **Secret visibility**: Write-only for everyone, matching existing Actions secrets. Only names and dates are shown.
- **Environment claims in OIDC tokens**: Deferred to 1.29. In 1.28, tokens do not mention the environment, so external systems must not rely on them to prove that a gate was passed. When added, the claim must be issued only after release.
- **Reviewer removed mid-approval**: Their approval stops counting, and N does not change (FR-015, FR-019).

### Other decisions

- **Unknown environments fail** instead of being created automatically as on GitHub, so that a typo cannot bypass protection. Today `environment:` is accepted and ignored, so workflows that already use it need matching environments when the feature is enabled. Release notes must say so.
- **Self-approval cannot be enabled**, unlike GitHub and GitLab, where it is configurable. Teams of one can use branch policies and timers instead.
- **Write access for reviewers** is kept from the PRD, although GitHub needs only read access. Sofia therefore needs write access to Actions, but not to code.
- **Repository admins can weaken rules** and then deploy. They already control repository secrets, so this is not new access, and the audit log records each change.
- **Glob patterns and branch creation**: Anyone able to push a branch or tag that matches a policy can attempt a deployment. Admins are expected to protect matching branches and tags.
- **Limits** of 30 days for timers follow GitHub. The 24-hour reuse window, 30-day expiry and 400-day retention are chosen defaults. 400 days matches the existing retention of Actions runs.
- **Tamper evidence** detects changes made to stored records. It cannot by itself stop someone with full control of the server and its keys from rebuilding the log, so organisations needing that assurance should keep regular exports elsewhere.
- **Auditor access** uses the existing permissions for viewing and exporting audit logs. No new auditor role is added.
- **Runner isolation** remains the operator's responsibility. Once a job is released, a compromised or shared runner can read the secrets given to it.
- **Approval covers the commit and workflow definition**, not the later content of third-party actions referenced by a movable tag.

### Dependencies

- Existing Actions features: secrets, variables, runs and attempts, fork approval, reusable workflows and concurrency groups.
- The existing audit log, notification channels, team and repository permissions, and outbound network policy.

### Out of scope

- Deployment orchestration, infrastructure provisioning and a change-management product.
- Automated rollback. Re-running an earlier successful deployment is possible and needs a new approval.
- Progressive or canary helpers and richer deployment views, planned for 1.30.

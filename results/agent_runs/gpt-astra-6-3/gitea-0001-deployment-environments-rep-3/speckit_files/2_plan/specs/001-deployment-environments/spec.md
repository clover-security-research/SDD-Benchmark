# Feature Specification: Deployment Environments & Approval Gates

**Feature Branch**: Detached checkout at `23836eb610`  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Product requirements v0.3, 14 November 2026, [tracking issue](https://github.com/go-gitea/gitea/issues/19700)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Isolate deployment credentials (Priority: P1)

Ravi configures staging and production under Settings → Environments. Dana deploys to staging without exposing production credentials.

**Why this priority**: Credential isolation is needed even without human review.

**Independent Test**: Run a trusted workflow with staging, production and untargeted jobs using distinct test values under the same names.

**Acceptance Scenarios**:

1. **Given** unprotected staging, **when** a trusted job declares `environment: staging`, **then** it proceeds immediately with only staging's environment values. The untargeted job receives neither set.
2. **Given** a fork or untrusted contribution, **when** someone approves its ordinary workflow run, **then** its deployment job remains ineligible even for unprotected staging.
3. **Given** a saved secret, **when** Ravi replaces it, **then** he sees its name and change time only and the next eligible job receives the replacement.

### User Story 2 - Review the exact release (Priority: P1)

Sofia compares a proposed production release with the last successful deployment and decides whether it may proceed.

**Why this priority**: Independent review prevents unilateral releases by writers.

**Independent Test**: Require two reviewers, including a team, and exercise approval and rejection on separate runs.

**Acceptance Scenarios**:

1. **Given** Dana triggered a release and is on the team, **when** Dana tries to approve or an unrelated writer votes, **then** neither vote counts. Sofia's direct and team memberships together yield one vote.
2. **Given** Sofia approved, **when** another eligible reviewer approves, **then** the job proceeds if all other rules pass. A rejection while held instead ends that attempt.
3. **Given** several selected runs including one already cancelled, **when** Sofia confirms their individual release details in a batch, **then** each valid vote is recorded separately and the cancelled item reports no change.
4. **Given** a failed approved job, **when** Dana retries it from the run page, **then** reviewers receive a new request even for the same commit.

### User Story 3 - Enforce release windows and refs (Priority: P1)

Ravi permits release branches only and gives operators ten minutes to observe staging.

**Why this priority**: An early vote cannot substitute for observation or source restrictions.

**Independent Test**: Compare a release branch, a matching tag and a feature branch under a ten-minute rule.

**Acceptance Scenarios**:

1. **Given** a branch rule for `release/*`, **when** `release/v1` is submitted as a tag or a feature branch targets production, **then** both are denied before review.
2. **Given** an allowed branch approved after two minutes, **when** ten minutes have elapsed since entering the hold, **then** the job becomes eligible. If approval is still missing it remains held.

### User Story 4 - Reconstruct a deployment (Priority: P1)

Mina needs evidence of who authorized each release and what ran.

**Why this priority**: Evidence must exist from the first pilot.

**Independent Test**: Give Mina only audit access and compare her reconstruction with known successful, denied and retried releases.

**Acceptance Scenarios**:

1. **Given** two jobs in one run, **when** Mina filters environment events, **then** she can distinguish their commits, targets, decisions, waiting times and outcomes.
2. **Given** an environment is deleted, **when** Mina reviews past events, **then** records remain attributable and any alteration or omission is detectable.

### User Story 5 - Share controls and automate decisions (Priority: P2)

An organisation owner publishes a shared target. A change manager evaluates each request and release staff inspect history through automation.

**Why this priority**: Shared governance extends the pilot across repositories in 1.29.

**Independent Test**: Use two inheriting repositories and one change service with separate pending requests.

**Acceptance Scenarios**:

1. **Given** two pending deployments, **when** the service approves one, **then** only that attempt satisfies its external rule. Replaying the decision against the other changes nothing.
2. **Given** an unavailable service, **when** delivery fails, **then** the run displays the unresolved gate and stays held. An authenticated rejection ends the attempt.
3. **Given** a history reader for one repository, **when** they query the shared target, **then** only that repository's deployments appear.

### User Story 6 - Ship an emergency fix (Priority: P2)

An instance administrator releases a specific incident fix while reviewers are unreachable.

**Why this priority**: Exceptional release authority requires complete audit coverage first.

**Independent Test**: Hold two jobs and override one with an incident reason.

**Acceptance Scenarios**:

1. **Given** a repository administrator, **when** they request emergency release without instance authority, **then** both jobs remain held.
2. **Given** an instance administrator confirms one eligible attempt, **when** its reason and bypassed gates are recorded, **then** only that job proceeds and later votes have no effect.

### Edge Cases

- With the feature disabled, management and deployment requests are refused while ordinary jobs continue. With it enabled, automated and interactive requests by the same actor must yield identical decisions.
- A blocked gate destination receives no request. A forged callback leaves the hold intact. Failure to record authorization prevents both normal and emergency release.

- A deleted or recreated target cannot inherit pending decisions. A moved ref cannot silently change the reviewed commit.
- A departing reviewer loses their pending vote. If quorum becomes unreachable, show the shortfall and keep the hold.
- Concurrent final votes, timer expiry and callbacks can release a job at most once. Cancellation or rejection already accepted prevents release.
- On first deployment show the full proposed revision and explicitly identify the missing baseline. If comparison fails, withhold approval until review is possible.

## Requirements *(mandatory)*

### Functional Requirements

#### 1.28 pilot

- **FR-001**: Ship disabled by default under `[actions] ENVIRONMENTS = false`. Disabled instances preserve existing workflow behavior for jobs without targets, hide management and prevent environment release or value delivery, including pending attempts. Explain unsupported targets.
- **FR-002**: Only repository administrators may create, inspect configuration, edit or delete local environments in Settings → Environments. Require a nonblank name unique ignoring case within scope. Support an optional display URL, secrets, variables and independent optional rules. Reject invalid patterns, negative waits and nonpositive reviewer thresholds.
- **FR-003**: Administrators may list secret names and change times, set, replace or remove secrets and read or change variables. Keep secrets confidential in storage and write-only through management surfaces. Mask known secret values in logs and exclude them from notifications, history, audit and gate messages.
- **FR-004**: Resolve each declared target within the job's repository and eligible inherited scope. Fail unknown, ambiguous or inaccessible targets visibly without creating a target or falling back to an unprotected job.
- **FR-005**: Any repository workflow may name a target. Require existing Actions execution and secret eligibility plus trusted source and workflow context before deployment. Deny fork and untrusted contributions even after ordinary run approval, including through reusable workflows and retries. Naming a target, voting or overriding cannot expand repository or token privileges.
- **FR-006**: Supply environment values only to the executing target job after authorization. Never supply them during evaluation, waiting or to sibling or downstream jobs by inheritance. Within each kind, environment values take precedence over repository then organisation values for that job alone.
- **FR-007**: Identify each deployment by repository, run, individual job, attempt, environment identity, exact commit, source ref and workflow revision. Keep the job undispatched until all applicable rules pass. Show `awaiting_approval` on the run while any job waits, with outstanding rules, vote count and remaining wait. Independent jobs may continue.
- **FR-008**: Check the actual triggering branch or tag against allowed names or whole-name globs of the same kind before contacting reviewers or external services. Any matching rule suffices. A configured restriction denies missing or unmatched refs. A single star excludes slash and a double star spans directories.
- **FR-009**: Measure the configured wait from entry into the hold, concurrently with review and external checks. Preserve elapsed time across interruptions. Recheck all conditions before dispatch and release automatically when satisfied. Jobs without rules need no hold.
- **FR-010**: Notify configured eligible users and team members on entry to review. Require N distinct currently eligible human approvals, default one when reviewers are configured. Require both designation and repository write access. Exclude the initiator, retry requester and author of the proposed change from approval. Count each person once across memberships.
- **FR-011**: Show reviewers the repository, environment, job, attempt, actor, commit, workflow and diff from the last successful deployment to that target in that repository. Allow eligible reviewers to approve or reject on the run page. A single accepted rejection is final for the pending attempt.
- **FR-012**: Allow explicit batch selection on the environment page with review details for every item. Recheck eligibility and the displayed revision and attempt for each decision. Report each outcome independently. Never include subsequently arrived requests.
- **FR-013**: Revalidate membership, write rights and source eligibility at release. Discard and audit invalidated votes. Cancel pending attempts on target deletion, protection changes or changes to the reviewed revision. Require a fresh attempt under current rules. Never transfer decisions between jobs, targets or attempts.
- **FR-014**: Let authorized run operators retry a failed deployment or repeat an earlier success at its recorded revision. Restart every gate and wait. Preserve previous outcomes. Cancellation ends pending requests without delivering values. Ignore stale or duplicate decisions and prevent duplicate starts.
- **FR-015**: Provide authorized auditors a tamper-evident, append-only record filterable by `actions:environment`. Record creation, edits, deletion, secret and variable changes, deployment requests, holds, every rule evaluation and result, votes, invalidations, denials, cancellations, starts and completions, including failures and retries. Record rejected authorization attempts and later-release events from their introduction.
- **FR-016**: Record time, actor (including service or system), scope, repository, environment identity and name, action, result and reason. Include deployment identity from FR-007, applicable policy and initiating actor for deployment events. Mark unrelated fields in configuration events explicitly inapplicable. Retain evidence across deletion for the instance audit retention period. Make alteration or removal detectable by auditors. Block release if authorization evidence cannot be recorded.
- **FR-017**: Give authorized automation equivalent repository environment and protection management, pending review listing and run deployment approval or rejection with the same visibility, identity checks and audit guarantees as interactive actions.

#### 1.29 extension

- **FR-018**: Only organisation owners manage shared targets inherited by their repositories. Show ownership and inherited rules to repository administrators without granting edit or secret read access. Reject local shadowing and block conflicting existing names until owners resolve them. Keep decisions and comparison baselines repository-specific.
- **FR-019**: Allow an environment administrator to configure an external gate. For each eligible attempt send the configured service a request identifying repository, run, job, attempt, environment, commit and actor. Enforce instance outbound destination restrictions on every delivery and redirect. Display and audit blocked or failed delivery without granting approval.
- **FR-020**: Hold until an authenticated decision from the configured service matches the outstanding request and exact deployment. A run identifier alone grants no authority. Reject mismatched, forged, repeated, expired or late decisions without changing state. Approval satisfies only this rule. Rejection terminates the attempt. Missing or invalid responses never count as consent.
- **FR-021**: Allow only an instance administrator to confirm emergency release of one held attempt after inspecting its revision and outstanding gates and supplying a reason. Record administrator, reason, time and each skipped review, timer or external check before release. Preserve prior evidence. Never override source, branch, secret eligibility, cancellation or rejection. Show emergency release distinctly in history.
- **FR-022**: Provide authorized repository readers complete deployment history through automation, including environment, commit, attempt, approvers, times, gate results, overrides and final outcome. Restrict pending review details to designated writers and administrators. Enforce repository boundaries on all operations.

### Key Entities

- **Environment** owns a scoped name, optional link, confidential secrets, variables and protection rules.
- **Deployment attempt** links one job execution to one target and immutable release details, with status and timing.
- **Gate decision** links one rule and attempt to evidence, a human or service identity, time and outcome.
- **Audit event** preserves attributable configuration or deployment evidence independently of the live target.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Across pilot isolation trials, zero untrusted, untargeted, wrong-target or still-held jobs receive environment values.
- **SC-002**: During the pilot, at least 99% of started production deployments in repositories defining production pass a configured gate. Report ungated and emergency starts separately in the same denominator.
- **SC-003**: Every protected start has evidence of every required pass or authorized exception. Every ungated start records the absence of rules. No early starts occur in timer trials.
- **SC-004**: Operators can calculate median and 95th percentile hold time per environment for every completed pilot week, distinguishing rejected and cancelled attempts from releases.
- **SC-005**: In a sample of 20 attempts, Mina can identify the revision, decision makers, time and outcome from audit evidence alone for all 20 within 30 minutes and detect a removed or changed record in a controlled copy.
- **SC-006**: At least four of five pilot reviewers can explain what changed and correctly approve or reject a requested release without assistance in under five minutes.

## Assumptions

- The 1.28 pilot depends on existing Actions trust decisions, repository permissions, team membership, notifications and revision comparisons. Audit evidence is required from launch. External decisions, shared environments, full history and emergency release follow in 1.29. Environment-specific OIDC claims are deferred to separate 1.29 consideration.
- Secrets are write-only for administrators. Variables are non-secret. Approved deployment code is entrusted with delivered values. Administrators should protect sensitive targets because trusted writers can otherwise deploy immediately.
- Independent review and traceability take precedence over the draft's run-wide approval reuse. Every retry needs fresh evidence because permissions, secrets and execution inputs can change. Removed reviewers cease counting immediately. A batch is a convenience for individually reviewed decisions.
- Instance outbound controls and authenticated attempt-specific callbacks take precedence over the proposed allow-list exemption and run-only callback. Requests expire when the attempt leaves the hold. Service outages require recovery, cancellation or an authorized emergency decision.
- Shared targets are available to all repositories in the owning organisation. Owners must trust the participating repositories. Name conflicts fail closed. Emergency authority covers outstanding process checks only.
- The numerical pilot thresholds are proposed acceptance targets. Production means the environment named production, ignoring case. Canary helpers and richer views belong to 1.30. Orchestration, provisioning, automated rollback beyond repeat deployments and change-ticket management are excluded.
- Prior art considered includes [GitHub environment protections](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments) and [GitLab deployment approvals](https://docs.gitlab.com/ci/environments/deployment_approvals/).

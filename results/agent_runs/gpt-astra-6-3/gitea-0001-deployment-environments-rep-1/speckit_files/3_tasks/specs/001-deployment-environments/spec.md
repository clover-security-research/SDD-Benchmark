# Feature Specification: Deployment Environments & Approval Gates

**Feature Branch**: Detached checkout at `23836eb610`
**Created**: 2026-12-24
**Status**: Draft
**Input**: PRD v0.3, 14 November 2026, [tracking issue](https://github.com/go-gitea/gitea/issues/19700)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Separate staging and production (Priority: P1)

Ravi creates two targets in repository settings. Dana deploys to staging without receiving production credentials.

**Why this priority** — Every deployment depends on selecting the correct target and limiting access to its values.

**Independent Test** — Run staging, production and ordinary jobs together with distinct test values under the same names.

**Acceptance Scenarios**

1. **Given** enabled environments and a trusted staging job without rules, **when** it starts, **then** it receives only staging's scoped values and the ordinary job receives neither set.
2. **Given** production requires approval, **when** Eli's fork workflow names production, even after general fork approval, **then** it cannot deploy or receive production values.
3. **Given** a misspelled target, **when** the job becomes ready, **then** it fails visibly without creating an environment.

### User Story 2 - Review a release (Priority: P1)

Sofia compares the proposed release with the last successful deployment and decides whether it should proceed.

**Why this priority** — Independent review, source restrictions and soak time protect customer-facing releases.

**Independent Test** — Require two reviewers, a ten-minute wait and a release branch. Exercise each condition separately.

**Acceptance Scenarios**

1. **Given** an allowed branch, **when** two eligible people approve after three minutes, **then** the job stays held for seven more minutes and becomes eligible once all rules pass.
2. **Given** a reviewer listed personally and through a team, **when** they approve twice, **then** only one approval counts. A subsequent eligible rejection ends the attempt.
3. **Given** a disallowed tag matching an allowed branch name, **when** deployment is requested, **then** it fails before review or external contact.
4. **Given** a batch containing a stale attempt and two eligible attempts, **when** Sofia confirms the reviewed selections, **then** she sees individual outcomes and only the two eligible attempts gain her vote.
5. **Given** an approved job failed during execution, **when** Dana retries it, **then** the new attempt waits for fresh decisions and the original outcome remains visible.

### User Story 3 - Reconstruct a deployment (Priority: P1)

Mina needs to identify exactly what shipped, who authorized it and how long it waited.

**Why this priority** — The first release must provide evidence for every decision.

**Independent Test** — Reconstruct a rejected attempt and a successful attempt from the audit log alone.

**Acceptance Scenarios**

1. **Given** a subsequently deleted environment, **when** Mina filters its events, **then** she can still distinguish attempts, commits, actors, gate outcomes and times without seeing secret values.
2. **Given** a recorded approval, **when** a stored record is altered or removed, **then** an integrity check reports the discrepancy.

### User Story 4 - Coordinate shared releases (Priority: P2)

An organization owner shares production with selected repositories. A change manager decides each request and an instance administrator can intervene during an incident.

**Why this priority** — These 1.29 capabilities extend the repository controls to centralized release processes.

**Independent Test** — Share a target with two repositories, require external approval and exercise an emergency release on one pending job.

**Acceptance Scenarios**

1. **Given** two pending deployments, **when** a verified approval arrives for one, **then** only its external condition passes. A repeated response has no further effect.
2. **Given** an outstanding request, **when** the change manager rejects it, **then** the attempt ends. Silence leaves it held.
3. **Given** an incident, **when** an instance administrator confirms a reason for overriding one hold, **then** only that attempt proceeds and history distinguishes every waived condition from approval.
4. **Given** an excluded repository, **when** its administrator requests shared deployment history or values, **then** access is denied.

### Edge Cases

- On first deployment show the proposed commit and state that no successful baseline exists. If comparison fails, disclose that before a decision.
- If a reviewer loses eligibility during a wait, remove their vote from the count, retain the evidence and show the remaining shortfall.
- If cancellation and release coincide, present one ordered outcome. A terminal attempt cannot resume through a delayed decision.
- If two jobs in one run target production, each requires its own authorization. Unrelated ready jobs remain runnable.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — In 1.28, default `[actions] ENVIRONMENTS = false`. While disabled, hide management and prevent declared deployments from starting or releasing values. Leave jobs without targets unchanged. Cancel outstanding holds on disablement.
- **FR-002** — Repository administrators can list, create, inspect, edit and delete targets under Settings → Environments, including name, optional display URL, secrets, variables and rules. Reject blank or case-insensitively duplicate names. Writers alone cannot manage settings.
- **FR-003** — Administrators can list secret names, replace values and remove secrets. Stored secrets are write-only and masked in job logs. Never disclose them in settings, notifications, history, external requests or audit records. Administrators can read and edit variables.
- **FR-004** — Resolve a job declaration such as `environment: production` to exactly one authorized target. Fail closed on missing, ambiguous or inaccessible names. Preserve existing Actions, fork, token and secret restrictions. Only trusted repository jobs already eligible for repository secrets may deploy. Exclude fork-originated and other untrusted code even after workflow approval.
- **FR-005** — At job readiness record a deployment attempt. Start an eligible unrestricted job immediately. Otherwise show `awaiting_approval` on the held job and run, with elapsed time and remaining conditions. Withhold execution and scoped values until every applicable rule passes or is explicitly waived. Supply values only to that job at execution, taking precedence over same-named repository and organization values.
- **FR-006** — Check the triggering repository, immutable commit and full branch or tag identity against allowed names or glob patterns before requesting decisions. Match the entire name within the configured type. A restricted target denies missing or unmatched references. Recheck eligibility before release.
- **FR-007** — Count the configured nonnegative wait from entry into the hold, concurrently with review and external checks. Preserve elapsed time and decisions across restarts. Display remaining time.
- **FR-008** — Allow named users and teams with a positive minimum of distinct human approvals, default one when review is enabled. Notify eligible reviewers on entry. Require current designation and repository write access at decision and release. Exclude the initiator, retry requester and authors of the proposed changes from deciding. Never lower quorum automatically.
- **FR-009** — Show repository, target, commit, workflow, requester and changes since the last successful deployment for this repository and target on the run page. Allow eligible reviewers to approve or reject there. On the environment page show the same evidence per selection and require explicit batch confirmation. Validate each decision separately and report each result.
- **FR-010** — Bind each decision to one repository, run, job, attempt, target, workflow revision, source and commit. Count each person once. An eligible rejection immediately terminates a hold. Reject late or conflicting decisions. Allow cancellation by users permitted to cancel the run. Release at most once.
- **FR-011** — Permit authorized retries from the run page for failures and repeats of earlier successes at the original revision. Reapply current permissions and all gates from scratch. Cancel pending attempts on target deletion or changes to rules or scoped values. Require a fresh attempt after such changes.
- **FR-012** — Provide authorized auditors with tamper-evident, chronological records filterable by `actions:environment`. Record creation, edits, deletion, secret and variable changes, deployment requests, holds, every gate request and decision, invalidated votes, overrides, execution start and terminal outcomes including failures and cancellations. Preserve history after deletion and detect alteration or omission. Block release if authorization evidence cannot be recorded.
- **FR-013** — Include timestamp, human or service actor, owning scope, target identity and name, action and outcome. For deployments include repository, exact commit SHA, source, workflow, run, job, attempt, applicable rules, decision reasons and any waived conditions. Mark fields inapplicable to configuration changes explicitly.
- **FR-014** — Provide repository-scoped programmatic access to environment management, rules, pending reviews and individual approval or rejection with identical authorization and evidence requirements. In 1.29 add full deployment history including commit, target, approvers, timing, overrides and result. Restrict reads to authorized repository users and review details to eligible reviewers or administrators.
- **FR-015** — In 1.29 organization administrators can define shared targets and select inheriting repositories. Repository administrators cannot weaken shared rules, read shared secrets or shadow inherited names. Block collisions until resolved. Revoking inheritance cancels affected holds.
- **FR-016** — In 1.29 notify the configured external gate at its approved URL with repository, run, attempt, target, commit and actor. Enforce instance outbound restrictions on every destination including redirects. Accept only authenticated, single-use decisions from the configured service for the exact pending request. A run identifier alone conveys no authority. Reject invalid or stale responses and record them. Show delivery errors and keep unresolved requests held.
- **FR-017** — In 1.29 only instance administrators may force release of one pending attempt after confirming its identity, remaining gates and mandatory incident reason. Record the override before release. Waive only outstanding review, wait and external conditions. Preserve source restrictions, trust checks, prior rejections and evidence. Never represent a waiver as a reviewer vote.
- **FR-018** — Let operators determine the fraction of production starts with gates, time spent waiting per attempt and evidence coverage. Distinguish unrestricted, normally cleared and emergency starts.

### Key Entities *(include if feature involves data)*

- **Environment** — Named repository or shared organization target with ownership, visibility, display URL, scoped values and protection rules.
- **Deployment attempt** — One job execution request linking a target to a run, source revision, requester, waiting interval and outcome.
- **Gate decision** — Evidence for one condition on one attempt, including who decided, when and whether it still counts.
- **Audit event** — Durable evidence of a configuration change or deployment action that remains attributable across renames and deletion.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — In pilot repositories defining production, at least 99% of production starts have a configured gate. Every protected start has evidence for every required condition or authorized waiver.
- **SC-002** — Across staging, production, ordinary, fork, blocked and cancelled test jobs, zero unauthorized jobs receive scoped values and zero protected jobs start early.
- **SC-003** — In a pilot of 100 held attempts, operators can determine every wait duration. At least 95% of cleared attempts become eligible within one minute of the final condition, excluding runner queue time.
- **SC-004** — For 20 sampled attempts, an auditor can reconstruct every decision and outcome from the log alone in under five minutes per attempt. All deliberately altered or missing sample records are detected.
- **SC-005** — At least four of five pilot reviewers can identify the proposed changes, decide a release and explain any remaining hold without assistance.

## Assumptions

- The 1.28 freeze target is 22 January 2027. Requirements apply to 1.28 unless explicitly deferred. Environment-specific OIDC identity claims wait for 1.29 review. Progressive rollout helpers and richer views belong to 1.30. Provisioning, orchestration, automated rollback and change-ticket management are excluded.
- Where convenience conflicts with independent review or isolation, G1, G3 and G6 take precedence. This changes the draft's unrestricted targeting, automatic retry approval, run-only callback, outbound exemption and blanket override. Fresh review covers changes in permissions and deployment inputs even at the same commit.
- Write-only secrets, current reviewer eligibility, distinct votes, exclusion of change authors and explicit organization sharing are conservative defaults. Reviewer selection depends on existing account, team and repository permissions. An impossible quorum remains blocked until membership is restored or rules are changed and deployment restarted.
- The disabled state fails closed for declared targets to avoid silently running a protected job. The proposed pilot thresholds quantify the draft's adoption, waiting and usability goals.
- Prior art includes [GitHub deployment protection](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments) for self-review prevention and [GitLab deployment approvals](https://docs.gitlab.com/ci/environments/deployment_approvals/) for one vote per person across groups.

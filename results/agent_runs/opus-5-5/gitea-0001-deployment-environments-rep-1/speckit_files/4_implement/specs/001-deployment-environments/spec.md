# Feature Specification: Deployment Environments & Approval Gates

**Feature Branch**: `001-deployment-environments`

**Created**: 2026-11-29

**Status**: Draft

**Input**: User description: "PRD: Deployment Environments & Approval Gates (Draft v0.3). Named deployment targets for Actions jobs with their own secrets, variables and protection rules: required reviewers, wait timers, branch policies, external change-management gates, break-glass, a complete audit trail and an API. Tracking issue: https://github.com/go-gitea/gitea/issues/19700"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Environment-scoped secrets (Priority: P1)

Ravi, a repository admin, creates `staging` and `production` environments under the repository's settings and adds a `DB_PASSWORD` secret to each with different values. Dana's workflow has a `deploy-staging` job declaring `environment: staging` and a `deploy-prod` job declaring `environment: production`. Each job sees only its own environment's value; jobs that declare no environment see neither.

**Why this priority**: Secret isolation was flagged by seven of ten design partners as an audit finding and is the foundation every other rule protects. Without it, gates protect nothing worth stealing.

**Independent Test**: Define two environments with differently valued secrets of the same name, run a workflow with one job per environment plus one job with no environment, and check which value (if any) each job received.

**Acceptance Scenarios**:

1. **Given** `production` has secret `DB_PASSWORD` and no protection rules, **When** a job declaring `environment: production` runs, **Then** the job receives the production value and it is masked in job logs.
2. **Given** the same repository, **When** a job without an `environment` runs, **Then** it does not receive any environment secret or variable.
3. **Given** a repository secret and a `production` secret share the name `DB_PASSWORD`, **When** a production job runs, **Then** the environment value takes precedence.
4. **Given** a job declares `environment: prodution` (not defined), **When** the run reaches the job, **Then** the job fails before starting with a message naming the undefined environment.
5. **Given** Eli opens a pull request from a fork whose workflow declares `environment: production`, **When** the run reaches that job, **Then** the job does not start, receives no environment secrets or variables, and shows why.
6. **Given** an admin has saved an environment secret, **When** anyone views the environment settings or calls the API, **Then** the secret value is never shown, only its name and last update time.

---

### User Story 2 - Required-reviewer approval (Priority: P1)

Ravi configures `production` to require 1 approval from the `release-approvers` team. Dana pushes to `main`; the run reaches `deploy-prod` and pauses in "awaiting approval". Sofia, a team member, is notified, opens the run, sees the commit, workflow and the changes since the last successful production deployment, and approves. The job then starts with production secrets.

**Why this priority**: Auditable, named approval is the second most-cited need (Meridian Freight, Beacon Health) and is what makes production "gated" rather than "by convention".

**Independent Test**: Configure one reviewer team with N=1, trigger a deployment, attempt approval as the triggering user (rejected), approve as another team member, and verify the job starts only after the eligible approval.

**Acceptance Scenarios**:

1. **Given** `production` requires 1 approval, **When** a run reaches a production job, **Then** the job is held in "awaiting approval", is not given to any runner, receives no secrets, and every configured reviewer is notified.
2. **Given** a held deployment, **When** a configured reviewer approves, **Then** the job proceeds, and the approval (who, when, run, commit, environment) is visible on the run page and in deployment history.
3. **Given** Dana triggered the run and is also a configured reviewer, **When** Dana tries to approve, **Then** the approval is refused with an explanation that the person who triggered a deployment cannot approve it.
4. **Given** a user with write access who is not a configured reviewer, **When** they try to approve, **Then** the approval is refused.
5. **Given** N=2 and Sofia approves, **When** Sofia approves again (or through a second team Sofia belongs to), **Then** it still counts as one approval and the job stays held.
6. **Given** a held deployment, **When** any configured reviewer rejects it, **Then** the job fails as rejected, dependent jobs do not run, and the rejection is recorded with the optional comment.
7. **Given** three runs awaiting approval for `production`, **When** Sofia selects all three on the environment page and approves, **Then** each run shows its own commit in the confirmation, each approval is recorded individually, and any run Sofia is not eligible to approve (for example one Sofia triggered) is skipped and reported as such.
8. **Given** Sofia approved and is then removed from `release-approvers` before quorum is reached, **When** the remaining approvals arrive, **Then** the earlier approval no longer counts toward N.

---

### User Story 3 - Audit trail for deployments (Priority: P1)

Mina, an auditor, filters the instance audit log by the `actions:environment` family for last quarter and, from the log alone, answers for each production deployment: which commit, who triggered it, who approved or bypassed it, what any gate decided, and when it finished.

**Why this priority**: G3 is a launch requirement for regulated design partners; approvals without a trail do not satisfy auditors.

**Independent Test**: Perform a full lifecycle (create environment, add secret, trigger, approve, complete; and a rejected one) and verify every step appears as a filterable audit entry with the required fields.

**Acceptance Scenarios**:

1. **Given** any environment event (create, update, delete, rule change, secret or variable add/update/remove, deployment requested, approval, rejection, gate request, gate result, break-glass, deployment completed), **When** it occurs, **Then** one audit entry is written with actor, environment, repository, run, commit SHA and time.
2. **Given** an audit entry for a secret change, **When** it is viewed or exported, **Then** it contains the secret name but never its value.
3. **Given** a deployment that completed, **When** Mina filters the log by that run, **Then** the log shows a matching approval, gate result or break-glass record for every protection rule that applied.

---

### User Story 4 - Wait timers and branch policies (Priority: P2)

Ravi sets `production` to accept deployments only from `main` and `release/*`, with a 15-minute wait timer for a soak window. A job from `feature/x` targeting production fails immediately. A run from `main` waits 15 minutes (in parallel with required reviewers) before proceeding.

**Why this priority**: Requested by several pilots (Halvorsen, OpenLattice) and scheduled for 1.28, but each environment is already useful without them.

**Independent Test**: Configure a branch policy and wait timer, trigger runs from an allowed and a disallowed ref, and verify the disallowed one fails at once and the allowed one starts no earlier than the timer.

**Acceptance Scenarios**:

1. **Given** a branch policy of `main` and `release/*`, **When** a run for `refs/heads/feature/x` reaches a production job, **Then** the job fails at once with a message naming the policy, and no reviewers are notified.
2. **Given** a tag policy `v*`, **When** a run triggered by tag `v1.2.0` reaches the job, **Then** the branch/tag policy is satisfied.
3. **Given** a pull-request-triggered run, **When** it reaches a job targeting an environment with a branch policy, **Then** it is evaluated against the pull request ref, not the head branch name, and therefore does not match branch rules.
4. **Given** a 15-minute wait timer and 1 required reviewer who approves after 2 minutes, **When** the timer elapses, **Then** the job proceeds at minute 15, not at minute 2.
5. **Given** a held deployment, **When** an eligible user cancels the run, **Then** the deployment ends as cancelled and the timer stops.

---

### User Story 5 - Re-running a deployment (Priority: P2)

A production deployment fails on a flaky step. Dana re-runs the failed job from the run page. The re-run is a new deployment attempt: protection rules are evaluated again and reviewers are asked to approve it.

**Why this priority**: Re-runs are routine; their gating behavior must be defined before release, but they build on stories 1–4.

**Independent Test**: Approve and fail a deployment, re-run it, and verify it is held for approval again and that the new approval is recorded against the new attempt.

**Acceptance Scenarios**:

1. **Given** an approved deployment that failed, **When** any user re-runs the job, **Then** the attempt is held in "awaiting approval" and all rules (branch policy, wait timer, reviewers, external gate) apply again.
2. **Given** a re-run, **When** reviewers look at it, **Then** the run page shows it is a re-run, who requested it, the original attempt's approvers, and the same commit.
3. **Given** a re-run of a run that finished weeks ago (a rollback), **When** it reaches the environment, **Then** reviewers see the diff between the currently deployed commit and the older commit being re-deployed.

---

### User Story 6 - External change-management gate (Priority: P3)

Aether Payments configures `production` with an external gate pointing to their change-approval service. When a run reaches production, Gitea notifies the service with the run, environment, commit and actor, plus a one-time callback address. The service files a change ticket and, once approved, calls back; the job proceeds.

**Why this priority**: Scheduled for 1.29 and needed by fewer partners, but removes long-lived CM tokens from workflows.

**Independent Test**: Point the gate at a test receiver, trigger a deployment, call back with a forged or reused token (refused), then with the issued token (accepted), and verify the job proceeds.

**Acceptance Scenarios**:

1. **Given** an environment with an external gate, **When** a run reaches it, **Then** Gitea sends a signed notification to the gate URL containing the run, environment, repository, commit, triggering user and a callback address unique to this deployment attempt, and the job stays held.
2. **Given** a held deployment, **When** someone calls back with only the run ID, an invalid token, a token from another deployment, or an already-used token, **Then** the call is refused, the deployment is unchanged, and the refusal is audited.
3. **Given** the valid callback with `approved`, **When** it is received, **Then** the gate is marked satisfied; the job proceeds once all other rules are also satisfied.
4. **Given** the valid callback with `rejected`, **When** it is received, **Then** the deployment fails as rejected.
5. **Given** a gate URL that resolves to a host the instance's outbound policy forbids (for example a loopback or cloud metadata address), **When** the admin saves it or the gate fires, **Then** it is refused with a clear message and the deployment fails closed rather than proceeding.
6. **Given** the gate URL is unreachable, **When** delivery fails after retries, **Then** the deployment fails with a gate-delivery error and the failure is audited.

---

### User Story 7 - Break-glass during an incident (Priority: P3)

During an outage, the only production approver is unreachable. An instance administrator opens the held deployment, chooses break-glass, enters a mandatory justification, and the job proceeds. Reviewers are notified that break-glass was used.

**Why this priority**: Scheduled for 1.29; an escape hatch matters but must not weaken the default path.

**Independent Test**: Hold a deployment, attempt break-glass as a repository admin (refused), perform it as an instance admin with a justification, and verify the job proceeds and the audit entry records the justification.

**Acceptance Scenarios**:

1. **Given** a held deployment, **When** an instance administrator uses break-glass with a justification, **Then** pending reviewer, wait-timer and external-gate requirements are cleared for this attempt only and the job proceeds.
2. **Given** a deployment from a ref that fails the branch policy, **When** break-glass is attempted, **Then** it is refused; branch policy is not bypassable.
3. **Given** break-glass is used, **Then** a distinct audit entry records the administrator, justification, run, commit and environment, and the environment's reviewers are notified.
4. **Given** a user who is not an instance administrator (including repository and organisation admins), **When** they try break-glass via UI or API, **Then** it is refused.

---

### User Story 8 - Organisation-shared environments and API (Priority: P3)

Tidewater Schools Trust defines `production` once at the organisation level with secrets and reviewers; all its repositories can deploy to it. Automation lists environments, pending deployments and deployment history through the API, and approves or rejects through it subject to the same rules as the UI.

**Why this priority**: Scheduled for 1.29; repository-level environments already deliver the core value.

**Independent Test**: Create an organisation environment, deploy to it from two repositories, and read deployment history and pending approvals through the API.

**Acceptance Scenarios**:

1. **Given** an organisation environment `production`, **When** a repository in that organisation with no repository-level `production` targets it, **Then** the organisation environment's secrets, variables and rules apply.
2. **Given** both an organisation and a repository environment named `production`, **When** a job targets `production`, **Then** the repository definition is used and none of the organisation environment's secrets are exposed.
3. **Given** an API client authenticated as a user, **When** it approves a pending deployment, **Then** the same eligibility rules apply as in the UI (configured reviewer, not the triggering user, required token scope).
4. **Given** the deployment-history endpoint, **When** a user with read access to the repository queries it, **Then** each entry lists commit, environment, triggering user, approvers (or break-glass actor), gate result, result and times.

---

### Edge Cases

- An environment is deleted or renamed while deployments are held: those deployments fail with a message naming the missing environment.
- Protection rules change while a deployment is held: the rules in force at release time are evaluated; approvals already given remain valid only if their approver is still eligible.
- An approval and a rejection, or two external callbacks, arrive at the same time: the first recorded decision wins; the second is refused and audited.
- The required count N exceeds the number of eligible reviewers (for example the only reviewer triggered the run): the deployment stays held; the run page explains that no eligible reviewer remains, and it can be cancelled or released via break-glass.
- A held deployment is never decided: it expires after 30 days and fails as timed out.
- The feature is disabled after environments were configured: environment settings become hidden and environment secrets are no longer injected anywhere; jobs that declare an environment run as they did before the feature existed (with repository/organisation secrets only).
- Several jobs in one run target the same environment: each job is gated independently; a reviewer can approve all of them for that run in one action, recorded per job.
- A reviewer user is deleted or blocked: their pending approvals stop counting.
- Workflow manually dispatched on an arbitrary ref: branch policy is evaluated against the dispatched ref.
- A `pull_request_target` run (which runs base-branch workflow code) targets an environment: it is treated like any other same-repository run and goes through all rules.

## Requirements *(mandatory)*

### Functional Requirements

**Defining environments**

- **FR-001**: Repository admins MUST be able to create, edit and delete environments for a repository, each with a unique name (case-insensitive), an optional URL, secrets, variables and protection rules.
- **FR-002**: Organisation owners MUST be able to define organisation environments that apply to the organisation's repositories; a repository environment with the same name takes precedence over the organisation one.
- **FR-003**: Users without admin rights on the repository (or ownership of the organisation for organisation environments) MUST NOT be able to create, change or delete environments, their rules, secrets or variables, through UI or API.
- **FR-004**: Environment secrets MUST be write-only: once saved, their values are never displayed or returned, to anyone.
- **FR-005**: The whole feature MUST be controlled by an instance setting that is off by default; when off, no environment UI, API or behavior is active.

**Targeting and secret injection**

- **FR-006**: A job MUST be able to target an environment by name; the name is resolved within the repository, then the owning organisation.
- **FR-007**: A job targeting an environment name that is not defined MUST fail before starting with a message naming the environment.
- **FR-008**: Environment secrets and variables MUST be provided only to a job that targets that environment, and only after all of that environment's protection rules are satisfied for that job attempt. Other jobs in the same run MUST NOT receive them.
- **FR-009**: Environment secrets and variables MUST take precedence over repository and organisation values of the same name for that job; environment secret values MUST be masked in logs like other secrets.
- **FR-010**: Jobs in runs triggered by pull requests from forks (other than runs that execute base-repository workflow code) MUST NOT be able to deploy to any environment and MUST NOT receive any environment secret or variable.
- **FR-011**: A job held by protection rules MUST NOT be handed to any runner until released.

**Required reviewers**

- **FR-012**: An environment MUST be able to require approval from named users and/or teams with a minimum count N (default 1, at least 1).
- **FR-013**: When a deployment is held for review, every configured reviewer (including team members) with access to the repository MUST be notified.
- **FR-014**: Only configured reviewers (directly or via a team) who have at least read access to the repository MUST be able to approve or reject; write access alone MUST NOT allow approving.
- **FR-015**: The user who triggered the deployment attempt (including the user who requested a re-run) MUST NOT be able to approve it.
- **FR-016**: The deployment MUST proceed only when it has approvals from N distinct currently eligible reviewers; a person counts once regardless of how many teams they belong to; approvals from users no longer eligible at release time MUST NOT count.
- **FR-017**: A single rejection by an eligible reviewer MUST fail the deployment; the reviewer MAY add a comment.
- **FR-018**: Before deciding, a reviewer MUST be shown the commit, the workflow, the triggering user and a comparison with the commit of the last successful deployment to that environment (or a note that none exists).
- **FR-019**: Reviewers MUST be able to approve or reject several held deployments at once from the environment page; each deployment is checked for eligibility and recorded individually, and ineligible ones are skipped and reported.
- **FR-020**: Each approval MUST be bound to a specific job attempt and commit; it MUST NOT carry over to any other attempt.

**Wait timers, branch policies, re-runs**

- **FR-021**: An environment MUST be able to define a wait timer (1 minute to 7 days) that starts when the job reaches the environment and runs in parallel with other rules.
- **FR-022**: An environment MUST be able to restrict deployments to branches and/or tags matching names or glob patterns; the policy is evaluated against the ref the run was triggered for, and a non-matching job fails at once without notifying reviewers.
- **FR-023**: A re-run of a job targeting an environment MUST be treated as a new deployment attempt and MUST re-evaluate every protection rule, including requiring new approvals.
- **FR-024**: Eligible users MUST be able to cancel a held deployment; held deployments MUST expire and fail after 30 days.

**External gates**

- **FR-025**: An environment MUST be able to define an external gate with a URL and a shared signing secret managed by repository admins.
- **FR-026**: When a deployment reaches an environment with an external gate, the system MUST send a request to the gate URL containing run, job, environment, repository, commit, triggering user and a callback address carrying a one-time, unguessable token unique to that deployment attempt; the request MUST be signed so the receiver can verify its origin. It MUST NOT contain any secret or variable values.
- **FR-027**: A callback MUST be accepted only with a valid, unexpired, unused token for a deployment that is still held; the run ID alone MUST NOT be sufficient. Accepted and refused callbacks MUST both be audited.
- **FR-028**: Gate requests MUST obey the instance's outbound network policy (allowed host list) like webhooks; gate URLs that the policy forbids MUST be refused when saved and when called.
- **FR-029**: If the gate cannot be reached after retries, the deployment MUST fail closed with a gate-delivery error.

**Break-glass**

- **FR-030**: Instance administrators, and only they, MUST be able to release a held deployment immediately with a mandatory written justification, clearing pending reviewer, wait-timer and external-gate requirements for that attempt only.
- **FR-031**: Break-glass MUST NOT bypass branch/tag policies, MUST be recorded as its own audit event including the justification, and MUST notify the environment's reviewers.

**Audit**

- **FR-032**: Every event listed in User Story 3 MUST produce exactly one audit entry with actor (user, external gate, or system for timers/expiry), environment, repository, run, job, commit SHA and time, filterable under the `actions:environment` family.
- **FR-033**: Audit entries MUST NOT contain secret values, gate signing secrets or callback tokens.

**API**

- **FR-034**: The API MUST allow listing and managing environments and their rules (admins), listing pending deployments, approving or rejecting a pending deployment, and reading deployment history, with the same permission and eligibility rules as the UI.
- **FR-035**: Deployment history MUST include for each deployment attempt: commit, environment, triggering user, approvers or break-glass actor, gate result, final result and timestamps.

### Key Entities

- **Environment**: Named deployment target owned by a repository or organisation; has an optional URL, secrets, variables and protection rules.
- **Protection rules**: Per-environment settings: reviewer users/teams and required count, wait timer, branch/tag patterns, external gate (URL, signing secret).
- **Environment secret / variable**: Name/value pair scoped to one environment; secrets are write-only.
- **Deployment (attempt)**: One job attempt targeting one environment; records run, job, attempt number, commit, ref, triggering user, state (awaiting, approved, rejected, cancelled, expired, running, succeeded, failed), and timestamps.
- **Deployment decision**: An approval, rejection, gate result or break-glass for a specific deployment attempt, with actor, time and comment/justification.
- **Gate callback token**: One-time credential bound to a single deployment attempt, with expiry.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In acceptance testing, 0 jobs not targeting an environment, and 0 fork pull request jobs, receive any environment secret.
- **SC-002**: 100% of completed deployments to environments with protection rules have a matching approval, gate result or break-glass record in the audit log that names actor, commit and time.
- **SC-003**: An auditor can answer "who approved this deployment and which commit did it deploy" for any deployment using only the filtered audit log in under 2 minutes.
- **SC-004**: 0 deployments are released by a callback lacking a valid one-time token, by the triggering user's own approval, or by an approval carried over from another attempt.
- **SC-005**: A repository admin can define an environment with a secret, one reviewer team and a branch policy in under 5 minutes on first use.
- **SC-006**: Released deployments start within 30 seconds of their last rule being satisfied (given an available runner).
- **SC-007**: For pilot repositories that define `production`, at least 95% of production deployments pass through a protection rule by the end of the 1.28 pilot.

## Assumptions

- Spec covers the full PRD; delivery follows the PRD rollout: P1 and P2 stories ship in 1.28 behind the disabled-by-default setting, P3 stories (external gates, break-glass, organisation environments, full history API) in 1.29. Progressive/canary helpers (1.30) are out of scope.
- Behavior follows GitHub Actions environments where the PRD is silent (secret precedence, one rejection fails, wait timer in parallel with reviewers, 30-day expiry of held deployments); the wait timer maximum is 7 days so a timer can never outlast the expiry.
- Existing Gitea rules for fork pull requests (no secrets for fork runs except `pull_request_target`, existing fork-run approval) remain in place and are extended to environments.
- Existing instance audit log, notification channels, secret masking and outbound network policy are reused.
- A branch policy is only as strong as the control over who can push to matching branches; admins are expected to pair it with branch protection, and the settings page says so.
- Deleting an environment deletes its secrets and variables; deployment history and audit entries are kept.
- Open question resolutions: environment secrets are write-only (consistent with existing Actions secrets); per-environment OIDC subject claims are deferred to 1.29; a reviewer removed mid-approval no longer counts (FR-016).

### Decisions that deviate from the PRD (security review, G6)

These PRD requirements, as written, would let someone obtain access or bypass review and so conflict with G6. Each was resolved toward G6 and should be confirmed by the security reviewer:

- **Who may approve (PRD 6.3)**: "Any reviewer with write access" is narrowed to configured reviewers only, and self-approval by the triggering user is refused. Otherwise any writer, including Dana, could approve their own production deploy, defeating independent review. Read access, not write access, is required so that approvers like Sofia need not be code contributors.
- **Re-runs (PRD 6.4)**: Re-runs require fresh approval. Carrying approval over would let anyone with write access re-run an old approved run at any later time, re-deploying an older commit (a rollback) or replaying a deployment with no reviewer involved.
- **External gate callback (PRD 6.5)**: The callback must carry a one-time token bound to the deployment. A callback keyed only by `run=<id>&decision=approved` is unauthenticated: run IDs are sequential and visible, so anyone could approve any production deployment.
- **Gate URL and outbound policy (PRD 6.5)**: Gate URLs obey the instance's allowed host list. Repository admins are not instance operators; exempting gate URLs would let them make the server send requests to internal services or cloud metadata endpoints.
- **Fork contributions (PRD 6.2)**: "Any job that can run in the repository can target any environment" is limited so fork pull request jobs cannot deploy, matching the existing rule that fork runs get no secrets.
- **Undefined environment names**: Fail the job instead of auto-creating an environment (as GitHub does), so a typo cannot create an unprotected target and writers cannot create environments implicitly.
- **Break-glass (PRD 6.6)**: Kept for instance administrators but requires a justification, does not bypass branch policies, applies to one attempt only, and notifies reviewers so it stays visible.
- **Batch approval (PRD 6.3)**: Kept, but each deployment is checked and recorded individually and shows its own commit, so a batch cannot sweep in deployments the reviewer may not approve.
